# DIPLO: A No-Code Workbench for Building and *Measuring* Plankton Image-Analysis Pipelines

> **Manuscript skeleton — target venue: SoftwareX (Original Software Publication).**
> JOSS fallback: this file also serves as the JOSS `paper.md`; a JOSS submission
> needs the YAML front-matter block (authors, affiliations, ORCID, `bib`) and a
> ~250–1000 word body — see the "JOSS mapping" note at the end.
> `[TODO]` markers flag content to fill before submission.

**Authors:** Veit Dausmann¹ `[+ Tim3720 / framework author, Jan Taucher, others? — confirm author list & order]`
**Affiliations:** ¹ GEOMAR Helmholtz Centre for Ocean Research Kiel `[TODO addresses]`

---

## Code metadata

| | |
|---|---|
| Current code version | `[TODO vX.Y.Z — tag a release]` |
| Permanent link to repository | https://github.com/vdausmann/DIPLO |
| Permanent link to archived version | `[TODO — mint Zenodo release DOI via GitHub integration]` |
| Legal code license | MIT |
| Code versioning system | git |
| Languages / tools | Python 3.10+, PySide6, PyTorch, OpenCV, scikit-image |
| Compilation requirements / dependencies | see `requirements.txt`; models auto-downloaded (LUCYD, ViT) |
| Documentation | https://diplo.readthedocs.io |
| Support email | `[TODO]` |

---

## 1. Motivation and significance

Plankton imaging now produces images faster than they can be analysed, and the
analysis itself is a *pipeline*: background correction, deconvolution,
segmentation, feature extraction, and classification, each with parameters and
model choices that materially change the result. In practice these choices are
made by domain scientists who are **not programmers**, and are tuned *by eye* —
a threshold is nudged, a model is retrained — with **no systematic record of
whether the change actually improved anything**.

Existing tools do not close this gap. General image platforms (Fiji/ImageJ,
napari, KNIME, Orange, ilastik) offer processing or annotation but not a
plankton-oriented, metric-anchored comparison of whole pipelines; domain
platforms (EcoTaxa) classify but do not let a user *build and evaluate the
upstream pipeline* itself. `[TODO: 3–5 sentence related-work paragraph with citations.]`

**DIPLO's contribution is to make every pipeline and model change measurable and
tunable.** It is a no-code, node-based workbench in which a scientist assembles a
pipeline from >20 processing nodes, runs it against a **fixed dataset and fixed
metrics**, and compares variants **quantitatively** rather than by impression.
This turns pipeline development into an auditable, reproducible activity and
gives non-programmers a principled way to answer "did this change help?".

## 2. Software description

### 2.1 Software architecture

DIPLO is a PySide6 desktop application built on a typed **node graph**
(`diplo_lib/core`): nodes declare typed inputs/outputs (`IOType` system —
grayscale vs. colour images, contours, scalars, options), and the graph enforces
type compatibility at connection time and executes lazily on new data.
Deep-learning components are integrated as nodes: **LUCYD** deconvolution
(Chobola et al., MICCAI 2023) and a fine-tuned **Vision Transformer** classifier
(`Veit/diplo-vit-plankton`), both auto-downloaded and cached for offline use.

Crucially, the graph engine is decoupled from the GUI: nodes and their execution
carry no user-interface dependencies, so any workflow saved as JSON can be run
**headlessly** — in a script, in continuous integration, or over an entire
dataset. A separate evaluation package (`diplo_lib/eval`) builds on this headless
engine to provide dataset ingestion, a batch runner, an extensible set of
metrics, and side-by-side comparison of results. `[TODO: architecture figure —
node graph + headless evaluation engine + data flow.]`

### 2.2 Software functionalities

- Visual, drag-and-drop construction of image-analysis pipelines (no code).
- >20 nodes: enhancement (deconvolution, threshold, morphology), detection
  (contours, ROI, region properties), classification, and visualisation/export.
