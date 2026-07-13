#!/usr/bin/env python3
"""Benchmark competing DIPLO results against a fixed ground truth.

This is the paper's mechanism as a script: take one annotated ground-truth
EcoTaxa archive and several candidates, score every candidate against it, and
write a comparison table + figure. Candidates can be:

  * EcoTaxa archives you already have (e.g. a ViT iteration's predictions, or an
    EcoTaxa-native predicted export), passed with --candidate NAME=PATH, or
  * workflows to run over a dataset directory, passed with --workflow NAME=PATH
    together with --dataset DIR (each is run headless into an archive first).

Examples
--------
Compare two prediction archives against ground truth::

    python scripts/benchmark_demo.py \
        --ground-truth data/annotated_export \
        --candidate vit_v1=runs/vit_v1_export \
        --candidate vit_v2=runs/vit_v2_export \
        --metric classification_accuracy --metric classification_macro_f1 \
        --out results/benchmark

Run competing workflows over a dataset, then compare::

    python scripts/benchmark_demo.py \
        --ground-truth data/annotated_export \
        --dataset data/frames \
        --workflow opencv=Workflows/opencv_detect.json \
        --workflow joint=Workflows/yolo_detect.json \
        --metric detection_prf \
        --out results/benchmark

Try it now with no data::

    python scripts/benchmark_demo.py --demo --out results/benchmark_demo
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running from a source checkout without installation.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diplo_lib.eval import (  # noqa: E402
    compare,
    plot_comparison,
    run_workflow_over_directory,
)

DEFAULT_METRICS = ["classification_accuracy", "classification_macro_f1"]


def _parse_named(pairs: list[str]) -> dict[str, str]:
    """Parse repeated NAME=PATH options into a dict, preserving order."""
    out: dict[str, str] = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise SystemExit(f"expected NAME=PATH, got: {pair!r}")
        name, path = pair.split("=", 1)
        out[name.strip()] = path.strip()
    return out


def _build_demo(out_dir: Path):
    """Synthesize a ground truth and two candidate archives, no external data."""
    import numpy as np
    from diplo_lib.eval import EcoTaxaWriteRecord, write_ecotaxa_export

    def write(dirpath, labels, field):
        records = []
        for oid, lab in labels.items():
            kw = dict(object_id=oid, image=np.zeros((4, 4, 3), dtype=np.uint8))
            if field == "prediction":
                kw.update(prediction=lab, status="predicted")
            else:
                kw.update(category=lab, status="validated")
            records.append(EcoTaxaWriteRecord(**kw))
        write_ecotaxa_export(records, dirpath)
        return dirpath

    truth = {f"obj_{i:03d}": ("Copepoda" if i % 2 == 0 else "Asteroidea") for i in range(20)}
    gt = write(out_dir / "ground_truth", truth, field="category")

    # vit_v1: 18/20 correct; vit_v2: 14/20 correct.
    v1 = dict(truth)
    for oid in ("obj_003", "obj_011"):
        v1[oid] = "Copepoda" if truth[oid] != "Copepoda" else "Asteroidea"
    v2 = dict(truth)
    for oid in ("obj_001", "obj_003", "obj_005", "obj_007", "obj_009", "obj_011"):
        v2[oid] = "Copepoda" if truth[oid] != "Copepoda" else "Asteroidea"

    candidates = {
        "vit_v1": write(out_dir / "vit_v1", v1, field="prediction"),
        "vit_v2": write(out_dir / "vit_v2", v2, field="prediction"),
    }
    return gt, candidates, DEFAULT_METRICS


def main(argv=None):
    p = argparse.ArgumentParser(description="Benchmark DIPLO results against ground truth.")
    p.add_argument("--ground-truth", help="EcoTaxa archive (dir or zip) with validated labels")
    p.add_argument("--candidate", action="append", default=[], metavar="NAME=PATH",
                   help="a candidate EcoTaxa archive (repeatable)")
    p.add_argument("--workflow", action="append", default=[], metavar="NAME=PATH",
                   help="a workflow JSON to run over --dataset into a candidate (repeatable)")
    p.add_argument("--dataset", help="image directory to run --workflow candidates over")
    p.add_argument("--metric", action="append", default=[], metavar="NAME",
                   help=f"metric to apply (repeatable); default: {', '.join(DEFAULT_METRICS)}")
    p.add_argument("--out", default="benchmark_out", help="output directory for table + figures")
    p.add_argument("--demo", action="store_true", help="run on synthetic data, no inputs needed")
    args = p.parse_args(argv)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.demo:
        ground_truth, candidates, metrics = _build_demo(out_dir)
    else:
        if not args.ground_truth:
            p.error("--ground-truth is required (or use --demo)")
        ground_truth = args.ground_truth
        metrics = args.metric or DEFAULT_METRICS

        candidates: dict[str, object] = dict(_parse_named(args.candidate))

        workflows = _parse_named(args.workflow)
        if workflows:
            if not args.dataset:
                p.error("--dataset is required when using --workflow")
            runs_dir = out_dir / "runs"
            for name, wf_path in workflows.items():
                print(f"Running workflow {name!r} over {args.dataset} ...")
                run = run_workflow_over_directory(wf_path, args.dataset, runs_dir / name)
                print(f"  -> {run.n_objects} objects from {run.n_frames} frames")
                candidates[name] = run.export_dir

        if not candidates:
            p.error("provide at least one --candidate or --workflow")

    result = compare(ground_truth, candidates, metrics=metrics,
                     ground_truth_name=Path(str(ground_truth)).name)

    print()
    print(result)
    print()

    csv_path = result.to_csv(out_dir / "comparison.csv")
    print(f"Wrote table: {csv_path}")
    for score in result.score_columns():
        fig = plot_comparison(result, out_dir / f"{score.replace('.', '__')}.png", score=score)
        print(f"Wrote figure: {fig}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
