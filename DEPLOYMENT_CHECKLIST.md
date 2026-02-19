# DIPLO Deployment Checklist

Use this checklist to track progress on deploying DIPLO with models and documentation to the research community.

---

## Phase 1: Code Setup (✅ COMPLETED)

- [x] Create `environment.yaml` with tested dependency versions
- [x] Create `requirements.txt` for pip installation
- [x] Update `README.md` with tested versions and GPU support info
- [x] Create `diplo_lib/core/model_utils.py` with download/cache utilities
- [x] Refactor `ClassificationNode` to use Hugging Face Hub (auto-download, auto-cache)
- [x] Refactor `DeconvolutionNode` to use Zenodo (auto-download, auto-cache)
- [x] Reorganize Add Node menu into 3 logical categories (Image Enhancement, Detection & Classification, Plotting)
- [x] Create `.readthedocs.yml` for automated documentation builds
- [x] Create `docs/` directory with complete Sphinx documentation
- [x] Document all 20 nodes with inputs, outputs, parameters, underlying functions
- [x] Write usage guides for Source Tab and Workflow Tab
- [x] Create `diplo_lib/core/models/README.md` with setup/troubleshooting
- [x] Create `MODEL_SETUP_GUIDE.md` for researcher model publishing workflow

**Status:** Ready to commit and push to GitHub

---

## Phase 2: Local Testing (⏳ IN PROGRESS)

- [ ] **Test application launch:** Verify DIPLO runs without errors with cv_app environment
  ```bash
  cd /Users/vdausmann/DIPLO
  python app.py
  ```
  - [ ] Source Tab loads and displays correctly
  - [ ] Workflow Tab loads and displays correctly
  - [ ] Add Node menu shows 3 categories (Image Enhancement, Detection and Classification, Plotting)

- [ ] **Test ViT model auto-download:**
  ```python
  # Run classification on sample image
  # Should auto-download from HF Hub on first run
  # Check: ~/.cache/huggingface/hub/ for model files
  ```
  - [ ] Model downloads without errors
  - [ ] Classification produces expected output
  - [ ] Model is cached for offline use

- [ ] **Test LUCYD model auto-download:**
  ```python
  # Run deconvolution on sample image
  # Should auto-download from Zenodo (or fallback to local)
  # Check: ~/.cache/diplo/models/ for model files
  ```
  - [ ] Model downloads without errors (or uses fallback)
  - [ ] Deconvolution produces expected output
  - [ ] Model is cached for offline use

- [ ] **Test offline fallback:**
  - [ ] Disconnect from network
  - [ ] Run classification and deconvolution again
  - [ ] Verify they work from cache

- [ ] **Test documentation locally:**
  ```bash
  cd /Users/vdausmann/DIPLO/docs
  make html
  open _build/html/index.html
  ```
  - [ ] HTML builds without errors
  - [ ] All 20 nodes are documented
  - [ ] Links and references work correctly

---

## Phase 3: Model Publishing (⏳ PENDING USER ACTION)

### Option A: Using Default Models (No Action Required)
- [x] ClassificationNode uses google/vit-base-patch16-224 (pre-hosted on HF Hub)
- [x] DeconvolutionNode uses fallback to local diplo_lib/core/models/lucyd-edof-plankton_231204.pth

**→ This is the current configuration. Researchers can run DIPLO immediately.**

### Option B: Publishing Custom Trained Models (OPTIONAL ENHANCEMENT)

#### ViT Classification Model
- [ ] Create Hugging Face Hub account: https://huggingface.co/join
- [ ] Train/finalize custom ViT model (or prepare existing trained model)
- [ ] Upload to HF Hub:
  ```bash
  huggingface-cli upload your-username/diplo-vit-plankton ./path/to/model --repo-type model
  ```
- [ ] Note your username (`your-username`)
- [ ] Update `diplo_lib/core/custom_nodes.py`:
  ```python
  # In ClassificationNode.__init__, line ~665:
  self.hf_model_id = "your-username/diplo-vit-plankton"  # Update this
  ```
- [ ] Test the updated model loads correctly
- [ ] Commit changes: `git add custom_nodes.py && git commit -m "Use custom ViT model from HuggingFace"`

#### LUCYD Deconvolution Model
- [ ] Create Zenodo account: https://zenodo.org/signup
- [ ] Prepare your LUCYD model file (e.g., `lucyd-custom-model.pth`)
- [ ] Create new upload on Zenodo
  - [ ] Title: "LUCYD Deconvolution Model for [Your Domain]"
  - [ ] Upload your `.pth` file
  - [ ] Add description, references, authors
  - [ ] Publish record
- [ ] Note your Record ID (e.g., 1234567)
- [ ] Get direct download URL from Zenodo:
  ```
  https://zenodo.org/record/1234567/files/lucyd-custom-model.pth
  ```
- [ ] Update `diplo_lib/core/custom_nodes.py`:
  ```python
  # In DeconvolutionNode.__init__, line ~1220:
  self.zenodo_url = "https://zenodo.org/record/1234567/files/lucyd-custom-model.pth"  # Update this
  ```
- [ ] Test the updated model loads correctly
- [ ] Commit changes: `git add custom_nodes.py && git commit -m "Use LUCYD model published on Zenodo"`

#### Update Documentation
- [ ] Update `README.md` with model citations and DOIs
- [ ] Update `MODEL_SETUP_GUIDE.md` with your actual HF Hub and Zenodo URLs
- [ ] Commit: `git add README.md MODEL_SETUP_GUIDE.md && git commit -m "Document published models and DOIs"`

