-- 99: spatial indexes on every geometry column of schema carto, then ANALYZE.
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT f_table_name AS t, f_geometry_column AS c
           FROM geometry_columns WHERE f_table_schema = 'carto' LOOP
    EXECUTE format('CREATE INDEX IF NOT EXISTS %I ON carto.%I USING gist (%I)',
                   r.t || '_' || r.c || '_gix', r.t, r.c);
  END LOOP;
END $$;
ANALYZE;
