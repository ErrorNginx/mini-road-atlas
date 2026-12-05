-- 30: roads with class, route number (ref) and shield type.
-- PRISECROADS keeps one name per feature (often a local name like "Post Rd").
-- FEATNAMES lists every name of each edge (TLID); feature -> edges -> all names
-- recovers the route numbers. Class = highest route found; ref = the number of that
-- class that covers the most edges (ties: lowest number). See docs/DECISIONS.md D3.
-- psql vars: simplify_m (tolerance for geom_overview), display_m (tolerance for geom:
-- 10 m is 0.02 mm at 1:500,000, invisible, but cuts the vertex count about 8x).
CREATE TEMP TABLE route_names AS
SELECT r.gid, a.tlid,
       CASE WHEN a.fullname ~ '^I- ?\d'      THEN 1
            WHEN a.fullname ~ '^US Hwy \d'   THEN 2
            ELSE 3 END AS cls,
       upper((regexp_match(a.fullname,
             '^(?:I- ?|US Hwy |State Rte |State Hwy |Rte )(\d+[A-Za-z]?)\y'))[1]) AS ref
FROM raw.tiger_roads r
JOIN raw.tiger_featnames f ON f.linearid = r.linearid AND f.state = r.state
JOIN raw.tiger_featnames a ON a.tlid = f.tlid AND a.state = f.state
WHERE a.fullname ~ '^(?:I- ?|US Hwy |State Rte |State Hwy |Rte )\d';

CREATE TEMP TABLE road_route AS
WITH top AS (SELECT gid, min(cls) AS cls FROM route_names GROUP BY gid),
     counted AS (
       SELECT n.gid, n.cls, n.ref, count(DISTINCT n.tlid) AS edges
       FROM route_names n JOIN top t ON t.gid = n.gid AND t.cls = n.cls
       GROUP BY 1, 2, 3)
SELECT DISTINCT ON (gid) gid, cls, ref,
       count(*) OVER (PARTITION BY gid) > 1 AS ref_ambiguous
FROM counted
ORDER BY gid, edges DESC, nullif(regexp_replace(ref, '\D', '', 'g'), '')::int, ref;

CREATE TABLE carto.roads AS
SELECT r.gid::bigint AS road_id,
       r.state,
       CASE rr.cls WHEN 1 THEN 'interstate' WHEN 2 THEN 'us' WHEN 3 THEN 'state'
                   ELSE 'secondary' END AS road_class,
       rr.ref,
       CASE rr.cls WHEN 1 THEN 'interstate' WHEN 2 THEN 'us' WHEN 3 THEN 'state' END AS shield_type,
       coalesce(rr.ref_ambiguous, false) AS ref_ambiguous,
       r.fullname AS name,
       r.mtfcc, r.rttyp, r.linearid,
       ST_Multi(ST_SimplifyPreserveTopology(r.geom, :display_m))::geometry(MultiLineString, :srid)
         AS geom,
       ST_Multi(ST_SimplifyPreserveTopology(r.geom, :simplify_m))::geometry(MultiLineString, :srid)
         AS geom_overview
FROM raw.tiger_roads r
LEFT JOIN road_route rr ON rr.gid = r.gid
WHERE NOT ST_IsEmpty(r.geom);
ALTER TABLE carto.roads ADD PRIMARY KEY (road_id);
-- draw order helper for QGIS: higher = drawn later (on top)
ALTER TABLE carto.roads ADD COLUMN class_order smallint;
UPDATE carto.roads SET class_order = CASE road_class
  WHEN 'interstate' THEN 4 WHEN 'us' THEN 3 WHEN 'state' THEN 2 ELSE 1 END;
