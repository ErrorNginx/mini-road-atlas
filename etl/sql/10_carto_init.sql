-- 10: (re)create schema carto. carto is derived from raw and can always be rebuilt.
-- Every SQL file of the transform receives psql var :srid = EPSG code of atlas.crs.
SET client_min_messages = warning;
DROP SCHEMA IF EXISTS carto CASCADE;
CREATE SCHEMA carto;
