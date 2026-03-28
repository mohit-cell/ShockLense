from __future__ import annotations

import argparse
from datetime import datetime, timedelta
import time
from zoneinfo import ZoneInfo

from impact_dashboard.config import load_training_config
from impact_dashboard.jobs import run_market_refresh_job


def _next_run(schedule_timezone: str, interval_hours: int, minute_offset: int) -> datetime:
    now = datetime.now(ZoneInfo(schedule_timezone))
    candidate = now.replace(minute=minute_offset, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(hours=1)
    candidate = candidate.replace(second=0, microsecond=0)
    while candidate.hour % interval_hours != 0:
        candidate += timedelta(hours=1)
        candidate = candidate.replace(minute=minute_offset, second=0, microsecond=0)
    return candidate


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the hourly market refresh scheduler.")
    parser.add_argument("--config", default="configs/training.yaml", help="Path to the YAML config file.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_training_config(args.config)
    if not config.market_refresh.enabled:
        raise ValueError("Market refresh is disabled in the provided config.")

    while True:
        next_run = _next_run(
            schedule_timezone=config.schedule.timezone,
            interval_hours=config.market_refresh.interval_hours,
            minute_offset=config.market_refresh.minute_offset,
        )
        seconds_to_wait = max(1.0, (next_run - datetime.now(ZoneInfo(config.schedule.timezone))).total_seconds())
        print(f"Next market refresh scheduled for {next_run.isoformat()}")
        time.sleep(seconds_to_wait)
        print("Starting scheduled market refresh...")
        run_market_refresh_job(config, trigger_source="market_scheduler")


if __name__ == "__main__":
    main()
