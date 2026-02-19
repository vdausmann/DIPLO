# Developer Guide – Using Custom Models with DIPLO

This guide explains how to integrate your own trained models into DIPLO. If you've fine-tuned a Vision Transformer for classification or trained a custom deconvolution model, follow these steps.

## Prerequisites

- DIPLO installed and running locally (see [README.md](README.md))
- A trained PyTorch model file
- (Optional) Hugging Face or Zenodo account for sharing with other researchers

---

## Part 1: Test Your Model Locally

### For Classification Models (Vision Transformer)

1. **Export your trained model**:
   ```python
   from transformers import ViTForImageClassification
   
   model = ViTForImageClassification.from_pretrained("google/vit-base-patch16-224")
   # ... train or fine-tune ...
   model.save_pretrained("./my-trained-vit")
   ```

2. **Edit `diplo_lib/core/custom_nodes.py`** (line ~688):
   ```python
   class ClassificationNode(Node):
       def __init__(self, graph: Graph):
           # ... existing code ...
           self.hf_model_id = "../my-trained-vit"  # Local path for testing
   ```

3. **Test locally**:
   ```bash
   python app.py
   # Create a workflow, add ClassificationNode, run it
   # Check Results/ for output
   ```

4. **If it works**, proceed to "Part 2: Share Your Model".

### For Deconvolution Models

1. **Export your trained model**:
   ```python
   import torch
   torch.save(model.state_dict(), "./my-lucyd-model.pth")
   ```

2. **Copy to local directory** (for testing):
   ```bash
   cp ./my-lucyd-model.pth ./diplo_lib/core/models/
   ```

3. **Edit `diplo_lib/core/custom_nodes.py`** (line ~1240):
   ```python
   class DeconvolutionNode(Node):
       def __init__(self, graph: Graph):
           # ... existing code ...
           self.zenodo_url = "file://./diplo_lib/core/models/my-lucyd-model.pth"  # Local fallback
   ```

4. **Test locally**:
   ```bash
   python app.py
   # Create a workflow, add DeconvolutionNode, run it
   # Check Results/ for output
   ```

5. **If it works**, proceed to "Part 2: Share Your Model".

---

## Part 2: Share Your Model

Once your model works locally, you can share it with other researchers via Hugging Face Hub or Zenodo for automatic downloading.

### Option A: Share Classification Model on Hugging Face Hub

Hugging Face Hub is the easiest way to distribute Vision Transformer models. They'll be automatically downloaded by users.

#### Step 1: Create Hugging Face Account

