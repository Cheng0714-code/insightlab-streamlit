"""Regenerate the bundled CSV: python scripts/generate_sample_data.py"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from insightlab.sample_data import SEED, generate_retail_data  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the synthetic retail sample dataset.")
    parser.add_argument("--output", type=Path, default=Path("data/retail_sales.csv"))
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--days", type=int, default=180)
    args = parser.parse_args()
    frame = generate_retail_data(seed=args.seed, days=args.days)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False, encoding="utf-8-sig")
    print(f"Wrote {len(frame):,} rows x {frame.shape[1]} columns to {args.output}")


if __name__ == "__main__":
    main()
