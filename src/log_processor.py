import os
import re
import csv
import time
import logging
from datetime import datetime

import redis
import psycopg2

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger(__name__)

DATA_DIR       = "/data"
INPUT_FILE     = os.path.join(DATA_DIR, "apache_logs.txt")
OUTPUT_CSV     = os.path.join(DATA_DIR, "processed_logs.csv")
INTERVAL       = int(os.getenv("PROCESSING_INTERVAL", "60"))

POSTGRES_HOST  = os.getenv("POSTGRES_HOST", "postgres-service")
POSTGRES_PORT  = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB    = os.getenv("POSTGRES_DB", "logsdb")
POSTGRES_USER  = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASS  = os.getenv("POSTGRES_PASSWORD", "password")

REDIS_HOST     = os.getenv("REDIS_HOST", "redis-service")
REDIS_PORT     = int(os.getenv("REDIS_PORT", "6379"))

# Apache Combined Log Format
LOG_PATTERN = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<url>\S+) \S+" '
    r'(?P<status>\d{3}) (?P<size>\S+)'
)


def connect_postgres():
    log.info("Connecting to PostgreSQL...")
    for attempt in range(10):
        try:
            conn = psycopg2.connect(
                host=POSTGRES_HOST,
                port=POSTGRES_PORT,
                dbname=POSTGRES_DB,
                user=POSTGRES_USER,
                password=POSTGRES_PASS
            )
            log.info("PostgreSQL connection established.")
            return conn
        except psycopg2.OperationalError as e:
            log.warning(f"Attempt {attempt + 1}/10 failed: {e}")
            time.sleep(5)
    log.error("Could not connect to PostgreSQL.")
    return None


def connect_redis():
    log.info("Connecting to Redis...")
    for attempt in range(10):
        try:
            r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            r.ping()
            log.info("Redis connection established.")
            return r
        except redis.exceptions.ConnectionError as e:
            log.warning(f"Attempt {attempt + 1}/10 failed: {e}")
            time.sleep(5)
    log.error("Could not connect to Redis.")
    return None


def create_table(conn):
    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS apache_logs (
                id          SERIAL PRIMARY KEY,
                ip_address  VARCHAR(45),
                timestamp   VARCHAR(50),
                method      VARCHAR(10),
                url         TEXT,
                status_code SMALLINT,
                size        INTEGER,
                created_at  TIMESTAMP DEFAULT NOW()
            )
        """)
    conn.commit()
    log.info("Table 'apache_logs' ready.")


def parse_line(line):
    match = LOG_PATTERN.match(line)
    if not match:
        return None
    size = match.group("size")
    return {
        "ip":        match.group("ip"),
        "timestamp": match.group("timestamp"),
        "method":    match.group("method"),
        "url":       match.group("url"),
        "status":    int(match.group("status")),
        "size":      int(size) if size.isdigit() else 0
    }


def process(conn, r):
    if not os.path.exists(INPUT_FILE):
        log.warning(f"Input file not found: {INPUT_FILE}")
        return

    log.info(f"Processing: {INPUT_FILE}")
    records = []

    with open(INPUT_FILE, "r", errors="replace") as f:
        for line in f:
            parsed = parse_line(line.strip())
            if parsed:
                records.append(parsed)

    if not records:
        log.warning("No valid log lines found.")
        return

    # Write CSV
    with open(OUTPUT_CSV, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["ip", "timestamp", "method", "url", "status", "size"])
        writer.writeheader()
        writer.writerows(records)
    log.info(f"CSV written: {OUTPUT_CSV} ({len(records)} records)")

    # Insert into PostgreSQL
    if conn:
        with conn.cursor() as cur:
            for rec in records:
                cur.execute(
                    "INSERT INTO apache_logs (ip_address, timestamp, method, url, status_code, size) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (rec["ip"], rec["timestamp"], rec["method"], rec["url"], rec["status"], rec["size"])
                )
        conn.commit()
        log.info(f"Inserted {len(records)} records into PostgreSQL.")

    # Cache in Redis
    if r:
        pipe = r.pipeline()
        for rec in records:
            ip = rec["ip"]
            pipe.incr(f"ip_count:{ip}")
            pipe.lpush("recent_ips", ip)
        pipe.ltrim("recent_ips", 0, 99)
        pipe.execute()
        log.info("Redis cache updated.")


def main():
    conn = connect_postgres()
    r    = connect_redis()

    if conn:
        create_table(conn)

    while True:
        process(conn, r)
        log.info(f"Sleeping {INTERVAL}s...")
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
    