import os
import sys
import logging
import urllib.request

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

DATA_DIR = "/data"
OUTPUT_FILE = os.path.join(DATA_DIR, "apache_logs.txt")
URL = os.getenv(
    "EXTERNAL_DATASETS",
    "https://raw.githubusercontent.com/elastic/examples/master/Common%20Data%20Formats/apache_logs/apache_logs"
)


def download():
    os.makedirs(DATA_DIR, exist_ok=True)
    log.info(f"Downloading log file from: {URL}")

    try:
        urllib.request.urlretrieve(URL, OUTPUT_FILE)
    except Exception as e:
        log.error(f"Download failed: {e}")
        sys.exit(1)

    size = os.path.getsize(OUTPUT_FILE)
    if size == 0:
        log.error("Downloaded file is empty.")
        sys.exit(1)

    log.info(f"Download complete. File size: {size} bytes -> {OUTPUT_FILE}")


if __name__ == "__main__":
    download()