# Model Setup Guide for Researchers

This guide covers how to configure and share the ViT classification and LUCYD deconvolution models with other researchers.

## Quick Start

### For end-users (running DIPLO with default models)

1. **ViT Classification:** Automatically downloads from Hugging Face Hub on first run
2. **LUCYD Deconvolution:** Automatically downloads from Zenodo on first run
3. Both are cached to `~/.cache/diplo/models/` for offline use

No manual setup required!

---

## For Researchers: Publishing Your Models

### Step 1: Train Your Models

You've already created custom models:
- **ViT model:** Trained classification model (e.g., for plankton species)
- **LUCYD model:** Fine-tuned or custom deconvolution model

### Step 2A: Share ViT Classification Model on Hugging Face Hub

1. Create a free Hugging Face account: https://huggingface.co/join

2. Install the HF CLI:
   ```bash
   pip install huggingface-hub
   ```

3. Login:
   ```bash
   huggingface-cli login
   ```

4. Upload your trained model:
   ```bash
   huggingface-cli upload your-username/diplo-vit-plankton ./path/to/model --repo-type model
   ```

5. Update DIPLO to use your model:
   - Edit: `diplo_lib/core/custom_nodes.py`
   - In `ClassificationNode.__init__`:
     ```python
     self.hf_model_id = "your-username/diplo-vit-plankton"
     ```

6. Researchers can now download and use your model automatically!

**Advantages:**
- Free, unlimited hosting
- Integration with `transformers` library (automatic caching)
- Easy version control and community feedback
- Citable via Hugging Face

---

### Step 2B: Share LUCYD Deconvolution Model on Zenodo

1. Create a free Zenodo account: https://zenodo.org/signup

2. Create a new record for your model:
   - Click "New Upload"
   - Title: "LUCYD Deconvolution Model for [Your Domain]"
   - Add your `lucyd-edof-plankton_231204.pth` file
   - Add publication info, references, DOI

3. Publish the record
   - Note the **Record ID** (e.g., 1234567)
   - Get the direct download link:  
     `https://zenodo.org/record/1234567/files/lucyd-edof-plankton_231204.pth`

4. Update DIPLO to use your model:
   - Edit: `diplo_lib/core/custom_nodes.py`
   - In `DeconvolutionNode.__init__`:
     ```python
     self.zenodo_url = "https://zenodo.org/record/1234567/files/lucyd-edof-plankton_231204.pth"
     ```

5. Researchers can now download and use your model automatically!

**Advantages:**
- Free, permanent hosting
- Automatic DOI generation (citable in publications!)
- Download tracking and statistics
- Version control with data preservation
- Perfect for reproducible research

---

## Step 3: Update Documentation

### In your project README:

```markdown
## Models

This project uses:

- **ViT Classification:** [your-username/diplo-vit-plankton](https://huggingface.co/your-username/diplo-vit-plankton) on Hugging Face Hub
- **LUCYD Deconvolution:** [Zenodo:1234567](https://zenodo.org/record/1234567) with DOI: [10.5281/zenodo.1234567](https://doi.org/10.5281/zenodo.1234567)

Models are automatically downloaded and cached on first use.
```

### In citations:

Include model DOIs in your paper/thesis:

```bibtex
@software{your_name_2024_vit_model,
  author = {Your Name},
  title = {DIPLO ViT Classification Model},
  year = {2024},
  url = {https://huggingface.co/your-username/diplo-vit-plankton}
}

@software{your_name_2024_lucyd_model,
  author = {Your Name},
  title = {Fine-tuned LUCYD Deconvolution Model},
  year = {2024},
  doi = {10.5281/zenodo.1234567},
  url = {https://zenodo.org/record/1234567}
}
```

---

## Architecture Overview

```
ClassificationNode
├─ Hugging Face Hub
│  └─ Auto-downloads & caches to ~/.cache/huggingface/
└─ Fallback: diplo_lib/core/models/ (if local copy available)

DeconvolutionNode
├─ Zenodo (via model_utils.load_lucyd_model_with_cache)
│  └─ Auto-downloads & caches to ~/.cache/diplo/models/
└─ Fallback: diplo_lib/core/models/ (if local copy available)
```

The `model_utils.py` module handles all downloads, caching, and errors gracefully.

---

## Testing Your Setup

1. **Test HF Hub integration:**
   ```python
   from transformers import ViTForImageClassification
   model = ViTForImageClassification.from_pretrained("your-username/diplo-vit-plankton")
   ```

2. **Test Zenodo integration:**
   ```python
   from diplo_lib.core.model_utils import load_lucyd_model_with_cache
   path = load_lucyd_model_with_cache(
       "https://zenodo.org/record/YOUR_ID/files/lucyd-edof-plankton_231204.pth",
       "lucyd-edof-plankton_231204.pth"
   )
   print(path)
   ```

3. **Test full workflow:**
   - Run DIPLO with your updates
   - Run classification and deconvolution nodes
   - Check `~/.cache/` for cached models

---

## Reference: Model Files

See [diplo_lib/core/models/README.md](diplo_lib/core/models/README.md) for detailed model information.