1. Go to [huggingface.co](https://huggingface.co)
2. Click "Sign Up" and create a free account
3. Click your profile → "Settings" → "Access Tokens"
4. Create a new token with "write" permissions
5. Copy the token

#### Step 2: Upload Your Model

```bash
# Install HF CLI if not already installed
pip install huggingface-hub

# Login with your token
huggingface-cli login
# Paste your token when prompted

# Upload your model
huggingface-cli upload YOUR-USERNAME/diplo-custom-vit ./my-trained-vit --repo-type model
```

Replace `YOUR-USERNAME` with your HF username (e.g., `jdoe`).

#### Step 3: Update DIPLO

1. Go to your uploaded model on Hugging Face: `https://huggingface.co/YOUR-USERNAME/diplo-custom-vit`

2. Edit `diplo_lib/core/custom_nodes.py` (line ~688):
   ```python
   class ClassificationNode(Node):
       def __init__(self, graph: Graph):
           # ... existing code ...
           self.hf_model_id = "YOUR-USERNAME/diplo-custom-vit"  # Update this!
   ```

3. **Test it works**:
   ```bash
   python app.py
   # Run classification on an image
   # Should download from HF Hub automatically
   ```

4. **Share with others**:
   - Share the Hugging Face URL: `https://huggingface.co/YOUR-USERNAME/diplo-custom-vit`
   - They'll get automatic downloads when they use ClassificationNode

#### Step 4: Document Your Model

Add a README to your Hugging Face model page with:
- Model description (what it does, what it's trained on)
- Training dataset details
- Performance metrics
- Example usage in DIPLO
- Citation information

**Example README**:
```markdown
# DIPLO Custom ViT Model

Fine-tuned Vision Transformer for plankton classification.

## Model Details

- **Base Model**: google/vit-base-patch16-224
- **Training Data**: 10,000 plankton images from [dataset name]
- **Classes**: 25 plankton species
- **Accuracy**: 94.5% on test set

## Use in DIPLO

1. Update `diplo_lib/core/custom_nodes.py` line 688:
   ```python
   self.hf_model_id = "YOUR-USERNAME/diplo-custom-vit"
   ```
2. Run: `python app.py`
3. Model auto-downloads on first classification

## Citation

If you use this model, please cite:
- Original ViT: [google/vit-base](https://huggingface.co/google/vit-base-patch16-224)
- This work: [Your Citation]
```

---

### Option B: Share Deconvolution Model on Zenodo

Zenodo provides permanent archival and automatic DOI generation – perfect for research reproducibility.

#### Step 1: Create Zenodo Account

1. Go to [zenodo.org](https://zenodo.org)
2. Click "Sign Up" → create account (free)

#### Step 2: Create Record for Your Model

1. Click "New Upload"
2. **Upload File**: Select your `my-lucyd-model.pth` file
3. **Title**: "DIPLO LUCYD Deconvolution Model – [Your Domain]"
4. **Description**:
   ```
   Fine-tuned LUCYD deconvolution model for [application].
   
   Architecture: LUCYD (Chobola et al., MICCAI 2023)
   Training Dataset: [Name and source]
   Use in DIPLO: See usage instructions below.
   
   [Add any other details about your model]
   ```
5. **Creators**: Add your name and affiliation
6. **Upload Type**: Select "Software"
7. **Topics**: Add "image-processing", "microscopy", "deconvolution"
8. Click "Publish"

#### Step 3: Get Your Download URL

1. After publishing, you'll get a record ID (e.g., `1234567`)
2. Find the direct download link:
   - Click your file in the record
   - Copy the direct link: `https://zenodo.org/record/1234567/files/my-lucyd-model.pth?download=1`
   - This is your **`self.zenodo_url`**

#### Step 4: Update DIPLO

1. Edit `diplo_lib/core/custom_nodes.py` (line ~1240):
   ```python
   class DeconvolutionNode(Node):
       def __init__(self, graph: Graph):
           # ... existing code ...
           self.zenodo_url = "https://zenodo.org/record/1234567/files/my-lucyd-model.pth?download=1"  # Update this!
   ```

2. **Test it works**:
   ```bash
   python app.py
   # Run deconvolution on an image
   # Should download from Zenodo automatically
   ```

3. **Share with others**:
   - Share Zenodo URL: `https://zenodo.org/record/1234567`
   - They'll get automatic downloads when they use DeconvolutionNode
   - Zenodo provides a **DOI** for citations: `10.5281/zenodo.1234567`

#### Step 5: Get Your DOI and Cite It

1. On your Zenodo record, you'll see a DOI badge (e.g., "DOI: 10.5281/zenodo.1234567")
2. Use this in your publications:

```bibtex
@software{your_name_2024_deconv,
  author = {Your Name},
  title = {DIPLO LUCYD Deconvolution Model},
  year = {2024},
  doi = {10.5281/zenodo.1234567},
  url = {https://zenodo.org/record/1234567}
}
```

---

## Complete Example: From Training to Sharing

Here's a real-world example of integrating a fine-tuned model:

### Scenario: You trained a ViT for diatom classification

```python
# YOUR_PROJECT/train_diatom_model.py
from transformers import ViTForImageClassification
import torch

# Fine-tune ViT on diatom images
model = ViTForImageClassification.from_pretrained(
    "google/vit-base-patch16-224",
    num_labels=15  # 15 diatom species
)

# ... your training code ...

# Save your model
model.save_pretrained("./diatom-vit-model")
```

### Upload to Hugging Face

```bash
# Install and login
pip install huggingface-hub
huggingface-cli login

# Upload (replace YOUR-USERNAME with your HF username)
huggingface-cli upload YOUR-USERNAME/diplo-diatom-vit ./diatom-vit-model --repo-type model
```

### Update DIPLO

```python
# diplo_lib/core/custom_nodes.py, line ~688
class ClassificationNode(Node):
    def __init__(self, graph: Graph):
        # ...
        self.hf_model_id = "YOUR-USERNAME/diplo-diatom-vit"  # ← CHANGE THIS
        self.num_classes = 15  # Your model's number of classes
```

### Share with Collaborators

- Send them: `https://github.com/vdausmann/DIPLO`
- Tell them: Update line 688 of `diplo_lib/core/custom_nodes.py` with `self.hf_model_id = "YOUR-USERNAME/diplo-diatom-vit"`
- They run: `python app.py`
- Model auto-downloads, no manual steps needed ✓

---

## Troubleshooting

### "Model not found on Hugging Face Hub"

**Problem**: Error when running ClassificationNode

**Solution**:
1. Verify model exists: `https://huggingface.co/YOUR-USERNAME/MODEL-NAME`
2. Check spelling in `custom_nodes.py`
3. Ensure model is public (not private)
4. Try uploading again: `huggingface-cli upload YOUR-USERNAME/MODEL-NAME ...`

### "Failed to download from Zenodo"

**Problem**: DeconvolutionNode can't download model

**Solution**:
1. Check Zenodo URL is correct (should end with `?download=1`)
2. Verify file exists on Zenodo record page
3. Try downloading manually in browser to confirm link works
4. Check internet connection

### "CUDA out of memory" or "Memory error"

**Problem**: Model is too large for your GPU

**Solution**:
1. Reduce image size (resize input images)
2. Use CPU mode (remove GPU, processing will be slower)
3. Consider quantizing your model (making it smaller)

### Model seems to load but produces wrong output

**Problem**: Results don't look like expected

**Solution**:
1. Verify input format (image size, number of channels, normalization)
2. Check that weights actually loaded: `print(next(model.parameters()).device)`
3. Compare output on a test image you used during training
4. Ensure preprocessing matches training pipeline

---

## Best Practices

1. **Document your model thoroughly** – include dataset details, training procedure, performance metrics
2. **Use descriptive names** – `diplo-custom-vit` not `model_v3_testing`
3. **Pin dependencies** – if your model requires specific PyTorch version, document it
4. **Use Zenodo for permanent archival** – don't rely on temporary hosting
5. **Get a DOI** – makes your model citable in publications
6. **Test before sharing** – verify model works in DIPLO workflow before distributing
7. **Include usage examples** – show how to use your model in DIPLO

---

## Next Steps

1. ✅ Test your model locally with DIPLO
2. ✅ Upload to Hugging Face Hub (or Zenodo)
3. ✅ Update `custom_nodes.py` with your model path
4. ✅ Test that others can download and use it
5. ✅ Document your model on HF/Zenodo
6. ✅ Share with research collaborators!

---

## Further Reading

- [Hugging Face Model Hub Documentation](https://huggingface.co/docs/hub)
- [Zenodo Documentation](https://guides.zenodo.org/)
- [DOI Citation Guide](https://www.doi.org/)
- [DIPLO ReadTheDocs](https://diplo.readthedocs.io/)
