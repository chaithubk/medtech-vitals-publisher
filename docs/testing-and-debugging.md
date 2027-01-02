# Testing and debugging

Moved from the root README. Code layout, how to watch the messages, run tests and check the broker.

## Module Structure

```
src/
├── __init__.py          # Package metadata (name/version)
├── __main__.py          # python -m src entry point
├── config.py            # All env-var-driven configuration
├── schema.py            # v2 payload dataclass + SIRS/qSOFA helpers
├── progression.py       # Multi-stage sepsis progression engine
├── synthea_bridge.py    # Synthea CSV reader / FHIR bridge
└── simulator.py         # VitalsSimulator orchestrator + MQTTClient
```

## Verifying Messages

**From inside the dev container**, which runs its own broker, subscribe with `mosquitto_sub`:
```bash
# Vitals payload
mosquitto_sub -h localhost -p 1883 -t medtech/vitals/latest -v

# Publisher online/offline status
mosquitto_sub -h localhost -p 1883 -t medtech/vitals/status -v
```

**From a browser on Windows/macOS** — use the HiveMQ WebSocket client:
1. Open **http://www.hivemq.com/demos/websocket-client/**
2. Set Host: `localhost`, Port: `9001`, Path: `/`.
3. Click **Connect** — status turns green.
4. Subscribe to `medtech/vitals/latest`.
5. Run the simulator; messages appear in real time.

**Desktop GUI** — [MQTT Explorer](https://mqtt-explorer.com/) connects directly
to `localhost:1883` (TCP) and shows all topics with live message history.

## Running Tests

```bash
# All tests (no broker required — MQTT is fully mocked)
python -m pytest -q

# With coverage
python -m pytest --cov=src --cov-report=term-missing
```

## Checking the Broker

```bash
# Is Mosquitto running?
ps aux | grep mosquitto | grep -v grep

# What ports is it listening on?
netstat -lntp | grep -E '1883|9001'
```
