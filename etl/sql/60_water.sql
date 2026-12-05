-- 60: water areas. Decision D4: TIGER AREAWATER (same vintage, public domain),
-- small polygons dropped, outlines simplified for drawing (area_m2 from the original).
-- psql vars: water_min_area_m2, display_m.
CREATE TABLE carto.water AS
SELECT row_number() OVER (ORDER BY state, hydroid)::bigint AS water_id,
       state, hydroid, fullname AS name, mtfcc,
       ST_Area(geom) AS area_m2,
       ST_Multi(ST_CollectionExtract(ST_MakeValid(
         ST_SimplifyPreserveTopology(geom, :display_m)), 3))::geometry(MultiPolygon, :srid) AS geom
FROM raw.tiger_areawater
WHERE ST_Area(geom) >= :water_min_area_m2;
ALTER TABLE carto.water ADD PRIMARY KEY (water_id);
