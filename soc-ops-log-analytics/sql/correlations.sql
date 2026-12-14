-- Shared SQLite / Impala SQL. Input timestamps are UTC, and all fixtures have seconds.
-- Show candidate correlations, not causal findings. Multiple matches may be valid.
SELECT s.event_id, o.log_id, s.host_id, s.event_ts AS security_time,
       o.event_ts AS operations_time, o.component, o.message,
       UNIX_TIMESTAMP(o.event_ts) - UNIX_TIMESTAMP(s.event_ts) AS seconds_after
FROM security_events s
JOIN operations_logs o ON o.host_id = s.host_id
WHERE s.category = 'firewall'
  AND s.action = 'deny'
  AND o.level = 'ERROR'
  AND UNIX_TIMESTAMP(o.event_ts) - UNIX_TIMESTAMP(s.event_ts) BETWEEN 0 AND 900
ORDER BY s.event_ts, s.event_id, o.event_ts, o.log_id;
