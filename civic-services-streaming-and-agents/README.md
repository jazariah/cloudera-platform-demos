# Civic Services Streaming and Agents

Two small, independent components for a synthetic civic-services demonstration:
an assistant explains how to route a fictional home-business inquiry, and a
streaming pipeline detects streetlight-report surges. No live agency,
citizen records, government policies, production endpoints or model credentials
are needed.

| Component | Runs locally | Platform integration reference |
| --- | --- | --- |
| Civic Services Assistant | A catalog, read-only HTTP endpoint, and deterministic grounded response | [Agent Studio setup](platform/agent-studio/agent.md) |
| Service Request Streaming | Synthetic JSON events and an offline event-time classifier | [NiFi](platform/nifi/setup.md) → Kafka → [Flink/SSB](platform/flink/setup.md) |

## Local quickstart

From the repository root, use Python 3.10+ (standard library only):

```sh
python3 demo.py agent
python3 demo.py alerts
python3 -m unittest discover -s tests -v
```

The first command prints the two service records, source IDs, next action,
and four missing inputs. It does **not** run a language model. The second
prints the expected alert: four streetlight records in district D-01
between 15:00 and 15:05 UTC. See the inputs and output in [data](data/).

To exercise the API, run this in a separate terminal and stop with Ctrl+C:

```sh
python3 demo.py serve --port 8080
curl --fail-with-body 'http://127.0.0.1:8080/services?service=zoning'
curl --fail-with-body 'http://127.0.0.1:8080/services?service=business_licensing'
```

### Demo flow

```text
Fictional home business inquiry ──> Directory lookup ──> Grounded guidance
Synthetic requests ──> NiFi ──> Kafka ──> Flink 5m event-time bins ──> Alerts
```

1. Start with the fictional bookkeeping request; show why the licensing desk
   and zoning desk are consulted separately. Point to a source ID, then show
   an unknown service returning 404 instead of invented guidance.
2. Run the fixture through the alerts command. Compare D-01 (four events)
   with D-02 (two, below the three-event threshold). The two paths are
   intentionally independent; the assistant does not trigger or consume alerts.
3. If you have a private platform environment, follow the integration
   runbooks. The NiFi instructions are not an importable flow, the agent setup
   is not a model or workspace export, and the SQL needs a compatible
   Kafka/Flink installation and explicit site configuration.

The offline commands and fixtures are locally tested. NiFi, Kafka,
Flink/SSB and Agent Studio deployment are not validated by the local suite.
This demo cannot give real permitting advice.

---

**Author:** John Azariah ([@jazariah](https://github.com/jazariah))
