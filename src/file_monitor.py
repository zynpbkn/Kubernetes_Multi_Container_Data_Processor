import os
import time
import logging

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

WATCH_DIR = os.getenv("WATCH_DIRECTORY", "/data")
INTERVAL  = 5  # seconds


def snapshot(directory):
    state = {}
    if not os.path.exists(directory):
        return state
    for fname in os.listdir(directory):
        fpath = os.path.join(directory, fname)
        if os.path.isfile(fpath):
            stat = os.stat(fpath)
            state[fname] = {
                "size":  stat.st_size,
                "mtime": stat.st_mtime
            }
    return state


def compare(old, new):
    for fname, info in new.items():
        if fname not in old:
            log.info(f"[NEW]      {fname} ({info['size']} bytes)")
        elif info["mtime"] != old[fname]["mtime"] or info["size"] != old[fname]["size"]:
            log.info(f"[MODIFIED] {fname} size={info['size']} bytes")

    for fname in old:
        if fname not in new:
            log.info(f"[DELETED]  {fname}")


def main():
    log.info(f"Watching directory: {WATCH_DIR}")
    previous = snapshot(WATCH_DIR)
    log.info(f"Initial state: {list(previous.keys())}")

    while True:
        time.sleep(INTERVAL)
        current = snapshot(WATCH_DIR)
        compare(previous, current)
        previous = current


if __name__ == "__main__":
    main()