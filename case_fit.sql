WITH orientations AS (
  SELECT instrument, length_mm, width_mm, height_mm, padding, 0 AS turned FROM instruments
  UNION ALL
  SELECT instrument, width_mm, length_mm, height_mm, padding, 1 AS turned
  FROM instruments WHERE can_turn = 1 AND length_mm <> width_mm
), candidates AS (
  SELECT i.instrument, c.case_id, i.turned,
         c.length_mm - i.length_mm - 2 * i.padding AS along,
         c.width_mm - i.width_mm - 2 * i.padding AS across,
         c.height_mm - i.height_mm - 2 * i.padding AS vertical,
         c.length_mm * c.width_mm * c.height_mm AS case_volume
  FROM orientations AS i
  JOIN cases AS c ON i.length_mm + 2 * i.padding <= c.length_mm
                 AND i.width_mm + 2 * i.padding <= c.width_mm
                 AND i.height_mm + 2 * i.padding <= c.height_mm
), ranked AS (
  SELECT *, ROW_NUMBER() OVER (
    PARTITION BY instrument, case_id
    ORDER BY MIN(along, across, vertical) DESC, ABS(along - across), turned
  ) AS orientation_rank
  FROM candidates
)
SELECT instrument, case_id, turned, along, across, vertical, case_volume
FROM ranked
WHERE orientation_rank = 1
ORDER BY instrument, case_volume, case_id;
