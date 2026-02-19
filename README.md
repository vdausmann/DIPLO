# DIPLO - Digital Plankton Observer: Workflow Editor

A visual node-based workflow system for automated image analysis and plankton classification using computer vision and deep learning.

## Features

- **Visual Workflow Editor**: Drag-and-drop node-based interface for composing image analysis pipelines
- **Deep Learning Deconvolution and Classification**: Automated plankton image enhancement using the [LUCYD deconvolution model](https://github.com/ctom2/lucyd-deconvolution)
- **Image Processing**: Contour detection, morphological operations, and deconvolution
- **Real-time Visualization**: Live preview of processing results and node outputs
- **Workflow Persistence**: Save and load workflow definitions as JSON files
- **Side-by-Side Analysis**: Compare multiple workflows simultaneously

## Project Structure

```
DIPLO/
├── app.py                  # Main application entry point
├── diplo_lib/             # Core library (renamed from CV_Image_Sequencer_Lib)
│   ├── core/              # Node definitions and graph management
│   ├── ui/                # User interface components
│   ├── utils/             # Utility functions
│   └── assets/            # Styles and icons
├── model/                 # Pre-trained ML models
├── Workflows/             # Saved workflow definitions
├── Results/               # Workflow execution results
└── dependencies/          # Environment configuration (flake.nix)
```

## Installation

### Requirements

- Python 3.10+
- PySide6
- OpenCV (cv2)
- PyTorch
- Additional dependencies in `dependencies/flake.nix`

### Quick Start

1. Clone the repository:

```bash
git clone https://github.com/yourusername/DIPLO.git
cd DIPLO
```

2. Set up your Python environment (Nix, conda, or pip):

```bash
# Using Nix
nix develop ./dependencies

# Using conda
conda env create -f environment.yaml
conda activate diplo

# Or using pip
pip install -r requirements.txt
```

3. Run the application:

```bash
python app.py
```

### GPU acceleration (optional)

The code uses PyTorch and will run on CPU by default. If a CUDA-capable GPU is
available, PyTorch will use it; on Apple Silicon it will use MPS when available.
To enable GPU acceleration, install a GPU-enabled PyTorch build (and the matching
CUDA toolkit/cuDNN for NVIDIA). The selection happens via `torch.cuda.is_available()`
and `torch.backends.mps.is_available()` in the deconvolution node.

### Tested on macOS & Ubuntu 24.04 with:

- Python 3.12.12
- PySide6 6.10.0
- NumPy 2.2.6
- OpenCV (opencv-python) 4.12.0.88
- Matplotlib 3.10.7
- Pandas 2.3.3
- Pillow 12.0.0
- scikit-image 0.26.0
- scikit-learn 1.7.2
- Pydantic 2.12.4
- Markdown 3.10
- Streamlit 1.51.0
- [torch 2.9.1](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html)
- Torchvision 0.24.1
- Transformers 4.57.1

## Usage

### Creating a Workflow

1. **Add Nodes**: Click "+" button or right-click in the workflow canvas to add nodes
2. **Configure Nodes**: Double-click nodes to view and set parameters
3. **Connect Nodes**: Click output sockets and connect to input sockets of other nodes
4. **Load Images**: Use the Source tab to select input images
5. **Execute**: Workflows execute automatically when connections change
6. **Save Results**: Results are automatically saved to the Results directory

### Workflow Nodes

- **SourceNode**: Load images from a directory
- **FindContoursNode**: Detect object contours in images
- **ClassificationNode**: Classify detected objects using the LUCYD model
- **DeconvolutionNode**: Apply deconvolution to raw microscopy images
- **HistogramNode**: Generate histograms from image data
- **And many more...** See the ADD Node menu for full list

### Loading and Saving Workflows

- **Save**: Click "Save workflow" in the workflow tab
- **Load**: Click "Load workflow" to open saved workflows
- Workflows are stored as JSON files in the `Workflows/` directory

## Key Changes from CV_Image_Sequencer

- Package renamed from `CV_Image_Sequencer_Lib` to `diplo_lib`
- Optimized startup execution - nodes now execute once in dependency order instead of multiple times
- Cleaned project structure removing test and temporary files
- Updated window title and branding to "DIPLO"

## Performance Optimizations

The startup flow has been optimized to:

1. Load all nodes without computing
2. Restore all connections without computing
3. Execute the entire workflow once in topological order

This eliminates redundant node executions and significantly reduces startup time.

## Development

### Directory Structure for Development

```
diplo_lib/
├── core/              # Core computation engine
│   ├── nodes.py       # Node base classes and Graph
│   ├── custom_nodes.py # Specific node implementations
│   └── types.py       # Type system
├── ui/               # User interface
│   ├── main_window.py
│   ├── tab_widget.py
│   ├── workflow_tab/  # Workflow visualization and interaction
│   ├── source_tab/    # Image source management
│   └── comparison_tab/# Workflow comparison
└── utils/            # Utility modules
    └── source_manager.py
```

### Contributing

1. Create a feature branch
2. Implement your changes
3. Test thoroughly
4. Submit a pull request

## Dependencies

Key dependencies:

- **PySide6**: Qt for Python UI framework
- **OpenCV**: Image processing
- **PyTorch**: Deep learning inference
- **Numpy/Scipy**: Scientific computing

See `dependencies/flake.nix` for the canonical Nix environment setup. Conda and pip
env files are provided for convenience.

## License

[Add your license information here]

## Citation

If you use DIPLO or the LUCYD deconvolution model in your research, please cite:

- LUCYD code: https://github.com/ctom2/lucyd-deconvolution
- LUCYD paper: https://link.springer.com/chapter/10.1007/978-3-031-43993-3_63

```
@InProceedings{10.1007/978-3-031-43993-3_63,
    author="Chobola, Tom{\'a}{\v{s}}
    and M{\"u}ller, Gesine
    and Dausmann, Veit
    and Theileis, Anton
    and Taucher, Jan
    and Huisken, Jan
    and Peng, Tingying",
    title="LUCYD: A Feature-Driven Richardson-Lucy Deconvolution Network",
    booktitle="Medical Image Computing and Computer Assisted Intervention -- MICCAI 2023",
    year="2023",
    publisher="Springer Nature Switzerland",
    pages="656--665",
    isbn="978-3-031-43993-3"
}
```

## Support

For issues, feature requests, or questions, please open an issue on GitHub.

## Authors

- First idea and concept: Tim3720
- DIPLO optimization: vdausmann
