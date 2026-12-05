-- 20: state + county boundaries from Cartographic Boundary files (coast-clipped), plus
-- kind 'country': land outside the US from Natural Earth (Canada), grey context only.
-- Natural Earth (1:10m) is coarser than CB (1:500k): its US part is cut away so it never
-- paints over a state edge.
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
  UNION ALL
  SELECT 'country', NULL, NULL, n.adm0_a3, n.name, false,
         ST_Multi(ST_CollectionExtract(ST_MakeValid(ST_Difference(
           ST_MakeValid(n.geom), (SELECT ST_Union(ST_MakeValid(geom)) FROM raw.cb_state))), 3))
           ::geometry(MultiPolygon, :srid)
  FROM raw.ne_country n
) b
WHERE NOT ST_IsEmpty(geom);
ALTER TABLE carto.boundaries ADD PRIMARY KEY (boundary_id);
