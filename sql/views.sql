-- One row per supplier: how reliable is it?
DROP VIEW IF EXISTS v_supplier_kpi;
CREATE VIEW v_supplier_kpi AS
WITH good AS (
    SELECT supplier_id,
           COUNT(*)                                          AS good_rows,
           SUM(days_late > 0)                                AS late_rows,
           SUM(delivered_qty < ordered_qty)                  AS short_rows,
           AVG(CASE WHEN days_late > 0 THEN days_late END)   AS avg_days_late
    FROM deliveries GROUP BY supplier_id
),
bad AS (SELECT supplier_id, COUNT(*) AS error_rows FROM errors GROUP BY supplier_id)
SELECT g.supplier_id,
       g.good_rows,
       COALESCE(b.error_rows, 0)                                      AS error_rows,
       ROUND(100.0 * (g.good_rows - g.late_rows) / g.good_rows, 1)    AS on_time_pct,
       ROUND(100.0 * (g.good_rows - g.short_rows) / g.good_rows, 1)   AS complete_pct,
       ROUND(100.0 * COALESCE(b.error_rows, 0)
             / (g.good_rows + COALESCE(b.error_rows, 0)), 1)          AS error_pct,
       ROUND(g.avg_days_late, 1)                                      AS avg_days_late,
       RANK() OVER (ORDER BY 1.0 * g.late_rows / g.good_rows DESC)    AS late_rank
FROM good g LEFT JOIN bad b USING (supplier_id);

-- One row per month, with a 3-month moving on-time rate from a window function
DROP VIEW IF EXISTS v_monthly_kpi;
CREATE VIEW v_monthly_kpi AS
WITH m AS (
    SELECT substr(planned_date, 1, 7) AS month,
           COUNT(*) AS rows_total, SUM(days_late = 0) AS rows_on_time
    FROM deliveries GROUP BY 1
)
SELECT month, rows_total,
       ROUND(100.0 * rows_on_time / rows_total, 1) AS on_time_pct,
       ROUND(100.0 * SUM(rows_on_time) OVER w / SUM(rows_total) OVER w, 1) AS on_time_pct_3_months
FROM m WINDOW w AS (ORDER BY month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW);

DROP VIEW IF EXISTS v_open_cases;
CREATE VIEW v_open_cases AS
SELECT c.case_id, d.supplier_id, d.po_number, c.order_line_id, c.case_type, c.priority,
       d.days_late, d.ordered_qty - d.delivered_qty AS missing_qty, d.planned_date
FROM cases c JOIN deliveries d USING (order_line_id)
WHERE c.status = 'Open'
ORDER BY c.priority = 'High' DESC, d.days_late DESC;
