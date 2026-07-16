#!/usr/bin/env python3
"""Summarise a dataset: per-image intensity statistics vs time or depth.

A first look at the data before benchmarking anything: is illumination drifting
over the deployment, does exposure change with depth, is a lens fogging up?

Works on either a directory of raw frames or an EcoTaxa export (directory or zip),
which carries its own date/time and depth metadata.

Examples
--------
    python scripts/analyse_dataset.py --dir data/frames --out results/dataset
    python scripts/analyse_dataset.py --ecotaxa export.zip --out results/dataset
    python scripts/analyse_dataset.py --dir data/frames --pattern '_d(?P<depth>\\d+(?:\\.\\d+)?)'
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diplo_lib.eval import (  # noqa: E402
    analyse_directory,
    analyse_ecotaxa_export,
    plot_stat,
)
from diplo_lib.eval.dataset import DEFAULT_FILENAME_PATTERN  # noqa: E402

STATS = ["mean", "median", "std", "min", "max"]


def main(argv=None):
    p = argparse.ArgumentParser(description="Dataset intensity statistics and drift.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--dir", help="directory of raw images")
    src.add_argument("--ecotaxa", help="EcoTaxa export (directory or zip)")
    p.add_argument("--pattern", default=DEFAULT_FILENAME_PATTERN,
                   help="filename regex with named groups (timestamp/depth); --dir only")
    p.add_argument("--limit", type=int, help="only analyse the first N images")
    p.add_argument("--stat", default="mean", choices=STATS, help="statistic to plot")
    p.add_argument("--out", default="dataset_stats", help="output directory")
    args = p.parse_args(argv)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.dir:
        stats = analyse_directory(args.dir, filename_pattern=args.pattern, limit=args.limit)
    else:
        stats = analyse_ecotaxa_export(args.ecotaxa, limit=args.limit)

    if not len(stats):
        print("No images found.")
        return 1

    print(f"\nDataset: {stats.source}")
    for key, value in stats.summary().items():
        print(f"  {key:<24} {value:.6g}")

    csv_path = stats.to_csv(out_dir / "image_stats.csv")
    print(f"\nWrote table: {csv_path}")

    # Always plot against acquisition order; add time/depth when the metadata allows.
    for axis in ("index", "timestamp", "depth"):
        try:
            fig = plot_stat(stats, out_dir / f"{args.stat}_vs_{axis}.png", y=args.stat, x=axis)
        except ValueError as e:
            print(f"Skipped {args.stat} vs {axis}: {e}")
            continue
        print(f"Wrote figure: {fig}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