- Batch processing of image directories from a single workflow.
- Save/load workflows as JSON (shareable, version-controllable).
- **Measurement & comparison layer (the core contribution).** DIPLO adopts the
  EcoTaxa export format — a folder of object images plus a tab-separated table
  (`ecotaxa_*.tsv`) — as a single *interchange between stages* and as the *unit of
  comparison*. A designated export node writes a pipeline's detections (object
  crops, a full set of morphometric descriptors, and, when available, model
  predictions in the `object_prediction` field) as a convention-compliant EcoTaxa
  archive; validated ground truth remains in `object_annotation_category`, so
  predictions never overwrite it. A headless runner executes a workflow over an
  entire dataset directory and aggregates the per-image archives into one export,
  keyed by source frame. Competing results are then scored against a **fixed,
  annotated ground-truth archive** by a **registry of metrics** — detection
  precision/recall/F1 via intersection-over-union matching, and classification
  accuracy and macro-F1 — that is *user-extensible*: a new scorecard is a small
  class that registers itself, added without modifying the core. The comparison
  step accepts any set of EcoTaxa archives — successive retrainings of a model,
  alternative pipelines, or an EcoTaxa-native prediction export — and reports them
  side by side as a table and a figure. This turns "did this change help?" from an
  impression into a reproducible measurement on fixed data.
- *(Optional / future work)* lightweight parameter sweeps for tuning. `[Keep
  scoped — hyperparameter optimisation is out of scope for this paper.]`

## 3. Illustrative examples

DIPLO's benchmarking layer supports two complementary tasks that share one
comparison mechanism. In **detection/segmentation**, raw full-frame microscopy
images are processed by a pipeline (background handling, optional deconvolution,
thresholding, morphological cleanup, and contour extraction); its output — object
crops with morphometrics — is written as an EcoTaxa archive and scored, by spatial
IoU matching against annotated frames, on how completely and accurately it finds
objects. In **classification**, an EcoTaxa archive of object crops is labelled by
the fine-tuned ViT, and successive model iterations are scored against
expert-validated labels (accuracy, macro-F1).

Because every stage speaks the same EcoTaxa format, the two tasks compose: an
upstream detector emits crops that a classifier then labels, and the same fixed
metrics compare a modular pipeline against alternatives on identical data. The
comparison consumes EcoTaxa archives directly, so a fully annotated dataset can be
uploaded once as ground truth and any number of candidates — model retrainings,
competing pipelines, or an EcoTaxa-native prediction export — measured against it.

We demonstrate the layer on `[TODO: a non-PIScO EcoTaxa dataset]`, building
`[TODO: 2–3 competing pipelines / model iterations]` and reporting their scores
side by side (Fig. 1). The complete build–run–measure–compare procedure is
provided as a reproducible script (`scripts/benchmark_demo.py`), which also runs
on synthetic data (`--demo`) so the mechanism can be exercised without external
inputs. `[TODO: comparison figure — this is Figure 1 of the paper.]`

## 4. Impact

DIPLO lowers the barrier to *rigorous* plankton image analysis: scientists can
develop, document, and defend their processing choices without writing code, and
downstream studies inherit a reproducible, cited pipeline. `[TODO: name concrete
adopters/use, e.g. the PIScO workflow that cites DIPLO as its engine.]`

## 5. Conclusions

`[TODO: 3–4 sentences — recap the measurable/tunable contribution and near-term
roadmap.]`

## Acknowledgements

This work was supported by the Initiative and Networking Fund of the Helmholtz
Association under the Helmholtz Imaging Platform (HIP) call (ZT-I-PF-4-045, DIPLO).

`[TODO: Tim3720 (original framework), collaborators.]`

## References

`[TODO: LUCYD (MICCAI 2023); plankton-imaging tools (EcoTaxa, napari, Fiji, KNIME,
ilastik); ViT (Dosovitskiy 2021); OpenCV / scikit-image.]`

---

### JOSS mapping (if using the fallback venue)

JOSS wants a short `paper.md` with YAML front-matter (`title`, `authors` with
ORCID, `affiliations`, `date`, `bibliography: paper.bib`) and a body of
**Summary** + **Statement of need** + brief functionality + acknowledgements —
plus tests and docs (now present). Map §1 → *Statement of need*, §2.2 →
*functionality*, and drop §3/§4/§5 or compress them. Note: JOSS discourages
novelty claims, so soften "measurable/tunable is novel" to "DIPLO provides…".
