CREATE VIEW IF NOT EXISTS v_router_vs_fixed AS
SELECT picked AS model,
       COUNT(*) AS turns,
       SUM(CASE WHEN outcome = 'pass_first' THEN 1 ELSE 0 END) AS passed_first,
       SUM(COALESCE(cost, 0)) AS cost
FROM route_log
GROUP BY picked;
