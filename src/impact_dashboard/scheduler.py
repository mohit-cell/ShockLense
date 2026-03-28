from __future__ import annotations

import argparse
from datetime import datetime, timedelta
import time
from zoneinfo import ZoneInfo

from impact_dashboard.config import TrainingConfig, load_training_config
from impact_dashboard.jobs import run_ingestion_job, run_market_refresh_job, run_training_job


def _next_daily_run(schedule_timezone: str, hour: int, minute: int, *, now: datetime | None = None) -> datetime:
    current = now or datetime.now(ZoneInfo(schedule_timezone))
    candidate = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= current:
        candidate += timedelta(days=1)
    return candidate


def _next_market_refresh_run(
    schedule_timezone: str,
    interval_hours: int,
    minute_offset: int,
    *,
    now: datetime | None = None,
) -> datetime:
    if interval_hours <= 0:
        raise ValueError("market_refresh.interval_hours must be greater than 0.")

    current = now or datetime.now(ZoneInfo(schedule_timezone))
    candidate = current.replace(minute=minute_offset, second=0, microsecond=0)
    if candidate <= current:
        candidate += timedelta(hours=1)
    while candidate.hour % interval_hours != 0:
        candidate += timedelta(hours=1)
        candidate = candidate.replace(minute=minute_offset, second=0, microsecond=0)
    return candidate


def _scheduled_actions(config: TrainingConfig, now: datetime) -> list[tuple[str, datetime]]:
    actions: list[tuple[str, datetime]] = []
    timezone_name = config.schedule.timezone

    if config.market_refresh.enabled:
        actions.append(
            (
                "market_refresh",
                _next_market_refresh_run(
                    timezone_name,
                    config.market_refresh.interval_hours,
                    config.market_refresh.minute_offset,
                    now=now,
                ),
            )
        )
    if config.schedule.enabled:
        actions.append(
            (
                "daily_pipeline",
                _next_daily_run(
                    timezone_name,
                    config.schedule.daily_hour,
                    config.schedule.daily_minute,
                    now=now,
                ),
            )
        )
    return actions


def _run_market_refresh(config: TrainingConfig) -> None:
    print("Starting scheduled market refresh...")
    run_market_refresh_job(config, trigger_source="scheduler_market_refresh")


def _run_daily_pipeline(config: TrainingConfig) -> None:
    print("Starting scheduled daily pipeline...")
    if config.schedule.run_ingestion_before_training:
        print("Running ingestion step before training...")
        run_ingestion_job(config, trigger_source="scheduler_daily_ingestion")
    run_training_job(config, trigger_source="scheduler_daily_training")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the unified market refresh and training scheduler.")
    parser.add_argument("--config", default="configs/training.yaml", help="Path to the YAML config file.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_training_config(args.config)
    if not config.market_refresh.enabled and not config.schedule.enabled:
        raise ValueError("Both market_refresh and schedule are disabled in the provided config.")

    timezone_name = config.schedule.timezone
    timezone = ZoneInfo(timezone_name)
    priority = {"market_refresh": 0, "daily_pipeline": 1}

    while True:
        now = datetime.now(timezone)
        scheduled_actions = _scheduled_actions(config, now)
        if not scheduled_actions:
            raise ValueError("No scheduled actions are enabled in the provided config.")

        action_descriptions = ", ".join(f"{name} at {run_at.isoformat()}" for name, run_at in scheduled_actions)
        next_run = min(run_at for _, run_at in scheduled_actions)
        seconds_to_wait = max(1.0, (next_run - now).total_seconds())
        print(f"Next scheduled actions: {action_descriptions}")
        time.sleep(seconds_to_wait)

        executed_actions: set[str] = set()
        while True:
            wake_time = datetime.now(timezone)
            due_actions = [
                (name, run_at)
                for name, run_at in scheduled_actions
                if name not in executed_actions and run_at <= wake_time + timedelta(seconds=1)
            ]
            if not due_actions:
                break
            due_actions.sort(key=lambda item: (item[1], priority[item[0]]))

            for action_name, _ in due_actions:
                if action_name == "market_refresh":
                    _run_market_refresh(config)
                elif action_name == "daily_pipeline":
                    _run_daily_pipeline(config)
                executed_actions.add(action_name)


if __name__ == "__main__":
    main()
