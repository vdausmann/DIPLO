# DIPLO - Digital Plankton Observer: Workflow Editor

A visual node-based workflow system for automated image analysis and plankton classification using computer vision and deep learning.

## Features

- **Visual Workflow Editor**: Drag-and-drop node-based interface for composing image analysis pipelines
- **Deep Learning Classification**: Automated plankton classification using LUCYD model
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

2. Set up your Python environment (conda/mamba recommended):
```bash
# Using conda
conda env create -f environment.yml
conda activate diplo

# or using pip
pip install -r requirements.txt
```

3. Run the application:
```bash
python app.py
```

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

See `dependencies/flake.nix` for Nix environment setup.

## License

[Add your license information here]

## Citation

If you use DIPLO in your research, please cite:
```
[Add citation information]
```

## Support

For issues, feature requests, or questions, please open an issue on GitHub.

## Authors

- Original CV_Image_Sequencer: Tim3720
- DIPLO fork and optimization: vdausmann
