-- 70: FHWA America's Byways (National Scenic Byways + All-American Roads).
CREATE TABLE carto.byways AS
SELECT row_number() OVER (ORDER BY state, bywayid, objectid)::bigint AS byway_id,
       state, bywayid, name,
       CASE current_desig WHEN 'AAR' THEN 'All-American Road'
                          WHEN 'NSB' THEN 'National Scenic Byway' ELSE current_desig END
         AS designation,
       ST_Multi(geom)::geometry(MultiLineString, :srid) AS geom
FROM raw.byways;
ALTER TABLE carto.byways ADD PRIMARY KEY (byway_id);
