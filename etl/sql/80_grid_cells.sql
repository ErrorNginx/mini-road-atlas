-- 80: reference grid per page, derived only from carto.atlas_pages.
-- Columns A.. west->east, rows 1.. north->south; label 'C-3'.
CREATE TABLE carto.grid_cells AS
SELECT p.page_no,
       chr(64 + c)                 AS col_letter,
       r                           AS row_num,
       chr(64 + c) || '-' || r     AS cell_label,
       ST_MakeEnvelope(
         ST_XMin(p.footprint) + (c - 1) * (ST_XMax(p.footprint) - ST_XMin(p.footprint)) / p.grid_cols,
         ST_YMax(p.footprint) - r       * (ST_YMax(p.footprint) - ST_YMin(p.footprint)) / p.grid_rows,
         ST_XMin(p.footprint) + c       * (ST_XMax(p.footprint) - ST_XMin(p.footprint)) / p.grid_cols,
         ST_YMax(p.footprint) - (r - 1) * (ST_YMax(p.footprint) - ST_YMin(p.footprint)) / p.grid_rows,
         :srid)::geometry(Polygon, :srid) AS geom
FROM carto.atlas_pages p
CROSS JOIN LATERAL generate_series(1, p.grid_cols) c
CROSS JOIN LATERAL generate_series(1, p.grid_rows) r;
ALTER TABLE carto.grid_cells ADD PRIMARY KEY (page_no, col_letter, row_num);
