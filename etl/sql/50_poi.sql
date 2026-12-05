-- 50: rest areas, services and fuel from OSM, filtered and thinned (PRD §8.4).
-- Rows are never deleted: filtered rows get keep=false and a drop_reason (auditable).
-- psql vars: poi_max_dist_m, fuel_max_dist_m, fuel_min_spacing_m.
CREATE TABLE carto.poi AS
WITH src AS (
  SELECT 'n' || osm_id AS osm_ref, state, name, highway, amenity, false AS is_area,
         ST_GeometryN(geom, 1) AS geom
  FROM raw.osm_points WHERE highway IN ('rest_area', 'services') OR amenity = 'fuel'
  UNION ALL
  SELECT 'a' || coalesce(osm_id, osm_way_id), state, name, highway, amenity, true,
         ST_PointOnSurface(geom)
  FROM raw.osm_multipolygons WHERE highway IN ('rest_area', 'services') OR amenity = 'fuel'
)
SELECT row_number() OVER (ORDER BY state, osm_ref)::bigint AS poi_id,
       osm_ref, state,
       CASE WHEN highway IN ('rest_area', 'services') THEN highway ELSE 'fuel' END AS poi_type,
       name, is_area,
       (SELECT min(ST_Distance(s.geom, r.geom)) FROM carto.roads r
        WHERE r.road_class IN ('interstate', 'us')
          AND ST_DWithin(s.geom, r.geom, greatest(:poi_max_dist_m, :fuel_max_dist_m) * 4))
         AS dist_major_road_m,
       true AS keep,
       NULL::text AS drop_reason,
       s.geom::geometry(Point, :srid) AS geom
FROM src s;
ALTER TABLE carto.poi ADD PRIMARY KEY (poi_id);

-- 1. the same station mapped twice (node inside an area of the same type)
UPDATE carto.poi n SET keep = false, drop_reason = 'duplicate_of_area'
WHERE NOT n.is_area AND EXISTS (
  SELECT 1 FROM raw.osm_multipolygons a
  WHERE (a.amenity = 'fuel' AND n.poi_type = 'fuel' OR a.highway = n.poi_type)
    AND ST_Intersects(a.geom, n.geom));

-- 2. distance to an interstate / US route
UPDATE carto.poi SET keep = false, drop_reason = 'too_far_from_major_road'
WHERE keep AND poi_type IN ('rest_area', 'services')
  AND (dist_major_road_m IS NULL OR dist_major_road_m > :poi_max_dist_m);
UPDATE carto.poi SET keep = false, drop_reason = 'too_far_from_major_road'
WHERE keep AND poi_type = 'fuel'
  AND (dist_major_road_m IS NULL OR dist_major_road_m > :fuel_max_dist_m);

-- 3. fuel thinning, deterministic: nearest to the road first, then poi_id;
--    keep one, drop every other kept fuel station within the spacing radius.
CREATE TEMP TABLE spacing AS SELECT :fuel_min_spacing_m::float8 AS m;
DO $$
DECLARE
  r record;
  spacing float8 := (SELECT m FROM spacing);
BEGIN
  FOR r IN SELECT poi_id, geom FROM carto.poi
           WHERE keep AND poi_type = 'fuel' ORDER BY dist_major_road_m, poi_id LOOP
    -- skip if this one was already thinned by an earlier (closer) station
    CONTINUE WHEN NOT (SELECT keep FROM carto.poi WHERE poi_id = r.poi_id);
    UPDATE carto.poi SET keep = false, drop_reason = 'thinned'
    WHERE keep AND poi_type = 'fuel' AND poi_id <> r.poi_id
      AND ST_DWithin(geom, r.geom, spacing);
  END LOOP;
END $$;
