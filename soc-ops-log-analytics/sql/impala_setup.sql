-- Run in Hue/Impala as a lab owner. Confirm Iceberg v2 and write access first.
-- Pick a new lab database to avoid colliding with existing tables.
CREATE DATABASE IF NOT EXISTS telemetry_demo;
USE telemetry_demo;
CREATE TABLE IF NOT EXISTS security_events (
  event_id STRING, event_ts TIMESTAMP, host_id STRING, category STRING,
  action STRING, source_ip STRING, destination_port INT
) STORED BY ICEBERG TBLPROPERTIES ('format-version' = '2');

CREATE TABLE IF NOT EXISTS operations_logs (
  log_id STRING, event_ts TIMESTAMP, host_id STRING, component STRING,
  level STRING, message STRING, environment STRING
) STORED BY ICEBERG TBLPROPERTIES ('format-version' = '2');
