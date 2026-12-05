#!/usr/bin/env bash
# 02_load: raw files -> PostGIS schema "raw" (runs inside the etl container).
#
# Layout choice: ONE table per layer with a `state` column (e.g. raw.tiger_roads),
# not one table per state. Adding a region then needs no new table names, and
# every SQL in etl/sql/ works for any number of states.
# All geometries are reprojected to atlas.crs (config) and promoted to Multi* on load.
set -euo pipefail
cd /work
# appending to an existing table ignores -lco; GDAL warns about it every time
export CPL_LOG=/dev/null
PG="PG:dbname=${PGDATABASE}"
Y=$(python -m etl.py.config --get tiger_year)
ACS=$(python -m etl.py.config --get acs_year)
CRS=$(python -m etl.py.config --get crs)
RAW=data/raw
WORK=data/work
PSQL=(psql -v ON_ERROR_STOP=1 -q -X)
OGR=(ogr2ogr -f PostgreSQL "$PG" -update -append -t_srs "$CRS" -nlt PROMOTE_TO_MULTI
     -lco GEOMETRY_NAME=geom -lco FID=gid -lco SPATIAL_INDEX=GIST -lco PRECISION=NO
     --config PG_USE_COPY YES)

log() { printf '[load %s] %s\n' "$(date +%H:%M:%S)" "$*"; }

log "schema raw (re)created"
"${PSQL[@]}" -c "SET client_min_messages = warning;" -f etl/sql/00_raw_init.sql

# --- Cartographic Boundary: keep states/counties near the enabled regions --------
mapfile -t REGIONS < <(python -m etl.py.config --regions)
FIPS_LIST=$(printf "'%s'," $(printf '%s\n' "${REGIONS[@]}" | awk '{print $2}'))
FIPS_LIST=${FIPS_LIST%,}
CB_STATE=$RAW/cb/us/cb_${Y}_us_state_500k.zip
CB_COUNTY=$RAW/cb/us/cb_${Y}_us_county_500k.zip
# bbox (lon/lat, NAD83) of the enabled states, padded by 1.5 degrees for neighbour context
read -r XMIN YMIN XMAX YMAX < <(ogrinfo -q -ro -dialect SQLITE \
  -sql "SELECT MIN(MbrMinX(geometry))-1.5, MIN(MbrMinY(geometry))-1.5, MAX(MbrMaxX(geometry))+1.5, MAX(MbrMaxY(geometry))+1.5 FROM cb_${Y}_us_state_500k WHERE STATEFP IN (${FIPS_LIST})" \
  "/vsizip/$CB_STATE/cb_${Y}_us_state_500k.shp" | awk -F'= ' '/\(Real\)/{printf "%s ", $2} END{print ""}')
log "context bbox lon/lat: $XMIN $YMIN $XMAX $YMAX"
"${OGR[@]}" -nln raw.cb_state  -spat "$XMIN" "$YMIN" "$XMAX" "$YMAX" "/vsizip/$CB_STATE"
"${OGR[@]}" -nln raw.cb_county -spat "$XMIN" "$YMIN" "$XMAX" "$YMAX" "/vsizip/$CB_COUNTY"
# land outside the US (Canada next to Vermont), grey context only
"${OGR[@]}" -nln raw.ne_country -spat "$XMIN" "$YMIN" "$XMAX" "$YMAX" -where "ADM0_A3 <> 'USA'" \
  "/vsizip/$RAW/ne/ne_10m_admin_0_countries.zip/ne_10m_admin_0_countries.shp"

# --- per region ------------------------------------------------------------------
for line in "${REGIONS[@]}"; do
  read -r ST FIPS SLUG <<<"$line"
  log "$ST: TIGER roads, cousub, place"
  for kind in prisecroads cousub place; do
    case $kind in prisecroads) tbl=tiger_roads ;; *) tbl=tiger_$kind ;; esac
    lyr=tl_${Y}_${FIPS}_${kind}
    "${OGR[@]}" -nln raw.$tbl -dialect OGRSQL \
      -sql "SELECT *, '$ST' AS state FROM \"$lyr\"" "/vsizip/$RAW/tiger/$kind/$ST/$lyr.zip"
  done

  log "$ST: TIGER areawater"
  for z in "$RAW"/tiger/areawater/"$ST"/*.zip; do
    lyr=$(basename "$z" .zip)
    "${OGR[@]}" -nln raw.tiger_areawater -dialect OGRSQL \
      -sql "SELECT *, '$ST' AS state FROM \"$lyr\"" "/vsizip/$z"
  done

  log "$ST: TIGER featnames (all names per edge, no geometry)"
  # PRISECROADS keeps one name per segment; FEATNAMES lists every name of each
  # edge (TLID), which is where route numbers like "US Hwy 1" hide behind "Post Rd".
  for z in "$RAW"/tiger/featnames/"$ST"/*.zip; do
    lyr=$(basename "$z" .zip)
    ogr2ogr -f PostgreSQL "$PG" -update -append -nln raw.tiger_featnames -lco FID=gid \
      --config PG_USE_COPY YES -dialect OGRSQL \
      -sql "SELECT TLID, LINEARID, FULLNAME, PAFLAG, '$ST' AS state FROM \"$lyr\"" "/vsizip/$z"
  done

  log "$ST: OSM filter (osmium) + load"
  mkdir -p "$WORK/osm/$ST"
  FILTERED=$WORK/osm/$ST/filtered.osm.pbf
  osmium tags-filter --overwrite -o "$FILTERED" "$RAW/osm/$ST/$SLUG-latest.osm.pbf" \
    nwr/highway=rest_area,services nwr/amenity=fuel n/place=city,town,village \
    nwr/natural=water nwr/water
  for layer in points multipolygons; do
    "${OGR[@]}" -nln raw.osm_$layer \
      --config OSM_CONFIG_FILE etl/osm/osmconf.ini --config OGR_INTERLEAVED_READING YES \
      -dialect SQLITE -sql "SELECT *, '$ST' AS state FROM $layer" "$FILTERED"
  done

  log "$ST: ACS population"
  "${PSQL[@]}" -v level=cousub -v year="$ACS" -v is_cousub=1 \
    -f etl/sql/01_raw_acs.sql < "$RAW/acs/$ST/acs5_${ACS}_cousub.csv"
  "${PSQL[@]}" -v level=place -v year="$ACS" \
    -f etl/sql/01_raw_acs.sql < "$RAW/acs/$ST/acs5_${ACS}_place.csv"

  log "$ST: byways"
  "${OGR[@]}" -nln raw.byways "$RAW/byways/$ST/byways.geojson"
done

"${PSQL[@]}" -c "ANALYZE;" 
log "row counts:"
"${PSQL[@]}" -At -F $'\t' -c "
  SELECT c.relname, (xpath('/row/n/text()', query_to_xml(format('select count(*) as n from raw.%I', c.relname), false, true, '')))[1]::text::int
  FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
  WHERE n.nspname = 'raw' AND c.relkind = 'r' ORDER BY 1;"
