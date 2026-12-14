SELECT host_id, component,
       SUM(CASE WHEN level = 'ERROR' THEN 1 ELSE 0 END) AS error_count,
       SUM(CASE WHEN level = 'WARN' THEN 1 ELSE 0 END) AS warning_count,
       COUNT(*) AS total_logs
FROM operations_logs
GROUP BY host_id, component
ORDER BY error_count DESC, host_id, component;
