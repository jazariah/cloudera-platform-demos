# Flink SQL / SQL Stream Builder reference

Use a runtime supporting Flink SQL window table-valued functions, computed
`TIMESTAMP_LTZ` columns, watermarks and a compatible Kafka SQL connector
with JSON format support. Test your exact runtime and connector versions
together; this repo does not bundle runtime or connector binaries.

1. Create dedicated Kafka request and alert topics. Use one input partition
   for the sample and isolate topics and consumer group from any existing data.
   Replace every angle-bracket placeholder in `streetlight_surges.sql`.
2. Use the approved Kafka connection configuration for your cluster in both
   source and sink. In SQL Stream Builder the publisher and sink may instead
   be defined with platform-managed table/catalog registration; preserve
   physical names and types, the computed event timestamp and the watermark.
   Do not commit broker addresses or authentication properties for your site.
3. Set the Flink SQL session's local time zone to UTC
   (`SET 'table.local-time-zone' = 'UTC';` on a standard SQL client, or use
   the corresponding job/session setting in a managed UI). Create the two
   tables, then launch the INSERT as a streaming job.
4. Publish `data/service_requests.jsonl` in timestamp order. The first
   closed five-minute bin should emit a `streetlight_surge` for district
   `D-01`, window 15:00–15:05 UTC, count 4. The trailing later records
   advance Flink's watermark so the first window can close. Verify the result
   in the alert topic; the Flink JSON timestamp wire representation need not
   match the Python demo character for character.

The offline classifier computes over the complete fixture; it does not
emulate stream watermarks. In the real job, windows emit on watermark
progress, and late arrivals after window close do not update the alert.
This minimal demo counts records, not unique requests. Repeat runs on
the same topic can inflate counts. Use fresh topics/group for clean runs
and add explicit event IDs, deduplication and production monitoring before
adapting to a durable service. Never provide the broker/admin credentials
to the agent.

References: [Flink SQL time zones and event time](https://nightlies.apache.org/flink/flink-docs-release-1.20/docs/dev/table/timezone/),
[Flink Kafka SQL connector](https://nightlies.apache.org/flink/flink-docs-stable/docs/connectors/table/kafka/).
