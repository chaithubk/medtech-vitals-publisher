# The schemas come from medtech-telemetry-contract at the commit in contract-pin.json.
FROM python:3.11-slim-bookworm AS contract
WORKDIR /contract
COPY scripts/contract_schemas.py scripts/
COPY contracts/contract-pin.json contracts/
RUN python scripts/contract_schemas.py /schemas

FROM python:3.11-slim-bookworm

WORKDIR /app

# Install Mosquitto MQTT broker for local development and integration testing
RUN apt-get update && \
    apt-get install -y --no-install-recommends mosquitto mosquitto-clients && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements and install. setuptools and wheel only build packages, so they do not stay.
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt && \
    pip uninstall -y setuptools wheel

# Copy source code
COPY src/ ./src/
COPY tests/ ./tests/
COPY contracts/ ./contracts/
COPY mosquitto.conf /etc/mosquitto/mosquitto.conf

# Same path as on the device; the app validates every payload against it.
COPY --from=contract /schemas/ /usr/share/medtech/contracts/

# Startup script: launch mosquitto broker then the Python simulator
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV MQTT_BROKER=localhost
ENV MQTT_PORT=1883
ENV SCENARIO=healthy
ENV LOGLEVEL=INFO

HEALTHCHECK --interval=5s --timeout=5s --start-period=15s --retries=3 \
    CMD mosquitto_pub -h localhost -p ${MQTT_PORT:-1883} -t medtech/health/probe -m ping || exit 1

CMD ["/entrypoint.sh"]