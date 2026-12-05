-- 00: (re)create schema raw. Only the load stage (etl/load.sh) runs this.
CREATE EXTENSION IF NOT EXISTS postgis;
DROP SCHEMA IF EXISTS raw CASCADE;
CREATE SCHEMA raw;

CREATE TABLE raw.acs_population (
    geo_level   text NOT NULL,          -- 'cousub' | 'place'
    geoid       text NOT NULL,          -- matches TIGER GEOID of the same vintage
    state_fips  text NOT NULL,
    name        text NOT NULL,          -- ACS NAME, e.g. "Providence city, Providence County, Rhode Island"
    population  integer,
    acs_year    integer NOT NULL,
    PRIMARY KEY (geo_level, geoid)
);
