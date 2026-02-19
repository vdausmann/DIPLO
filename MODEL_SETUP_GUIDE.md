# Using Models in DIPLO

This guide explains the two pre-trained models that DIPLO uses and how to cite them in your research.

## Overview

DIPLO includes two deep learning models that are automatically downloaded on first use:

| Model                              | Purpose                                           | Size    | Source                                                          |
| ---------------------------------- | ------------------------------------------------- | ------- | --------------------------------------------------------------- |
| **LUCYD Deconvolution**      | Enhances raw fluorescence microscopy images       | ~1 MB   | [Zenodo](https://doi.org/10.5281/zenodo.18699076)                  |
| **Vision Transformer (ViT)** | Classifies plankton species from segmented images | ~350 MB | [Hugging Face Hub](https://huggingface.co/Veit/diplo-vit-plankton) |

You do **not** need to manually download these models. DIPLO handles it automatically on first run.

---

## Automatic Model Download & Caching

### First Run (2-3 minutes)

When you first use a model in DIPLO:

1. **DIPLO detects** you need the model
2. **Downloads automatically** from Hugging Face Hub (ViT) or Zenodo (LUCYD)
3. **Caches locally** to `~/.cache/diplo/models/` and `~/.cache/huggingface/`
4. **Subsequent runs use cache** – no download needed, works offline

### Cache Locations

The models are stored in:

- **ViT (Classification)**: `~/.cache/huggingface/hub/google--vit-base-patch16-224-*`
- **LUCYD (Deconvolution)**: `~/.cache/diplo/models/lucyd-edof-plankton_231204.pth`

You can safely delete these folders to free space – they'll re-download on next use.

### Offline Mode

After your first download, DIPLO works completely offline:

1. Close your internet connection
2. Run DIPLO and load a workflow
3. Everything works normally using cached models

---

## LUCYD Deconvolution Model

### What It Does

LUCYD applies **deconvolution** to raw fluorescence microscopy images to:

- Remove blur and out-of-focus light
- Improve contrast and signal-to-noise ratio
- Enhance feature visibility for downstream analysis

### When to Use It

Use DeconvolutionNode when you have:

- ✅ Raw fluorescence microscopy images
- ✅ Images with blur or out-of-focus light
- ✅ Need to improve image quality before segmentation

Don't use it for:

- ❌ Already-processed/enhanced images
- ❌ Brightfield microscopy (not fluorescence)
- ❌ Very high-resolution images (processing will be slow)

### How to Use in DIPLO

1. In Workflow tab, add **DeconvolutionNode**
2. Connect it after SourceNode
3. Run the workflow
4. Result is deconvolved image shown in "Inspect Results"

### Citation

If you use LUCYD deconvolution in your research, cite:

```bibtex
@InProceedings{10.1007/978-3-031-43993-3_63,
    author="Chobola, Tom{\'{a}}s and M{\"{u}}ller, Gesine and Dausmann, Veit and Theileis, Anton and Taucher, Jan and Huisken, Jan and Peng, Tingying",
    title="LUCYD: A Feature-Driven Richardson-Lucy Deconvolution Network",
    booktitle="Medical Image Computing and Computer Assisted Intervention -- MICCAI 2023",
    year="2023",
    doi="10.1007/978-3-031-43993-3_63"
}
```

**Full Citation**: Chobola et al., "LUCYD: A Feature-Driven Richardson-Lucy Deconvolution Network," in Medical Image Computing and Computer Assisted Intervention – MICCAI 2023, Springer Nature Switzerland, 2023, pp. 656–665. https://doi.org/10.1007/978-3-031-43993-3_63

**Model on Zenodo**: https://doi.org/10.5281/zenodo.18699076

**Source Code**: https://github.com/ctom2/lucyd-deconvolution

---

## Vision Transformer (ViT) Classification Model

### What It Does

The Vision Transformer is a deep learning model that:

- Analyzes segmented microscopy images (individual cells/organisms)
- Predicts the class/species of each object
- Produces confidence scores for each prediction

### Model Details

- **Base Model**: [google/vit-base-patch16-224](https://huggingface.co/google/vit-base-patch16-224)
- **Fine-tuned on**: Plankton species classification
- **Classes**: 25 plankton species/groups
- **Input Size**: 224×224 pixel images
- **Output**: Class predictions with confidence scores

### When to Use It

Use ClassificationNode when you have:

- ✅ Segmented images (individual cells/organisms)
- ✅ Need to classify what each object is
- ✅ Want automated species/type identification

Don't use it for:

- ❌ Raw, unsegmented images (use FindContoursNode first)
- ❌ Objects outside the trained species
- ❌ Very small objects (<50×50 pixels)

### How to Use in DIPLO

1. First, segment images with **FindContoursNode** and **SaveContourCropsNode**
2. Then add **ClassificationNode** to classify each segmented object
3. Use **PlotClassificationHistogramNode** to visualize results

Example workflow:

```
SourceNode → DeconvolutionNode → FindContoursNode → 
SaveContourCropsNode → ClassificationNode → PlotClassificationHistogramNode
```

### Citation

If you use the ViT classification model, cite the base ViT model:

```bibtex
@article{dosovitskiy2020image,
  title="An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale",
  author="Dosovitskiy, A. and Beyer, L. and Kolesnikov, A. and Weiss, D. and Zareian, F. and Unterthiner, T.",
  journal="arXiv preprint arXiv:2010.11929",
  year="2020"
}
```

**Model on Hugging Face Hub**: https://huggingface.co/Veit/diplo-vit-plankton

**Base Model**: https://huggingface.co/google/vit-base-patch16-224

---

## Installation & Troubleshooting

### Models Won't Download?

**Symptom**: "Failed to load model from Hugging Face Hub"

**Solutions**:

1. **Check internet**: Models need download on first run

   ```bash
   ping google.com  # Verify connectivity
   ```
2. **Free disk space**: Need ~2GB free

   ```bash
   df -h  # Check available space
   ```
3. **Clear cache** (if corrupted):

   ```bash
   rm -rf ~/.cache/diplo/models/
   rm -rf ~/.cache/huggingface/
   # Restart DIPLO to re-download
   ```
4. **Firewall/Proxy**: Some networks block external downloads

   - Try running on a different network
   - Check with your IT department if on institutional network

### Models Download But Processing is Slow?

**Possible causes**:

1. **CPU-only mode**: Install GPU support (see README.md)
2. **Large images**: Deconvolution on 4K images is slow
   - Solution: Resize images to 1024×1024 or smaller
3. **Many nodes**: Complex workflows are slower
   - Solution: Remove unnecessary processing nodes

### Wrong Classification Results?

**Possible causes**:

1. **Object too small**: ViT expects 224×224 images

   - Solution: Use SaveContourCropsNode with adequate padding
2. **Object outside trained species**: ViT trained on 25 plankton species

   - Solution: Check if your organisms are in the training set
3. **Background noise**: Segmentation included non-biological material

   - Solution: Improve FindContoursNode parameters (threshold, min_area)

---

## Using Custom Models

Want to use your own fine-tuned models instead of the defaults?

See **[DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md)** for:

- ✅ How to fine-tune ViT on your plankton species
- ✅ How to train a custom deconvolution model
- ✅ How to integrate your models into DIPLO
- ✅ How to share your models with other researchers

---

## References

**LUCYD Deconvolution**:

- Paper: https://doi.org/10.1007/978-3-031-43993-3_63
- Code: https://github.com/ctom2/lucyd-deconvolution
- Model: https://doi.org/10.5281/zenodo.18699076

**Vision Transformer**:

- Paper: https://arxiv.org/abs/2010.11929
- Base Model: https://huggingface.co/google/vit-base-patch16-224
- DIPLO Instance: https://huggingface.co/Veit/diplo-vit-plankton

**DIPLO**:

- GitHub: https://github.com/vdausmann/DIPLO
- Documentation: https://diplo.readthedocs.io/
