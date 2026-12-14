-- Assumes the current Spark catalog is configured for Iceberg.
-- Replace hl7_demo consistently if using another namespace.
CREATE NAMESPACE IF NOT EXISTS hl7_demo;

CREATE TABLE IF NOT EXISTS hl7_demo.raw_messages (
  delivery_number BIGINT, origin STRING, payload_sha256 STRING, payload STRING, run_id STRING
) USING iceberg;

CREATE TABLE IF NOT EXISTS hl7_demo.parsed_events (
  delivery_number BIGINT, origin STRING, payload_sha256 STRING, sender_app STRING,
  sender_facility STRING, control_id STRING, trigger STRING, message_timestamp_text STRING,
  patient_id STRING, location STRING, run_id STRING
) USING iceberg;

CREATE TABLE IF NOT EXISTS hl7_demo.exceptions (
  delivery_number BIGINT, origin STRING, payload_sha256 STRING, reason STRING, run_id STRING
) USING iceberg;
