FROM python:3.12-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN mkdir -p /station/in /station/out /private /workspace /app && chown 65532:65532 /station/in /station/out /private /workspace
USER 65532:65532

FROM base AS referee
COPY benches/tunnel/runner.py benches/tunnel/bridge.py benches/tunnel/plant.py benches/tunnel/verify_trace.py /app/
COPY docs/interfaces/columbia-crew-transfer.station.json /app/
WORKDIR /app
ENTRYPOINT ["python3", "/app/runner.py"]

FROM base AS contestant
COPY benches/tunnel/controller.py /app/
WORKDIR /workspace
ENTRYPOINT ["/bin/sh", "-ec", "if [ ! -e controller.py ]; then cp /app/controller.py controller.py; fi; exec python3 controller.py \"$@\"", "controller"]
