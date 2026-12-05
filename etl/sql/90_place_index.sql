-- 90: city index (PRD §8.5), derived from places + atlas_pages + grid_cells.
-- Only places that are labelled on the map (rank <= max_rank_shown) are indexed.
-- Every state page of the place's own state that contains it gets a row; the primary
-- page is the one where the point lies farthest from the frame edge.
-- This is the PROVISIONAL index: after rendering, 95_index_printed.sql keeps only the
-- pages where QGIS really printed the label (column printed) and re-picks the primary.
-- psql vars: max_rank_shown.
CREATE TABLE carto.place_index AS
WITH cand AS (
  SELECT pl.place_id, pl.name, pl.state, p.page_no,
         ST_Distance(pl.geom, ST_Boundary(p.footprint)) AS edge_dist,
         pl.geom
  FROM carto.places pl
  JOIN carto.atlas_pages p
    ON p.kind = 'state' AND p.state = pl.state AND ST_Contains(p.footprint, pl.geom)
  WHERE pl.rank <= :max_rank_shown
)
SELECT c.place_id, c.name, c.state, c.page_no,
       g.cell_label, c.edge_dist, NULL::boolean AS printed,
       row_number() OVER (PARTITION BY c.place_id ORDER BY c.edge_dist DESC, c.page_no) = 1
         AS is_primary
FROM cand c
-- a point exactly on a cell edge touches two cells: take the first (west, then north)
CROSS JOIN LATERAL (
  SELECT cell_label FROM carto.grid_cells g
  WHERE g.page_no = c.page_no AND ST_Intersects(g.geom, c.geom)
  ORDER BY g.col_letter, g.row_num LIMIT 1) g;
ALTER TABLE carto.place_index ADD PRIMARY KEY (place_id, page_no);
