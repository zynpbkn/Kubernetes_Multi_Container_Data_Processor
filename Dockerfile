# Stage 1: Builder
FROM python:3.12-slim AS builder

RUN apt-get update && apt-get install -y \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Stage 2: data-initializer (init container)
FROM python:3.12-slim AS data-initializer

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

WORKDIR /app
COPY src/data_downloader.py /app/src/data_downloader.py

CMD ["python", "/app/src/data_downloader.py"]

# Stage 3: data-processor (main container)
FROM python:3.12-slim AS data-processor

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

WORKDIR /app
COPY src/log_processor.py /app/src/log_processor.py

CMD ["python", "/app/src/log_processor.py"]

# Stage 4: file-monitor (sidecar 1)
FROM python:3.12-slim AS file-monitor

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

WORKDIR /app
COPY src/file_monitor.py /app/src/file_monitor.py

CMD ["python", "/app/src/file_monitor.py"]

# Stage 5: metrics-collector (sidecar 2)
FROM python:3.12-slim AS metrics-collector

COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

WORKDIR /app
COPY src/metrics_collector.py /app/src/metrics_collector.py

CMD ["python", "/app/src/metrics_collector.py"]