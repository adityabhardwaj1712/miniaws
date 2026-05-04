"""
agent.py — Standalone monitoring agent.
Collects CPU, RAM, disk, and uptime metrics using psutil.
POSTs to the backend API every N seconds using an API key.

Usage:
    python agent.py --server-id 1 --api-key mcp_xxx --endpoint http://localhost:8000 --interval 30
"""

import argparse
import json
import logging
import platform
import time
import urllib.request
import urllib.error

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("minicloud-agent")


def collect_metrics() -> dict:
    """Collect system metrics using psutil."""
    import psutil

    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    boot = psutil.boot_time()
    uptime = int(time.time() - boot)

    # Load average (Unix only, returns 0.0 on Windows)
    try:
        load = psutil.getloadavg()[0]
    except (AttributeError, OSError):
        load = 0.0

    return {
        "cpu_pct": round(cpu, 1),
        "ram_pct": round(mem.percent, 1),
        "disk_pct": round(disk.percent, 1),
        "load_avg": round(load, 2),
        "uptime_sec": uptime,
    }


def send_metrics(endpoint: str, server_id: int, api_key: str, metrics: dict) -> bool:
    """POST metrics to the backend API."""
    url = f"{endpoint}/api/v1/metrics/ingest"
    payload = json.dumps({"server_id": server_id, **metrics}).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": api_key,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status == 201:
                logger.info("Metrics sent: CPU=%.1f%% RAM=%.1f%% Disk=%.1f%%",
                            metrics["cpu_pct"], metrics["ram_pct"], metrics["disk_pct"])
                return True
            else:
                logger.warning("Unexpected status: %d", resp.status)
                return False
    except urllib.error.HTTPError as e:
        logger.error("HTTP error %d: %s", e.code, e.read().decode()[:200])
        return False
    except Exception as e:
        logger.error("Connection error: %s", e)
        return False


def main() -> None:
    """Main agent loop with exponential backoff on failures."""
    parser = argparse.ArgumentParser(description="MiniCloud Monitoring Agent")
    parser.add_argument("--server-id", type=int, required=True, help="Server ID in platform")
    parser.add_argument("--api-key", type=str, required=True, help="API key for authentication")
    parser.add_argument("--endpoint", type=str, default="http://localhost:8000", help="Backend URL")
    parser.add_argument("--interval", type=int, default=30, help="Collection interval (seconds)")
    args = parser.parse_args()

    logger.info("MiniCloud Agent starting on %s", platform.node())
    logger.info("Server ID: %d | Endpoint: %s | Interval: %ds", args.server_id, args.endpoint, args.interval)

    backoff = 1
    max_backoff = 60

    while True:
        try:
            metrics = collect_metrics()
            success = send_metrics(args.endpoint, args.server_id, args.api_key, metrics)
            if success:
                backoff = 1
                time.sleep(args.interval)
            else:
                time.sleep(min(backoff, max_backoff))
                backoff *= 2
        except KeyboardInterrupt:
            logger.info("Agent stopped by user")
            break
        except Exception as e:
            logger.error("Unexpected error: %s", e)
            time.sleep(min(backoff, max_backoff))
            backoff *= 2


if __name__ == "__main__":
    main()
