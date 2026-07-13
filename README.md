# DIPLO – Digital Plankton Observer

A visual node-based workflow system for automated microscopy image analysis, segmentation, and plankton classification using computer vision and deep learning. No coding required.

Documentation: https://diplo.readthedocs.io/en/latest/index.html

## Key Features

- **Visual Workflow Editor**: Intuitive drag-and-drop interface to build image analysis pipelines from pre-built processing nodes
- **Deep Learning Models**: Pre-trained models for:
  - **Deconvolution**: [LUCYD](https://doi.org/10.5281/zenodo.18699076) – microscopy image enhancement
  - **Classification**: [ViT (Vision Transformer)](https://huggingface.co/Veit/diplo-vit-plankton) – Plankton species classification
- **Image Processing Toolkit**: 20+ nodes for segmentation, morphological operations, filtering, and analysis
- **Real-time Visualization**: Live preview of processing results at each step
- **Workflow Management**: Save, load, and compare different analysis pipelines
- **Batch Processing**: Process entire image directories with a single workflow
- **Export Results**: Automatic export of segmentation masks, classifications, and analysis metrics

## Project Structure

After installation, you'll see these directories:

```
DIPLO/
├── app.py                 # Main application launcher
├── diplo_lib/             # DIPLO library (do not modify)
├── Workflows/             # Your saved workflows (JSON files)
├── Results/               # Automatically generated results
├── model/                 # Machine learning models (auto-downloaded)
└── README.md              # This file
```

**You'll mostly work with:**

- **Workflows/** – Save and load your analysis pipelines here
- **Results/** – Check here for output files after running workflows

## Installation & Setup

### Prerequisites

- **Python 3.10 or newer** (tested on Python 3.12.12)
- **~2GB disk space** for dependencies and cached models
- **Optional**: NVIDIA GPU (CUDA 11.8+) or Apple Silicon for faster processing

### Step 1: Clone the Repository

```bash
git clone https://github.com/vdausmann/DIPLO.git
cd DIPLO
```

### Step 2: Create a Python Environment

Choose one method below:

#### Option A: Using Conda (recommended for most users)

```bash
# Create environment from file
conda env create -f environment.yaml
conda activate diplo
```

#### Option B: Using pip

```bash
# Create a virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Option C: Using Nix (for reproducible environments)

```bash
nix develop ./dependencies/
```

### Step 3: Run DIPLO

```bash
python app.py
```

The application will launch with a visual editor. On first run, required machine learning models will be automatically downloaded and cached.

### Model Downloads

DIPLO uses two pre-trained deep learning models that are automatically downloaded on first use:

| Model                         | Size    | Source                                                      | Purpose                        |
| ----------------------------- | ------- | ----------------------------------------------------------- | ------------------------------ |
| **LUCYD Deconvolution** | ~1 MB   | [Zenodo](https://doi.org/10.5281/zenodo.18699076)              | Enhances raw microscopy images |
| **ViT Classification**  | ~350 MB | [Hugging Face](https://huggingface.co/Veit/diplo-vit-plankton) | Classifies plankton species    |

**No manual download needed** – models are fetched automatically and cached locally for offline use.

### GPU Acceleration (Optional)

DIPLO will automatically use GPU acceleration if available:

- **NVIDIA GPU**: Ensure [CUDA 11.8+](https://developer.nvidia.com/cuda-toolkit) and [cuDNN](https://developer.nvidia.com/cudnn) are installed
- **Apple Silicon (M1/M2/M3)**: Metal Performance Shaders (MPS) are used automatically
- **CPU**: Falls back to CPU computation (slower, but fully functional)

To enable GPU support, install PyTorch with CUDA:

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Tested Configuration

| Component              | Version |
| ---------------------- | ------- |
| **Python**       | 3.12.12 |
| **PySide6**      | 6.10.0  |
| **PyTorch**      | 2.9.1   |
| **OpenCV**       | 4.12.0  |
| **Transformers** | 4.57.1  |
| **scikit-image** | 0.26.0  |

Tested on **macOS 14+** and **Ubuntu 24.04 LTS**.

## Getting Started

More detailed documentation: https://diplo.readthedocs.io/en/latest/index.html

### First Use: Load an Image

1. **Switch to "Source" tab** (top of window)
2. **Click "Browse"** and select a folder containing microscopy images
3. **Adjust playback settings** if needed (offset, stride)
4. Your first image will appear in the viewer

### Build Your First Workflow

1. **Switch to "Workflow" tab**
2. **Add a Source node**: Click "+" → select "SourceNode" from the menu
3. **Add processing nodes**:
   - For deconvolution: Add "DeconvolutionNode"
   - For segmentation: Add "FindContoursNode"
   - For classification: Add "ClassificationNode"
4. **Connect nodes**: Click output (right side) of one node → click input (left side) of another
5. **View results**: Right-click any node → "Inspect results"
6. **Save your workflow**: Press Ctrl+S (or Cmd+S)

### Node Categories

DIPLO includes **20 processing nodes** organized by task:

#### Image Enhancement

- **DeconvolutionNode**: Enhances microscopy image quality using LUCYD
- **ThresholdNode**: Converts images to binary based on intensity threshold
- **InvertNode**: Inverts image colors
- **Morphological operations**: Dilate, Erode, etc.

#### Detection & Classification

- **FindContoursNode**: Detects object boundaries in images
- **SaveContourCropsNode**: Extracts individual objects from images
- **ClassificationNode**: Classifies detected objects (e.g., species identification)
- **CalculateRegionPropsNode**: Measures object properties (area, perimeter, etc.)

#### Visualization & Export

- **PlotContourAreaHistogramNode**: Visualizes object size distribution
- **PlotClassificationHistogramNode**: Shows classification results
- **ROINode**: Extracts regions of interest

And more! See the **"Node Reference"** section in this guide for details on all 20 nodes.

### Save & Share Your Workflow

Workflows are saved as JSON files in the `Workflows/` directory. You can:

- **Share workflows** with collaborators
- **Version control** workflows in Git
- **Batch process** hundreds of images with one workflow

### Example Workflow

A typical plankton analysis workflow looks like:

```
SourceNode → DeconvolutionNode → FindContoursNode →
SaveContourCropsNode → ClassificationNode → PlotClassificationHistogramNode
```

This pipeline:

1. Loads raw images
2. Enhances image quality
3. Detects plankton organisms
4. Extracts individual cells/organisms
5. Classifies species
6. Visualizes classification results

## Frequently Asked Questions

### Do I need internet to use DIPLO?

**First run:** Yes, to download the ML models automatically (2-3 minutes). After that, models are cached locally.

**Subsequent runs:** No, DIPLO works fully offline using cached models.

### Can I use my own trained models?

Yes! See the [Contributing](#contributing) section below.

### Which microscopy formats are supported?

DIPLO supports any format readable by OpenCV (PNG, JPEG, TIFF, etc.). 16-bit and 32-bit images are supported.

### How long does processing take?

Processing speed depends on:

- **Image size**: Larger images take longer
- **Hardware**: GPU acceleration (NVIDIA/Apple Silicon) is ~10x faster than CPU
- **Model complexity**: Classification is faster than deconvolution
- **Workflow complexity**: More nodes = longer processing

Typical processing: 1-10 seconds per image on CPU, <1 second with GPU.

### Where can I find detailed documentation?

Check the [Documentation](https://diplo.readthedocs.io/) for:

- Complete Node Reference (all 20 nodes explained)
- Detailed usage guides
- Advanced workflows
- API documentation

## Models Used

### LUCYD Deconvolution Model

**Purpose**: Enhances fluorescence microscopy images by removing blur and improving contrast.

**Citation**:

```bibtex
@InProceedings{10.1007/978-3-031-43993-3_63,
    author="Chobola, Tom{\'a}{\v{s}} and M{\"u}ller, Gesine and Dausmann, Veit and Theileis, Anton and Taucher, Jan and Huisken, Jan and Peng, Tingying",
    title="LUCYD: A Feature-Driven Richardson-Lucy Deconvolution Network",
    booktitle="Medical Image Computing and Computer Assisted Intervention – MICCAI 2023",
    year="2023",
    publisher="Springer Nature Switzerland",
    pages="656–665",
}
```

**Model Location**: [Zenodo Record 18699076](https://doi.org/10.5281/zenodo.18699076)

### ViT Classification Model

**Purpose**: Classifies plankton species from segmented images using Vision Transformer.

**Base Model**: [google/vit-base-patch16-224](https://huggingface.co/google/vit-base-patch16-224)

**Fine-tuned Instance**: [Veit/diplo-vit-plankton](https://huggingface.co/Veit/diplo-vit-plankton) on Hugging Face Hub

## Troubleshooting

### Models won't download

**Problem**: "Failed to load model from Hugging Face Hub"

**Solution**:

1. Check internet connection
2. Verify you have ~2GB free disk space
3. Try again – downloads can be slow on weak connections
4. See [model troubleshooting](docs/models/README.md) for manual setup

### Application won't start

**Problem**: "ModuleNotFoundError" or similar

**Solution**:

1. Verify Python 3.10+ is installed: `python --version`
2. Verify environment is active: `conda activate diplo` (or your venv)
3. Reinstall dependencies: `pip install -r requirements.txt --force-reinstall`

### Processing is very slow

**Problem**: Nodes take >30 seconds to process

**Solution**:

1. Enable GPU acceleration (see [installation](#step-3-run-diplo))
2. Reduce image size (resize input images)
3. Simplify workflow (remove unnecessary nodes)

## Contributing

### For Researchers: Using Custom Models

If you've trained a custom classification or deconvolution model, you can integrate it with DIPLO. See [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) for detailed instructions on:

- Uploading your trained ViT model to Hugging Face Hub
- Publishing your deconvolution model to Zenodo with DOI
- Integrating your models into DIPLO

### For Developers: Code Contributions

1. **Fork** the repository on GitHub
2. **Create a feature branch**: `git checkout -b feature/your-feature`
3. **Make your changes** and test thoroughly
4. **Submit a pull request** with description of changes

## Citation

If you use DIPLO in your research, please cite:

**LUCYD Deconvolution**:

```bibtex
@InProceedings{10.1007/978-3-031-43993-3_63,
    author="Chobola, Tom{\'a}{\v{s}} and M{\"u}ller, Gesine and Dausmann, Veit and Theileis, Anton and Taucher, Jan and Huisken, Jan and Peng, Tingying",
    title="LUCYD: A Feature-Driven Richardson-Lucy Deconvolution Network",
    booktitle="Medical Image Computing and Computer Assisted Intervention – MICCAI 2023",
    year="2023",
    doi="10.1007/978-3-031-43993-3_63"
}
```

**ViT Classification Model**: [Veit/diplo-vit-plankton](https://huggingface.co/Veit/diplo-vit-plankton)

**DIPLO Software**: [https://github.com/vdausmann/DIPLO](https://github.com/vdausmann/DIPLO)

## License

DIPLO is released under the **MIT License** — free to use, modify, and distribute, including for commercial and research purposes, with attribution. See the [`LICENSE`](LICENSE) file for the full text.

## Support & Feedback

- **Issues**: [GitHub Issues](https://github.com/vdausmann/DIPLO/issues) for bug reports and feature requests
- **Documentation**: [ReadTheDocs](https://diplo.readthedocs.io/) for comprehensive guides
- **Discussions**: [GitHub Discussions](https://github.com/vdausmann/DIPLO/discussions) for questions and ideas

## Authors & Credits

- **DIPLO concept & optimization**: [Veit Dausmann](https://github.com/vdausmann)
- **Original workflow framework**: Tim3720
- **LUCYD deconvolution**: [Chobola et al., MICCAI 2023](https://github.com/ctom2/lucyd-deconvolution)
- **ViT classification**: Built on [google/vit-base-patch16-224](https://huggingface.co/google/vit-base-patch16-224)
