from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


SECTOR_COMPANIES = {
    ("Energy", "XLE"): [("XOM", "Exxon Mobil"), ("CVX", "Chevron"), ("SLB", "Schlumberger")],
    ("Financials", "XLF"): [("JPM", "JPMorgan Chase"), ("GS", "Goldman Sachs"), ("BAC", "Bank of America")],
    ("Health Care", "XLV"): [("UNH", "UnitedHealth"), ("JNJ", "Johnson & Johnson"), ("PFE", "Pfizer")],
    ("Industrials", "XLI"): [("LMT", "Lockheed Martin"), ("RTX", "RTX"), ("CAT", "Caterpillar")],
    ("Technology", "XLK"): [("AAPL", "Apple"), ("MSFT", "Microsoft"), ("NVDA", "NVIDIA")],
}


def _positive_price_series(start_price: float, returns: np.ndarray) -> np.ndarray:
    clipped = np.clip(returns, -0.18, 0.18)
    return start_price * np.cumprod(1.0 + clipped)


def generate_sample_data(output_dir: Path, start: str, end: str, seed: int) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start=start, end=end)
    n_dates = len(dates)

    event_indices = np.sort(rng.choice(np.arange(15, n_dates - 15), size=14, replace=False))
    event_types = ["military", "sanctions", "supply", "diplomacy"]
    regions = ["global", "europe", "middle-east", "asia"]
    event_rows = []
    raw_event_signal = np.zeros(n_dates)
    for idx, event_index in enumerate(event_indices, start=1):
        severity = float(rng.integers(25, 95))
        raw_event_signal[event_index] += severity / 10_000.0
        event_rows.append(
            {
                "date": dates[event_index],
                "event_name": f"Shock Event {idx:02d}",
                "event_type": rng.choice(event_types),
                "region": rng.choice(regions),
                "severity": severity,
            }
        )
    event = pd.DataFrame(event_rows).sort_values("date").reset_index(drop=True)

    decayed_signal = np.zeros(n_dates)
    for idx in range(n_dates):
        prior = decayed_signal[idx - 1] * 0.68 if idx > 0 else 0.0
        decayed_signal[idx] = raw_event_signal[idx] + prior

    oil_return = 0.0005 + 0.75 * decayed_signal + rng.normal(0.0, 0.011, n_dates)
    sp500_return = 0.0004 - 0.28 * decayed_signal + rng.normal(0.0, 0.008, n_dates)
    rate_change = np.where(np.arange(n_dates) % 21 == 0, rng.normal(0.0, 0.035, n_dates), 0.0)
    rate_change += rng.normal(0.0, 0.002, n_dates)
    fed_rate = 4.4 + np.cumsum(rate_change)
    cpi_change = 0.0006 + rng.normal(0.0, 0.00025, n_dates)
    cpi = 300.0 * np.cumprod(1.0 + cpi_change)

    macro = pd.DataFrame(
        {
            "date": dates,
            "oil": _positive_price_series(82.0, oil_return),
            "cpi": cpi,
            "fed_rate": fed_rate,
            "sp500": _positive_price_series(470.0, sp500_return),
        }
    )

    sector_specs = {
        "Energy": {"market": 0.40, "oil": 1.05, "rate": -0.05, "shock": 0.65, "noise": 0.007, "start": 92.0},
        "Financials": {"market": 0.95, "oil": 0.08, "rate": 0.32, "shock": 0.18, "noise": 0.007, "start": 84.0},
        "Health Care": {"market": 0.55, "oil": -0.06, "rate": -0.04, "shock": 0.10, "noise": 0.006, "start": 78.0},
        "Industrials": {"market": 0.92, "oil": 0.22, "rate": 0.12, "shock": 0.26, "noise": 0.007, "start": 88.0},
        "Technology": {"market": 1.20, "oil": -0.15, "rate": -0.36, "shock": 0.21, "noise": 0.009, "start": 108.0},
    }

    sector_rows = []
    company_rows = []
    for (sector_name, sector_etf), companies in SECTOR_COMPANIES.items():
        sector_spec = sector_specs[sector_name]
        sector_state = np.zeros(n_dates)
        for idx in range(n_dates):
            prior_state = sector_state[idx - 1] * 0.74 if idx > 0 else 0.0
            sector_state[idx] = (
                prior_state
                + 0.20 * sector_spec["oil"] * oil_return[idx]
                + 0.85 * sector_spec["shock"] * decayed_signal[idx]
                + rng.normal(0.0, sector_spec["noise"] / 3.0)
            )
        sector_returns = (
            0.00035
            + sector_spec["market"] * sp500_return
            + sector_spec["rate"] * rate_change
            + sector_state
            + rng.normal(0.0, sector_spec["noise"], n_dates)
        )
        sector_prices = _positive_price_series(sector_spec["start"], sector_returns)

        sector_rows.extend(
            {
                "date": date,
                "sector": sector_name,
                "sector_etf": sector_etf,
                "close": close,
            }
            for date, close in zip(dates, sector_prices, strict=True)
        )

        for ticker, company_name in companies:
            company_noise = rng.normal(0.0, 0.006, n_dates)
            oil_multiplier = rng.uniform(-0.25, 0.35)
            shock_multiplier = rng.uniform(0.10, 0.32)
            relative_market = rng.uniform(-0.12, 0.12)
            company_state = np.zeros(n_dates)
            for idx in range(n_dates):
                prior_state = company_state[idx - 1] * 0.80 if idx > 0 else 0.0
                company_state[idx] = (
                    prior_state
                    + 0.45 * oil_multiplier * oil_return[idx]
                    + shock_multiplier * decayed_signal[idx]
                    + rng.normal(0.0, 0.0025)
                )
            company_returns = (
                sector_returns
                + company_state
                + relative_market * sp500_return
                + company_noise
            )
            start_price = rng.uniform(55.0, 190.0)
            company_prices = _positive_price_series(start_price, company_returns)
            company_rows.extend(
                {
                    "date": date,
                    "ticker": ticker,
                    "company": company_name,
                    "sector": sector_name,
                    "close": close,
                }
                for date, close in zip(dates, company_prices, strict=True)
            )

    company = pd.DataFrame(company_rows)
    sector = pd.DataFrame(sector_rows)

    company.to_csv(output_dir / "company.csv", index=False)
    sector.to_csv(output_dir / "sector.csv", index=False)
    macro.to_csv(output_dir / "macro.csv", index=False)
    event.to_csv(output_dir / "event.csv", index=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate sample market-impact training data.")
    parser.add_argument("--output", default="data/raw", help="Directory for generated CSV files.")
    parser.add_argument("--start", default="2024-01-01", help="Start date for the sample data.")
    parser.add_argument("--end", default="2025-12-31", help="End date for the sample data.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for deterministic output.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    generate_sample_data(Path(args.output).resolve(), args.start, args.end, args.seed)
    print(f"Generated sample data in {Path(args.output).resolve()}")


if __name__ == "__main__":
    main()
