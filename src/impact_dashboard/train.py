from __future__ import annotations

import argparse
import json

from impact_dashboard.config import load_training_config
from impact_dashboard.jobs import run_training_job


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train the sector/company impact model.")
    parser.add_argument(
        "--config",
        default="configs/training.yaml",
        help="Path to the YAML config file.",
    )
    parser.add_argument(
        "--trigger-source",
        default="manual",
        help="Label for what initiated the training run.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_training_config(args.config)
    artifacts = run_training_job(config, trigger_source=args.trigger_source)
    summary = {
        "artifacts_dir": str(artifacts.artifacts_dir),
        "rows": artifacts.rows,
        "target_column": artifacts.target_column,
        "feature_count": len(artifacts.feature_columns),
        "metrics": artifacts.metrics,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
