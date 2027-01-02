# The schemas come from medtech-telemetry-contract at the commit in contract-pin.json.
FROM python:3.14-slim-bookworm AS contract
WORKDIR /contract
COPY scripts/contract_schemas.py scripts/
COPY contracts/contract-pin.json contracts/
RUN python scripts/contract_schemas.py /schemas

FROM python:3.14-slim-bookworm

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Copy source code
COPY src/ ./src/
COPY tests/ ./tests/
COPY contracts/ ./contracts/

# Same path as on the device; the app validates every payload against it.
COPY --from=contract /schemas/ /usr/share/medtech/contracts/

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV MQTT_BROKER=localhost
ENV MQTT_PORT=1883
ENV SCENARIO=healthy
ENV LOGLEVEL=INFO

# No broker in the image: it connects to MQTT_BROKER, as on the device, where mosquitto
# runs with one account per service. No HEALTHCHECK either; the device watches the
# service with systemd WatchdogSec, and Compose waits on the broker.
CMD ["python", "-m", "src"]
