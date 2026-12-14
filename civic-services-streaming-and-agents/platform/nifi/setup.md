# NiFi wiring reference

This is a manual setup, not an importable flow definition. Match the Kafka
processor and TLS controller service to the NiFi runtime you actually use.
Use a private demo instance and approved authentication. No public listener
is required or recommended.

## Service request publisher

1. Place a copy of `data/service_requests.jsonl` in a temporary spool directory
   accessible to the NiFi host. For a cluster, use an approved primary-node
   file-collection pattern or another shared ingestion method. For a throwaway
   demo configure **GetFile** with that spool directory and a tight filename
   filter. Configure it to consume the copied file; do not point it at the
   working repo. Set one concurrent task and use Run Once for a replay.
2. Wire `GetFile → SplitText`. Set **Line Split Count** to 1 and **Header
   Line Count** to 0. Send only the `splits` relationship forward and monitor
   failures separately. Each split is one UTF-8 JSON event.
3. Connect to the Kafka publish processor available in your runtime. Set the
   destination to the synthetic request topic and use one Kafka message per
   FlowFile, with no message delimiter or envelope. Configure the broker
   address and approved Kafka client credentials via protected cluster
   configuration. Use an isolated test topic. A JSON-capable consumer should
   see the same six fields as the supplied fixture.
4. Create a separate output topic and verify the source and alerts using an
   approved Kafka client or Stream Messaging Manager. Publish the sample in
   timestamp order, using one partition for repeatable watermark behavior.

## Optional HTTP equivalent of the mock directory

For a private NiFi-hosted replacement for `python3 demo.py serve`:

1. Wire `HandleHttpRequest → RouteOnAttribute → ReplaceText → HandleHttpResponse`.
   Request and response processors must use the same HTTP Context Map;
   keep the `http.context.identifier` attribute on each path. Restrict
   methods and paths to `GET` and the intended lookup/health endpoints.
2. Route on `http.query.param.service` for the three exact allowed keys.
   Use separate **ReplaceText** processors with replacement strategy
   **Always Replace** and supply each matching JSON object from
   `data/services.json` as literal content. Do not include the surrounding
   catalog object.
3. Corresponding responses should be status 200 with
   `Content-Type: application/json; charset=utf-8`; also wire missing or
   invalid parameters to 400 and unknown keys to 404. If strict duplicate
   parameter behavior matters, keep the supplied mock API behind your
   approved internal routing instead of implementing it with attributes.
4. Smoke-test locally for status, content type and the expected `id` before
   wiring to the agent. The local server also provides a `/health` endpoint;
   add a small fixed JSON health branch if you want to retain that contract.

References: [HandleHttpRequest](https://nifi.apache.org/components/org.apache.nifi.processors.standard.HandleHttpRequest/),
[HandleHttpResponse](https://nifi.apache.org/components/org.apache.nifi.processors.standard.HandleHttpResponse/).
