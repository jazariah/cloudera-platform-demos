-- Spark or Impala; replace the run ID to match the publisher command.
SELECT COALESCE(SUM(raw_n), 0) AS raw_rows, COALESCE(SUM(parsed_n), 0) AS parsed_rows,
       COALESCE(SUM(exception_n), 0) AS exception_rows
FROM (
  SELECT COUNT(*) AS raw_n, 0 AS parsed_n, 0 AS exception_n
  FROM hl7_demo.raw_messages WHERE run_id = 'local_demo_1'
  UNION ALL
  SELECT 0, COUNT(*), 0 FROM hl7_demo.parsed_events WHERE run_id = 'local_demo_1'
  UNION ALL
  SELECT 0, 0, COUNT(*) FROM hl7_demo.exceptions WHERE run_id = 'local_demo_1'
) counts;

SELECT trigger, location, COUNT(*) AS events
FROM hl7_demo.parsed_events
WHERE run_id = 'local_demo_1'
GROUP BY trigger, location
ORDER BY trigger, location;

SELECT reason, COUNT(*) AS events
FROM hl7_demo.exceptions
WHERE run_id = 'local_demo_1'
GROUP BY reason ORDER BY reason;

-- Expect no rows: parsed IDs are unique within this demo run.
SELECT sender_app, sender_facility, control_id, COUNT(*) AS n
FROM hl7_demo.parsed_events WHERE run_id = 'local_demo_1'
GROUP BY sender_app, sender_facility, control_id
HAVING COUNT(*) > 1;
