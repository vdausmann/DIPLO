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
`[TODO: architecture figure — node graph + data flow.]`

### 2.2 Software functionalities

- Visual, drag-and-drop construction of image-analysis pipelines (no code).
- >20 nodes: enhancement (deconvolution, threshold, morphology), detection
  (contours, ROI, region properties), classification, and visualisation/export.
- Batch processing of image directories from a single workflow.
- Save/load workflows as JSON (shareable, version-controllable).
- **Measurement & comparison layer** `[TODO — describe the fixed-metric,
  fixed-dataset comparison capability; this is the paper's core claim and the
  feature to foreground/finish.]`
- *(Optional / future work)* lightweight parameter sweeps for tuning. `[Keep
  scoped — do not let hyperparameter optimisation balloon the paper.]`

## 3. Illustrative examples

**The demonstration that proves the core claim.** Using a `[TODO: non-PIScO
microscopy dataset — keeps the firewall with the PIScO application paper]`, build
2–3 competing pipelines (e.g. threshold-only vs. deconvolution + contours vs.
deconvolution + ViT) and show DIPLO reporting them side-by-side against fixed
metrics: object counts, size distributions, and per-class classification
agreement. `[TODO: comparison figure — this is Figure 1 of the paper.]`

## 4. Impact

DIPLO lowers the barrier to *rigorous* plankton image analysis: scientists can
develop, document, and defend their processing choices without writing code, and
downstream studies inherit a reproducible, cited pipeline. `[TODO: name concrete
adopters/use, e.g. the PIScO workflow that cites DIPLO as its engine.]`

## 5. Conclusions

`[TODO: 3–4 sentences — recap the measurable/tunable contribution and near-term
roadmap.]`

## Acknowledgements

`[TODO: funding, Tim3720 (original framework), collaborators.]`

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
