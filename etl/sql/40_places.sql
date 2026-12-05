-- 40: city/town points. Decision D1 (docs/DECISIONS.md): Option A.
-- Authority = TIGER county subdivisions (New England towns/cities): name, GEOID, ACS population.
-- Position  = OSM place=city|town node inside that town with the same name (the centre
--             people know); fallback = Census internal point (INTPTLAT/LON).
-- Name: Census NAME, except "<X> Town" for MA "Town city" governments (NAMELSAD
--       "Agawam Town city"), printed as "<X>" like the OSM name and road signs
--       (label review round 2, docs/LABEL_ITERATIONS.md). NAMELSAD keeps the full form.
-- label_force: rank 1 and no larger rank-1 place within :force_spacing_m.
-- label_positions: for a rank-1 place WITH such a neighbour, the QGIS label positions on
--       the side away from it (e.g. Cambridge, north-west of Boston: 'TL,T,L'), so both
--       labels are printed without overlapping (label review round 3).
-- psql vars: rank_breaks = comma-separated decreasing populations, e.g. 100000,25000,10000;
--            force_spacing_m.
CREATE TEMP TABLE osm_place AS
SELECT name, place, state, ST_GeometryN(geom, 1) AS geom,
       lower(regexp_replace(name, '[^A-Za-z0-9]', '', 'g')) AS key
FROM raw.osm_points WHERE place IN ('city', 'town') AND name IS NOT NULL;

CREATE TABLE carto.places AS
WITH c0 AS (
  SELECT c.*, CASE WHEN c.namelsad LIKE '% Town city' THEN regexp_replace(c.name, ' Town$', '')
                   ELSE c.name END AS label_name
  FROM raw.tiger_cousub c
), c AS (
  SELECT c.geoid, c.state, c.label_name AS name, c.namelsad, c.geom AS area,
         lower(regexp_replace(c.label_name, '[^A-Za-z0-9]', '', 'g')) AS key,
         ST_Transform(ST_SetSRID(ST_MakePoint(c.intptlon::float8, c.intptlat::float8), 4269), :srid) AS ipt
  FROM c0 c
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

-- Same name twice in one state (Vermont: "Barre city" and "Barre town"): add the legal
-- type from NAMELSAD, "Barre (city)" / "Barre (town)", so the index is unambiguous.
UPDATE carto.places p
SET name = p.name || ' (' || lower(regexp_replace(p.namelsad, '^.* ', '')) || ')'
WHERE EXISTS (SELECT 1 FROM carto.places o
              WHERE o.state = p.state AND o.name = p.name AND o.place_id <> p.place_id);

ALTER TABLE carto.places ADD COLUMN label_force boolean;
UPDATE carto.places p SET label_force = p.rank = 1 AND NOT EXISTS (
  SELECT 1 FROM carto.places o
  WHERE o.rank = 1 AND o.place_id <> p.place_id
    AND coalesce(o.population, 0) > coalesce(p.population, 0)
    AND ST_DWithin(o.geom, p.geom, :force_spacing_m));

ALTER TABLE carto.places ADD COLUMN label_positions text;
UPDATE carto.places p
SET label_positions = (ARRAY['T,TL,TR', 'TR,T,R', 'R,TR,BR', 'BR,R,B',
                             'B,BL,BR', 'BL,L,B', 'L,TL,BL', 'TL,T,L'])
                      [(round(degrees(ST_Azimuth(
                         (SELECT o.geom FROM carto.places o
                          WHERE o.rank = 1 AND coalesce(o.population, 0) > coalesce(p.population, 0)
                            AND ST_DWithin(o.geom, p.geom, :force_spacing_m)
                          ORDER BY o.population DESC LIMIT 1),
                         p.geom)) / 45)::int % 8) + 1]
WHERE p.rank = 1 AND NOT p.label_force;
