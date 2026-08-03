# DIPLO Paper — Kickoff / Handoff Primer

*Context packet for a focused DIPLO execution chat (started in `~/DIPLO`).
Written 2026-07-07 from a planning session. Read this first, then the linked files.*

## What DIPLO is
A no-code, node-based desktop workbench (PySide6) for plankton/microscopy image
analysis: >20 processing nodes, typed node graph, batch processing, JSON
workflows, integrated **LUCYD** deconvolution + fine-tuned **ViT** classifier.
Repo: `~/DIPLO` · GitHub: github.com/vdausmann/DIPLO · docs on ReadTheDocs.

## The paper — locked decisions
- **Core claim (the novelty):** DIPLO makes every pipeline/model change
  **measurable and tunable** against *fixed metrics on fixed data* — turning
  "tweak by eye" into auditable, reproducible pipeline development for
  non-programmers. This is the thesis; not "another image-analysis GUI."
- **Venue:** SoftwareX (Original Software Publication). **Fallback:** JOSS.
- **License:** MIT (done).
- **PIScO firewall:** demonstrate on **NON-PIScO** data (e.g. Planktoscope/M202
  or a public set). PIScO's own paper cites DIPLO; keep PIScO data out of here.
- **Scope guard:** the fixed-metric *comparison/measurement* layer is the core.
  Parameter-sweep *optimisation* stays lightweight-optional or future work — do
  NOT let hyperparameter optimisation balloon the paper.

## Already done (7 Jul 2026)
- MIT `LICENSE` + README license section fixed.
- Test suite: `tests/test_types.py` (14 tests, passing), `tests/test_import.py`,
  `pytest.ini`, `requirements-dev.txt`, `.github/workflows/tests.yml` (CI).
- `paper.md` — SoftwareX-oriented skeleton with `[TODO]` markers + JOSS mapping.
- Both hard submission gates (license, tests) are cleared.

## What's next (from DIPLO_roadmap.md) — target submit **Sept 2026**
1. **Finish/expose the fixed-metric comparison layer** — the headline feature.
   *First job: assess whether it's already built, partial, or to-be-built.*
2. Pick a **non-PIScO demo dataset**; build 2–3 competing pipelines
   (e.g. threshold-only vs. deconv+contours vs. deconv+ViT).
3. Produce the **comparison figure** (Fig. 1) + an **architecture figure**.
4. **Mint a Zenodo release DOI** via the GitHub integration.
5. **Write the metapaper** into `paper.md` (skeleton already there).

## Open questions to settle
- Author list/order (Tim3720 = original framework? Jan? others?).
- Exact state of the comparison layer in the code (drives everything).
- Demo dataset choice (must stay clear of PIScO).
- Optimisation: ship a minimal param-sweep node, or leave to future work?

## Files to read first (absolute paths — this chat runs in ~/DIPLO)
- `/Users/vdausmann/work_planner/DIPLO_kickoff.md` (this file)
- `/Users/vdausmann/work_planner/DIPLO_roadmap.md` (milestones, overlap, risks)
- `/Users/vdausmann/work_planner/memory/diplo-paper-decisions.md` (full decision log)
- `~/DIPLO/paper.md`, `~/DIPLO/README.md`, `~/DIPLO/diplo_lib/core/` (the code)

## Boundary with the PIScO paper (don't cross it)
Generic build/measure mechanism → **DIPLO**. PIScO-specific model training &
performance numbers → **PIScO Paper 1**, which cites DIPLO as its engine.
