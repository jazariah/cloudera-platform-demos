-- Example Flink SQL. This file has manual placeholders, not Flink variables.
-- Configure the matching Kafka connector and security settings before running.
-- Set the session time zone to UTC (see the runbook) so window fields are UTC.
CREATE TABLE service_requests (
  request_id STRING,
  event_time_ms BIGINT,
  district STRING,
  category STRING,
  `source` STRING,
  synthetic BOOLEAN,
  event_time AS TO_TIMESTAMP_LTZ(event_time_ms, 3),
  WATERMARK FOR event_time AS event_time - INTERVAL '1' MINUTE
) WITH (
  'connector' = 'kafka',
  'topic' = '<REQUEST_TOPIC>',
  'properties.bootstrap.servers' = '<KAFKA_BROKERS>',
  'properties.group.id' = '<FRESH_DEMO_GROUP>',
  'scan.startup.mode' = 'earliest-offset',
  'format' = 'json',
  'json.ignore-parse-errors' = 'false'
);

CREATE TABLE service_alerts (
  alert_type STRING,
  district STRING,
  window_start_utc TIMESTAMP(3),
  window_end_utc TIMESTAMP(3),
  event_count BIGINT,
  synthetic BOOLEAN
) WITH (
  'connector' = 'kafka',
  'topic' = '<ALERT_TOPIC>',
  'properties.bootstrap.servers' = '<KAFKA_BROKERS>',
  'format' = 'json'
);

INSERT INTO service_alerts
SELECT
  CAST('streetlight_surge' AS STRING),
  district,
  window_start,
  window_end,
  COUNT(*),
  TRUE
FROM TABLE(
  TUMBLE(TABLE service_requests, DESCRIPTOR(event_time), INTERVAL '5' MINUTE)
)
WHERE synthetic IS TRUE AND category = 'streetlight'
  AND district IS NOT NULL AND district <> ''
GROUP BY district, window_start, window_end
HAVING COUNT(*) >= 3;
