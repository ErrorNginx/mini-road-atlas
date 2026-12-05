-- 95: final city index from the labels QGIS really printed (run by `make render`, after
-- the headless render; input carto.printed_labels from output/pages/labels.json).
-- PRD §8.5: a place that is not labelled on the map must not be in the index. Small
-- towns (rank > 1) are only labelled where there is room, so "printed" is the truth.
-- Primary page = among the pages where the label is printed, the one where the point
-- lies farthest from the frame edge (as before). Never printed -> no primary row.
UPDATE carto.place_index i
SET printed = EXISTS (SELECT 1 FROM carto.printed_labels l
                      WHERE l.page_no = i.page_no AND l.place_id = i.place_id);

UPDATE carto.place_index i SET is_primary = r.is_primary
FROM (SELECT place_id, page_no,
             printed AND row_number() OVER (PARTITION BY place_id
                                            ORDER BY printed DESC, edge_dist DESC, page_no) = 1
               AS is_primary
      FROM carto.place_index) r
WHERE r.place_id = i.place_id AND r.page_no = i.page_no;
ANALYZE carto.place_index;
