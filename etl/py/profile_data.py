"""Profile the raw schema for one state and write docs/DATA_PROFILE_<ST>.md.

Every number in the report comes from the queries in this file (re-runnable).
Usage: python -m etl.py.profile_data RI
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import psycopg

from etl.py import config as cfgmod

ROOT = Path(__file__).resolve().parents[2]

# Same patterns as etl/sql/30_roads.sql (keep in sync; tests check the SQL version).
REF_REGEX = r"^(?:I- ?|US Hwy |State Rte |State Hwy |Rte )(\d+[A-Za-z]?)\y"   # PostgreSQL ARE: \y = word boundary
ROUTE_ALT_REGEX = r"^(I- ?|US Hwy |State Rte |Rte )\d"


def table(rows, headers) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        out.append("| " + " | ".join("" if v is None else str(v) for v in r) + " |")
    return "\n".join(out)


def q(cur, sql, params=None):
    cur.execute(sql, params or {})
    return cur.fetchall()


def main(st: str) -> int:
    md: list[str] = []
    with psycopg.connect() as con, con.cursor() as cur:
        p = {"st": st, "ref": REF_REGEX, "alt": ROUTE_ALT_REGEX, "srid": cfgmod.load().srid}
        md += [f"# Data profile — {st}", "",
               f"Generated {date.today().isoformat()} by `python -m etl.py.profile_data {st}` "
               "from schema `raw` (TIGER/Line 2024, ACS 5-year 2024, OSM Geofabrik snapshot in "
               "`data/raw/manifest.json`).", ""]

        # --- roads ---------------------------------------------------------------
        md += ["## 1. Roads (TIGER Primary & Secondary Roads)", "",
               "### MTFCC × RTTYP", ""]
        rows = q(cur, """SELECT mtfcc, rttyp, count(*) FROM raw.tiger_roads WHERE state=%(st)s
                         GROUP BY 1,2 ORDER BY 1,2""", p)
        md += [table(rows, ["MTFCC", "RTTYP", "features"]), ""]

        md += ["### 15 sample FULLNAME per RTTYP (most frequent first)", ""]
        for (rt,) in q(cur, "SELECT DISTINCT rttyp FROM raw.tiger_roads WHERE state=%(st)s ORDER BY 1", p):
            rows = q(cur, """SELECT fullname, count(*) FROM raw.tiger_roads
                             WHERE state=%(st)s AND rttyp=%(rt)s GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 15""",
                     {**p, "rt": rt})
            md += [f"- **{rt}**: " + "; ".join(f"`{n}` ({c})" for n, c in rows)]
        md += [""]

        md += ["### `ref` regex on FULLNAME", "",
               f"Regex: `{REF_REGEX}`", ""]
        rows = q(cur, """SELECT rttyp, count(*) total,
                                count(*) FILTER (WHERE fullname !~ %(ref)s) failed,
                                round(100.0 * count(*) FILTER (WHERE fullname !~ %(ref)s) / count(*), 1)
                         FROM raw.tiger_roads WHERE state=%(st)s GROUP BY 1 ORDER BY 1""", p)
        md += [table(rows, ["RTTYP", "features", "regex failed", "% failed"]), "",
               "Failures for RTTYP I/U/S:", ""]
        rows = q(cur, """SELECT rttyp, fullname, count(*) FROM raw.tiger_roads
                         WHERE state=%(st)s AND rttyp IN ('I','U','S') AND fullname !~ %(ref)s
                         GROUP BY 1,2 ORDER BY 3 DESC LIMIT 15""", p)
        md += [table(rows, ["RTTYP", "FULLNAME", "features"]) if rows else "_none_", ""]

        md += ["### Route numbers hidden behind local names (FEATNAMES)", "",
               "PRISECROADS stores one name per feature. FEATNAMES lists every name of every "
               "edge (TLID); joining feature → its edges → all names of those edges recovers "
               "route numbers such as `US Hwy 1` behind `Post Rd`.", ""]
        rows = q(cur, """
            WITH alt AS (
              SELECT DISTINCT r.gid FROM raw.tiger_roads r
              JOIN raw.tiger_featnames f ON f.linearid = r.linearid AND f.state = r.state
              JOIN raw.tiger_featnames a ON a.tlid = f.tlid AND a.state = f.state
              WHERE r.state = %(st)s AND a.fullname ~ %(alt)s)
            SELECT r.rttyp, r.mtfcc, count(*), count(alt.gid),
                   round(100.0 * count(alt.gid) / count(*), 1)
            FROM raw.tiger_roads r LEFT JOIN alt ON alt.gid = r.gid
            WHERE r.state = %(st)s GROUP BY 1,2 ORDER BY 1,2""", p)
        md += [table(rows, ["RTTYP", "MTFCC", "features", "with a route-number name", "%"]), ""]
        rows = q(cur, """
            WITH alt AS (
              SELECT r.gid, a.tlid,
                     CASE WHEN a.fullname ~ '^I- ?' THEN 1 WHEN a.fullname ~ '^US Hwy ' THEN 2 ELSE 3 END cls,
                     (regexp_match(a.fullname, %(ref)s))[1] ref
              FROM raw.tiger_roads r
              JOIN raw.tiger_featnames f ON f.linearid = r.linearid AND f.state = r.state
              JOIN raw.tiger_featnames a ON a.tlid = f.tlid AND a.state = f.state
              WHERE r.state = %(st)s AND a.fullname ~ %(alt)s),
            top AS (SELECT gid, min(cls) c FROM alt GROUP BY gid),
            amb AS (SELECT a.gid, count(DISTINCT ref) n FROM alt a JOIN top t ON t.gid=a.gid AND a.cls=t.c GROUP BY 1)
            SELECT count(*), count(*) FILTER (WHERE n > 1),
                   round(100.0 * count(*) FILTER (WHERE n > 1) / count(*), 1) FROM amb""", p)
        md += ["Features whose highest route class carries more than one number "
               "(e.g. a long `Main St` feature that is RI-102 in one town and RI-3 in another):", "",
               table(rows, ["features with a route", "ambiguous", "%"]), ""]

        # --- places ---------------------------------------------------------------
        md += ["## 2. Places", ""]
        rows = q(cur, """SELECT 'TIGER COUSUB', count(*) FROM raw.tiger_cousub WHERE state=%(st)s
                         UNION ALL SELECT 'TIGER COUSUB (functional, FUNCSTAT not F/N/S)', count(*)
                           FROM raw.tiger_cousub WHERE state=%(st)s AND cousubfp <> '00000'
                         UNION ALL SELECT 'TIGER PLACE', count(*) FROM raw.tiger_place WHERE state=%(st)s
                         UNION ALL SELECT 'TIGER PLACE by LSAD '||lsad, count(*) FROM
                           (SELECT lsad FROM raw.tiger_place WHERE state=%(st)s) x GROUP BY lsad
                         UNION ALL SELECT 'OSM place='||place, count(*) FROM raw.osm_points
                           WHERE state=%(st)s AND place IS NOT NULL GROUP BY place""", p)
        md += [table(rows, ["source", "features"]), "",
               "LSAD 25 = city, 43 = town, 57 = CDP (census-designated place) "
               "[asumsi: LSAD code meanings from TIGER technical documentation, not re-read].", ""]

        md += ["### Duplicate / clashing names", ""]
        rows = q(cur, """SELECT name, string_agg(src, ', ' ORDER BY src) FROM (
                           SELECT name, 'COUSUB '||namelsad src FROM raw.tiger_cousub WHERE state=%(st)s
                           UNION ALL SELECT name, 'PLACE '||namelsad FROM raw.tiger_place WHERE state=%(st)s) x
                         GROUP BY name HAVING count(*) > 1 ORDER BY name""", p)
        md += ["Names present in both COUSUB and PLACE (a city counted twice if both are used):", "",
               table(rows, ["name", "appears as"]) if rows else "_none_", ""]
        rows = q(cur, """SELECT name, count(*), string_agg(place, ',') FROM raw.osm_points
                         WHERE state=%(st)s AND place IS NOT NULL GROUP BY name HAVING count(*) > 1""", p)
        md += ["OSM place nodes sharing one name:", "",
               table(rows, ["name", "nodes", "place values"]) if rows else "_none_", ""]

        # --- option A vs B --------------------------------------------------------
        md += ["## 3. City points: Option A vs Option B (PRD §8.2)", "",
               "- **Option A**: OSM `place=city|town` node inside the town polygon with the same name, "
               "population from ACS for that COUSUB GEOID.",
               "- **Option B**: COUSUB internal point (`INTPTLAT/INTPTLON`), name and population from Census.",
               ""]
        rows = q(cur, """
            WITH c AS (
              SELECT c.geoid, c.name, a.population, c.geom,
                     ST_Transform(ST_SetSRID(ST_MakePoint(c.intptlon::float8, c.intptlat::float8), 4269), %(srid)s) ipt
              FROM raw.tiger_cousub c
              LEFT JOIN raw.acs_population a ON a.geo_level='cousub' AND a.geoid=c.geoid
              WHERE c.state=%(st)s AND c.cousubfp <> '00000'),
            o AS (SELECT name, place, ST_GeometryN(geom,1) g FROM raw.osm_points
                  WHERE state=%(st)s AND place IN ('city','town')),
            m AS (SELECT c.*, o.g, o.place FROM c LEFT JOIN LATERAL (
                    SELECT * FROM o WHERE ST_Within(o.g, c.geom) AND lower(o.name)=lower(c.name) LIMIT 1) o ON true)
            SELECT count(*) towns,
                   count(g) osm_matched,
                   (SELECT count(*) FROM o) osm_nodes,
                   (SELECT count(*) FROM o WHERE NOT EXISTS (SELECT 1 FROM c WHERE ST_Within(o.g, c.geom) AND lower(o.name)=lower(c.name))) osm_unmatched,
                   round(percentile_cont(0.5) WITHIN GROUP (ORDER BY ST_Distance(g, ipt))::numeric/1000, 2) median_km,
                   round(max(ST_Distance(g, ipt))::numeric/1000, 2) max_km
            FROM m""", p)
        md += [table(rows, ["COUSUB towns", "with matching OSM node", "OSM city/town nodes",
                            "OSM nodes without a COUSUB match", "median A↔B distance km",
                            "max A↔B distance km"]), ""]
        rows = q(cur, """
            WITH c AS (
              SELECT c.name, c.geom,
                     ST_Transform(ST_SetSRID(ST_MakePoint(c.intptlon::float8, c.intptlat::float8), 4269), %(srid)s) ipt
              FROM raw.tiger_cousub c WHERE c.state=%(st)s AND c.cousubfp <> '00000'),
            o AS (SELECT name, ST_GeometryN(geom,1) g FROM raw.osm_points WHERE state=%(st)s AND place IN ('city','town'))
            SELECT c.name, round(ST_Distance(o.g, c.ipt)::numeric/1000, 2) km
            FROM c JOIN o ON ST_Within(o.g, c.geom) AND lower(o.name)=lower(c.name)
            ORDER BY 2 DESC LIMIT 8""", p)
        md += ["Largest A↔B distances (where the Census internal point is far from the town centre "
               "people know):", "", table(rows, ["town", "km"]), ""]
        musts = ["Providence", "Warwick", "Cranston", "Pawtucket", "Newport"]
        rows = q(cur, """SELECT n, EXISTS (SELECT 1 FROM raw.tiger_cousub WHERE state=%(st)s AND name=n),
                                EXISTS (SELECT 1 FROM raw.osm_points WHERE state=%(st)s AND place IN ('city','town') AND name=n)
                         FROM unnest(%(m)s::text[]) n""", {**p, "m": musts})
        md += ["Must-have places:", "", table(rows, ["name", "in COUSUB (B)", "OSM city/town (A)"]), ""]

        # --- POI ------------------------------------------------------------------
        md += ["## 4. Rest areas, services, fuel (OSM)", ""]
        rows = q(cur, """SELECT kind, geom_type, count(*) FROM (
                           SELECT CASE WHEN highway IN ('rest_area','services') THEN highway ELSE amenity END kind,
                                  'node' geom_type FROM raw.osm_points
                           WHERE state=%(st)s AND (highway IN ('rest_area','services') OR amenity='fuel')
                           UNION ALL
                           SELECT CASE WHEN highway IN ('rest_area','services') THEN highway ELSE amenity END,
                                  'area' FROM raw.osm_multipolygons
                           WHERE state=%(st)s AND (highway IN ('rest_area','services') OR amenity='fuel')) x
                         GROUP BY 1,2 ORDER BY 1,2""", p)
        md += [table(rows, ["type", "mapped as", "count"]), ""]

        # --- water ----------------------------------------------------------------
        md += ["## 5. Water", ""]
        rows = q(cur, """SELECT 'TIGER AREAWATER', count(*), round(sum(ST_Area(geom))::numeric/1e6,1),
                                count(*) FILTER (WHERE ST_Area(geom) >= 250000)
                         FROM raw.tiger_areawater WHERE state=%(st)s
                         UNION ALL
                         SELECT 'OSM natural=water / water=*', count(*), round(sum(ST_Area(geom))::numeric/1e6,1),
                                count(*) FILTER (WHERE ST_Area(geom) >= 250000)
                         FROM raw.osm_multipolygons WHERE state=%(st)s AND ("natural"='water' OR water IS NOT NULL)""", p)
        md += [table(rows, ["source", "polygons", "total km²", "polygons ≥ 0.25 km²"]), ""]

        # --- byways ---------------------------------------------------------------
        md += ["## 6. Scenic byways (FHWA America's Byways)", ""]
        rows = q(cur, """SELECT name, current_desig, coalesce(nullif(trim(nsb_year),''), nullif(trim(aar_year),'')),
                                round(sum(ST_Length(geom))::numeric/1000,1)
                         FROM raw.byways WHERE state=%(st)s GROUP BY 1,2,3 ORDER BY 1""", p)
        md += [table(rows, ["name", "designation", "year designated", "length km"]) if rows else
               "_No byway in this state._", "",
               "Source: FHWA layer `FHWA_ScenicByways_08042026_gdb`, item license 'public domain', "
               "updated September 2026 (docs/VERIFICATION.md §8).", ""]

    out = ROOT / "docs" / f"DATA_PROFILE_{st}.md"
    out.write_text("\n".join(md) + "\n")
    print(f"wrote {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "RI"))