---

## Phase 4: GitHub/GitLab Synchronization (⏳ PENDING)

- [ ] Commit all changes locally:
  ```bash
  cd /Users/vdausmann/DIPLO
  git add -A
  git commit -m "Complete documentation, model distribution, and UI reorganization"
  ```

- [ ] Verify `.gitignore` excludes model files:
  ```bash
  cat .gitignore | grep -E "\.pth|\.safetensors"
  ```
  - [ ] Should show `*.pth` and/or `*.safetensors` (models not committed)

- [ ] Push to GitHub (or GitLab):
  ```bash
  git push origin main  # or master, depending on your branch
  ```

- [ ] Verify remote has all changes:
  ```bash
  git log --oneline -10  # Check local history
  git push --force origin main  # If needed for force sync
  ```

---

## Phase 5: ReadTheDocs Publication (⏳ PENDING)

- [ ] Create ReadTheDocs account: https://readthedocs.org/
- [ ] Sign in with GitHub account
- [ ] Click "Import a Project"
- [ ] Find and select `vdausmann/DIPLO` repository
  - [ ] If not listed, click "Refresh" to sync GitHub repos
- [ ] ReadTheDocs will auto-detect `.readthedocs.yml`
- [ ] Enable "Build PDFs" in project settings (optional)
- [ ] Trigger initial build:
  - [ ] Click "Build Version" button
  - [ ] Wait for build to complete (usually 1-2 minutes)
  - [ ] Check build logs for errors
- [ ] Verify documentation is live:
  - [ ] Open `https://diplo.readthedocs.io/` (or your custom domain)
  - [ ] Check all 20 nodes are documented
  - [ ] Verify usage guides render correctly
- [ ] (Optional) Set up GitHub webhook for auto-builds:
  - [ ] ReadTheDocs will show webhook URL
  - [ ] Add to GitHub repo Settings → Webhooks
  - [ ] Documentation will now rebuild on every push

**Final Documentation URL:** `https://diplo.readthedocs.io/` (or custom domain)

---

## Phase 6: Community Sharing & Citation (⏳ FUTURE)

- [ ] Share DIPLO GitHub URL with research community
- [ ] Include model DOIs in publications:
  - [ ] HF Hub URL for ViT classification
  - [ ] Zenodo DOI for LUCYD deconvolution
- [ ] Write blog post or paper describing DIPLO pipeline
- [ ] Add research applications using DIPLO to project wiki
- [ ] Accept community contributions (PRs, issues)

---

## Verification Checklist

After completing Phase 5, verify:

**Code Quality:**
- [ ] No Python syntax errors: `python -m py_compile diplo_lib/**/*.py`
- [ ] No missing imports
- [ ] Models auto-download on first run
- [ ] Offline fallback works (cached models used)

**Documentation:**
- [ ] ReadTheDocs builds successfully
- [ ] All 20 nodes documented with examples
- [ ] Usage guides cover both Source and Workflow tabs
- [ ] Model setup instructions are clear
- [ ] Download links work (HF Hub and Zenodo)

**User Experience:**
- [ ] New user can install: `conda env create -f environment.yaml`
- [ ] New user can run: `python app.py`
- [ ] First-time model download works without action
- [ ] Offline mode works after first download
- [ ] Error messages are user-friendly

**Research Reproducibility:**
- [ ] ViT model version is pinned (HF model ID)
- [ ] LUCYD model version is pinned (Zenodo URL + DOI)
- [ ] All dependencies have tested versions in `environment.yaml`
- [ ] README includes GPU acceleration notes
- [ ] Model papers are cited in documentation

---

## Quick Command Reference

```bash
# Test locally
cd /Users/vdausmann/DIPLO
conda env create -f environment.yaml
conda activate diplo
python app.py

# Build docs
cd docs && make html && open _build/html/index.html

# Commit and push
git add -A
git commit -m "Your message here"
git push origin main

# Check git status
git status
git log --oneline -5
```

---

## Support Resources

- **Model Setup Guide:** [MODEL_SETUP_GUIDE.md](MODEL_SETUP_GUIDE.md)
- **Sphinx Documentation:** [docs/](docs/)
- **Model Utilities:** [diplo_lib/core/model_utils.py](diplo_lib/core/model_utils.py)
- **Hugging Face Hub:** https://huggingface.co/
- **Zenodo:** https://zenodo.org/
- **ReadTheDocs:** https://readthedocs.org/

---

## Estimated Timeline

| Phase | Duration | Status |
|-------|----------|--------|
| Phase 1: Code Setup | 0 (completed) | ✅ DONE |
| Phase 2: Local Testing | 1-2 hours | ⏳ Start here |
| Phase 3: Model Publishing | 0.5-1 hour (optional) | ⏳ Optional |
| Phase 4: GitHub Sync | 10 minutes | ⏳ Quick |
| Phase 5: ReadTheDocs | 15 minutes + 2 min build | ⏳ Automated |
| **Total** | **~2-3 hours** | 🎯 **Ready** |

---

## Notes

- **Phase 1 is complete.** All code, documentation, and utilities have been created and are ready to use.
- **Phase 2 should be done next.** Test the application locally to ensure everything works.
- **Phases 3-5 are optional/one-time steps** to publish your work to researchers.
- **Models are configured to work immediately** with default google/vit-base-patch16-224 and local LUCYD fallback.
- **No models need to be committed to Git.** They auto-download on first run.

---

**Last Updated:** During hybrid model distribution implementation  
**Maintained By:** DIPLO Development Team  
**Next Review:** After Phase 2 local testing completes
