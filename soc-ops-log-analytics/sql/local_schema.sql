CREATE TABLE security_events (
  event_id TEXT PRIMARY KEY, event_ts TEXT NOT NULL, host_id TEXT NOT NULL,
  category TEXT NOT NULL, action TEXT NOT NULL, source_ip TEXT NOT NULL,
  destination_port INTEGER NOT NULL
);
CREATE TABLE operations_logs (
  log_id TEXT PRIMARY KEY, event_ts TEXT NOT NULL, host_id TEXT NOT NULL,
  component TEXT NOT NULL, level TEXT NOT NULL, message TEXT NOT NULL,
  environment TEXT NOT NULL
);
CREATE INDEX operations_host_time ON operations_logs(host_id, event_ts);
