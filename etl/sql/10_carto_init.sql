-- 10: (re)create schema carto. carto is derived from raw and can always be rebuilt.
SET client_min_messages = warning;
DROP SCHEMA IF EXISTS carto CASCADE;
CREATE SCHEMA carto;
