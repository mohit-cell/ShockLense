from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from impact_dashboard.config import load_training_config
from impact_dashboard.db import apply_schema_file, upsert_dataframe


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seed PostgreSQL tables from CSV files.")
    parser.add_argument("--config", default="configs/training.yaml", help="Postgres config file.")
    parser.add_argument("--source-dir", default="data/raw", help="Directory containing company/sector/macro/event CSVs.")
    parser.add_argument("--schema-file", default="db/schema.sql", help="SQL schema file to apply before seeding.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = load_training_config(args.config)
    if config.postgres is None:
        raise ValueError("The provided config is not using PostgreSQL.")

    source_dir = Path(args.source_dir).resolve()
    apply_schema_file(config.postgres, args.schema_file)

    company = pd.read_csv(source_dir / "company.csv")
    sector = pd.read_csv(source_dir / "sector.csv")
    macro = pd.read_csv(source_dir / "macro.csv")
    event = pd.read_csv(source_dir / "event.csv")

    upsert_dataframe(config.postgres, config.postgres.tables.company_table, company, ["date", "ticker"])
    upsert_dataframe(config.postgres, config.postgres.tables.sector_table, sector, ["date", "sector"])
    upsert_dataframe(config.postgres, config.postgres.tables.macro_table, macro, ["date"])
    upsert_dataframe(config.postgres, config.postgres.tables.event_table, event, ["date", "event_name"])

    print(f"Seeded PostgreSQL tables in schema {config.postgres.schema}")


if __name__ == "__main__":
    main()
