-- 01: load one ACS CSV (written by etl/py/download.py) into raw.acs_population.
-- The CSV arrives on psql's stdin (pstdin): psql -f this.sql < file.csv
-- psql variables: level ('cousub' | 'place'), year (ACS year), is_cousub (set for cousub).
CREATE TEMP TABLE acs_stage (name text, pop text, state text, c4 text, c5 text);

-- cousub CSV: NAME,B01003_001E,state,county,county subdivision
-- place  CSV: NAME,B01003_001E,state,place
\if :{?is_cousub}
\copy acs_stage (name, pop, state, c4, c5) FROM pstdin WITH (FORMAT csv, HEADER true)
\else
\copy acs_stage (name, pop, state, c4) FROM pstdin WITH (FORMAT csv, HEADER true)
\endif

INSERT INTO raw.acs_population (geo_level, geoid, state_fips, name, population, acs_year)
SELECT :'level',
       state || c4 || coalesce(c5, ''),
       state, name,
       CASE WHEN nullif(pop, '')::bigint < 0 THEN NULL      -- ACS uses negative sentinels
            ELSE nullif(pop, '')::integer END,
       :year
FROM acs_stage;
