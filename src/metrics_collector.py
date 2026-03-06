import os
import time
import logging

import psutil

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

INTERVAL  = int(os.getenv("METRICS_INTERVAL", "30"))
DATA_DIR  = "/data"


def collect():
    cpu    = psutil.cpu_percent(interval=1)
    mem    = psutil.virtual_memory()
    disk   = psutil.disk_usage(DATA_DIR) if os.path.exists(DATA_DIR) else None

    log.info(
        f"CPU: {cpu}% | "
        f"MEM: {mem.percent}% (used={mem.used // 1024 // 1024}MB / total={mem.total // 1024 // 1024}MB)"
    )

    if disk:
        log.info(
            f"DISK ({DATA_DIR}): {disk.percent}% used "
            f"({disk.used // 1024 // 1024}MB / {disk.total // 1024 // 1024}MB)"
        )


def main():
    log.info(f"Metrics collector started. Interval: {INTERVAL}s")
    while True:
        collect()
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()