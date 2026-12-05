-- 40: city/town points. Decision D1 (docs/DECISIONS.md): Option A.
-- Authority = TIGER county subdivisions (New England towns/cities): name, GEOID, ACS population.
-- Position  = OSM place=city|town node inside that town with the same name (the centre
--             people know); fallback = Census internal point (INTPTLAT/LON).
-- psql vars: rank_breaks = comma-separated decreasing populations, e.g. 100000,25000,10000.
CREATE TEMP TABLE osm_place AS
SELECT name, place, state, ST_GeometryN(geom, 1) AS geom,
       lower(regexp_replace(name, '[^A-Za-z0-9]', '', 'g')) AS key
FROM raw.osm_points WHERE place IN ('city', 'town') AND name IS NOT NULL;

CREATE TABLE carto.places AS
WITH c AS (
  SELECT c.geoid, c.state, c.name, c.namelsad, c.geom AS area,
         lower(regexp_replace(c.name, '[^A-Za-z0-9]', '', 'g')) AS key,
         ST_Transform(ST_SetSRID(ST_MakePoint(c.intptlon::float8, c.intptlat::float8), 4269), :srid) AS ipt
  FROM raw.tiger_cousub c
  WHERE c.cousubfp <> '00000'            -- "County subdivisions not defined" (water)
), m AS (
  SELECT c.*, o.geom AS osm_geom
  FROM c LEFT JOIN LATERAL (
    SELECT o.geom FROM osm_place o
    WHERE o.key = c.key AND ST_Intersects(o.geom, c.area)
    ORDER BY (o.place = 'city') DESC, ST_Distance(o.geom, c.ipt) LIMIT 1) o ON true
)
SELECT row_number() OVER (ORDER BY m.state, m.geoid)::bigint AS place_id,
       m.state, m.name, m.namelsad,
       a.population,
       a.geoid AS pop_source_geoid,
       (1 + (SELECT count(*) FROM unnest(string_to_array(:'rank_breaks', ',')::int[]) b
             WHERE coalesce(a.population, 0) < b))::smallint AS rank,
       CASE WHEN m.osm_geom IS NOT NULL THEN 'osm' ELSE 'census_intpt' END AS pos_source,
       coalesce(m.osm_geom, m.ipt)::geometry(Point, :srid) AS geom
FROM m
LEFT JOIN raw.acs_population a ON a.geo_level = 'cousub' AND a.geoid = m.geoid;
ALTER TABLE carto.places ADD PRIMARY KEY (place_id);
