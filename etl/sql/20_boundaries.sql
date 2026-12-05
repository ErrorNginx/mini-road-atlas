-- 20: state + county boundaries from Cartographic Boundary files (coast-clipped).
-- psql vars: states = comma-separated USPS codes of enabled regions, in config order.
CREATE TABLE carto.boundaries AS
SELECT row_number() OVER (ORDER BY kind, geoid)::int AS boundary_id, *
FROM (
  SELECT 'state'::text AS kind, s.stusps AS state, s.statefp, s.geoid, s.name,
         s.stusps = ANY (string_to_array(:'states', ',')) AS is_atlas_state,
         ST_Multi(ST_MakeValid(s.geom))::geometry(MultiPolygon, :srid) AS geom
  FROM raw.cb_state s
  UNION ALL
  SELECT 'county', s.stusps, c.statefp, c.geoid, c.name,
         s.stusps = ANY (string_to_array(:'states', ',')),
         ST_Multi(ST_MakeValid(c.geom))::geometry(MultiPolygon, :srid)
  FROM raw.cb_county c JOIN raw.cb_state s ON s.statefp = c.statefp
) b;
ALTER TABLE carto.boundaries ADD PRIMARY KEY (boundary_id);
