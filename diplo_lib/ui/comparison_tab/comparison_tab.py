from typing import Optional
from pathlib import Path
import json
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QFileDialog,
    QScrollArea, QLabel, QComboBox, QSplitter, QTabWidget, QTableWidget,
    QTableWidgetItem, QScrollBar
)
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt, QThread, Signal, QSize
import cv2 as cv
import pandas as pd
import numpy as np
import os

from ...utils.source_manager import SourceManager, convert_cv_to_qt
from ...core.nodes import Node, Graph
from ...core.types import Serializable, ColorImage, GrayScaleImage
from ..workflow_tab.graph_vis import GraphVis


class WorkflowExecutor(QThread):
    """Execute a workflow in a separate thread"""
    progress = Signal(str)
    completed = Signal(dict)
    error = Signal(str)

    def __init__(self, workflow_path: str, source_manager: SourceManager, workflow_name: str):
        super().__init__()
        self.workflow_path = workflow_path
        self.source_manager = source_manager
        self.workflow_name = workflow_name
        self.outputs = {}
        self.work_dir = None

    def run(self):
        # Save original directory
        original_dir = os.getcwd()
        
        try:
            # Create permanent results directory for this workflow
            # Results/Workflow_1/, Results/Workflow_2/, etc.
            project_root = Path(__file__).parent.parent.parent.parent
            results_dir = project_root / "Results" / self.workflow_name.replace(" ", "_")
            results_dir.mkdir(parents=True, exist_ok=True)
            
            self.work_dir = results_dir
            
            # Set environment variable so nodes can find project root
            os.environ["PROJECT_ROOT"] = str(project_root)
            
            # Change to the workflow's working directory
            os.chdir(str(self.work_dir))
            
            self.progress.emit(f"Working directory: {self.work_dir}")
            self.progress.emit(f"Loading workflow: {Path(self.workflow_path).name}")
            
            # Load workflow JSON
            with open(self.workflow_path, 'r') as f:
                workflow_state = json.load(f)
            
            # Create a graph and reconstruct workflow
            graph = Graph()
            nodes_dict = {}
            
            # First pass: create all nodes
            for uuid, node_info in workflow_state.get("nodes", {}).items():
                node_data = node_info["node"]
                node_type_name = node_data["node_type"]
                
                # Get node class from registry
                if node_type_name not in Serializable._registry:
                    self.progress.emit(f"⚠️ Unknown node type: {node_type_name}")
                    continue
                
                node_class = Serializable._registry[node_type_name]
                if not issubclass(node_class, Node):
                    continue
                
                # Create node instance
                kwargs = node_data.get("params", {})
                if node_type_name == "SourceNode":
                    node = node_class(graph, self.source_manager, **kwargs)
                else:
                    node = node_class(graph, **kwargs)
                
                # Set external inputs
                for i, ext_input in enumerate(node_data.get("external_inputs", [])):
                    if i < len(node.parameter_template) and ext_input is not None:
                        dtype = node.parameter_template[i][1]
                        node.external_inputs[i] = dtype(ext_input)
                
                graph.add_node(node)
                nodes_dict[uuid] = node
                self.progress.emit(f"Created node: {node.__class__.__name__}")
            
            # Second pass: create connections
            for param_uuid, connections in workflow_state.get("connections", {}).items():
                if param_uuid not in nodes_dict:
                    continue
                
                for param_idx, result_uuid, result_idx in connections:
                    if result_uuid in nodes_dict:
                        graph.connect_nodes(
                            nodes_dict[param_uuid], param_idx,
                            nodes_dict[result_uuid], result_idx
                        )
            
            # Execute all nodes and collect outputs
            self.progress.emit("Executing workflow...")
            for node in graph.nodes:
                node.compute()
                self.progress.emit(f"Computed: {node.__class__.__name__}")
                
                # Store results
                node_name = f"{node.__class__.__name__}_{id(node)}"
                self.outputs[node_name] = {
                    "node": node,
                    "results": node.get_results(),
                    "type": node.__class__.__name__
                }
            
            self.progress.emit(f"✅ Workflow execution completed! Results in {self.work_dir}")
            self.completed.emit(self.outputs)
            
        except Exception as e:
            import traceback
            self.error.emit(f"Error executing workflow: {str(e)}\n{traceback.format_exc()}")
        finally:
            # Always return to original directory
            os.chdir(original_dir)


class ImageComparisonWidget(QWidget):
    """Widget to display and compare images side-by-side"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.images_data = {}  # {workflow_name: [images]}
        self.current_index = 0
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Navigation
        nav_layout = QHBoxLayout()
        nav_layout.addWidget(QLabel("Image Index:"))
        self.index_combo = QComboBox()
        self.index_combo.currentIndexChanged.connect(self.on_index_changed)
        nav_layout.addWidget(self.index_combo)
        nav_layout.addStretch()
        layout.addLayout(nav_layout)
        
        # Image display area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        
        self.images_container = QWidget()
        self.images_layout = QHBoxLayout(self.images_container)
        self.image_labels = []
        
        self.scroll_area.setWidget(self.images_container)
        layout.addWidget(self.scroll_area)
    
    def add_workflow_images(self, workflow_name: str, images: list):
        """Add images from a workflow"""
        if not images:
            print(f"Warning: No images provided for {workflow_name}")
            return
            
        self.images_data[workflow_name] = images
        print(f"Added {len(images)} images for {workflow_name}")
        
        # Update index combo
        if self.images_data:
            max_idx = max(len(imgs) for imgs in self.images_data.values())
            self.index_combo.blockSignals(True)
            self.index_combo.clear()
            self.index_combo.addItems([str(i) for i in range(max_idx)])
            self.index_combo.blockSignals(False)
            print(f"Updated combo box with {max_idx} indices")
            self.on_index_changed(0)
    
    def on_index_changed(self, idx):
        """Update displayed images"""
        # Clear existing labels
        while self.images_layout.count():
            widget = self.images_layout.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        self.image_labels = []
        
        # Add images for each workflow
        for workflow_name, images in self.images_data.items():
            if idx < len(images) and images[idx] is not None:
                label = QLabel()
                pixmap = images[idx]
                scaled = pixmap.scaledToHeight(400, Qt.TransformationMode.SmoothTransformation)
                label.setPixmap(scaled)
                label.setText(workflow_name)
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                
                self.images_layout.addWidget(label)
                self.image_labels.append(label)
        
        self.images_layout.addStretch()


class TableComparisonWidget(QWidget):
    """Widget to display and compare CSV tables side-by-side"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.tables_data = {}  # {workflow_name: pd.DataFrame}
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
    
    def add_workflow_table(self, workflow_name: str, data: dict):
        """Add CSV/table data from a workflow"""
        if isinstance(data, pd.DataFrame):
            df = data
        elif isinstance(data, dict):
            df = pd.DataFrame(data)
        else:
            return
        
        self.tables_data[workflow_name] = df
        self.update_display()
    
    def update_display(self):
        """Update table display"""
        self.tabs.clear()
        
        for workflow_name, df in self.tables_data.items():
            table = QTableWidget()
            table.setRowCount(len(df))
            table.setColumnCount(len(df.columns))
            table.setHorizontalHeaderLabels(df.columns)
            
            for i, row in enumerate(df.itertuples(index=False)):
                for j, value in enumerate(row):
                    item = QTableWidgetItem(str(value))
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    table.setItem(i, j, item)
            
            table.resizeColumnsToContents()
            self.tabs.addTab(table, workflow_name)


class WorkflowComparisonTab(QWidget):
    """Tab for comparing multiple workflows"""
    
    def __init__(self, source_manager: SourceManager, parent=None):
        super().__init__(parent)
        self.source_manager = source_manager
        self.workflows = {}  # {workflow_path: workflow_data}
        self.threads = {}  # {workflow_path: WorkflowExecutor}
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Control panel
        control_layout = QHBoxLayout()
        
        load_btn = QPushButton("Load Workflow 1")
        load_btn.clicked.connect(lambda: self.load_workflow(1))
        control_layout.addWidget(load_btn)
        
        load_btn2 = QPushButton("Load Workflow 2")
        load_btn2.clicked.connect(lambda: self.load_workflow(2))
        control_layout.addWidget(load_btn2)
        
        load_btn3 = QPushButton("Load Workflow 3")
        load_btn3.clicked.connect(lambda: self.load_workflow(3))
        control_layout.addWidget(load_btn3)
        
        control_layout.addStretch()
        exec_btn = QPushButton("Execute All Workflows")
        exec_btn.clicked.connect(self.execute_all)
        control_layout.addWidget(exec_btn)
        
        layout.addLayout(control_layout)
        
        # Status bar
        self.status_label = QLabel("Ready. Load and execute workflows to compare.")
        layout.addWidget(self.status_label)
        
        # Splitter for comparison views
        splitter = QSplitter(Qt.Orientation.Vertical)
        
        # Image comparison
        self.image_widget = ImageComparisonWidget()
        splitter.addWidget(self.image_widget)
        
        # Table comparison
        self.table_widget = TableComparisonWidget()
        splitter.addWidget(self.table_widget)
        
        splitter.setSizes([400, 300])
        layout.addWidget(splitter)
    
    def load_workflow(self, slot: int):
        """Load a workflow file"""
        # Use relative path to Workflows folder
        workflows_dir = Path(__file__).parent.parent.parent.parent / "Workflows"
        workflows_dir.mkdir(parents=True, exist_ok=True)
        
        file, _ = QFileDialog.getOpenFileName(
            self,
            f"Load Workflow {slot}",
            str(workflows_dir),
            "JSON files (*.json);;All files (*)"
        )
        
        if file:
            self.workflows[f"Workflow {slot}"] = file
            self.status_label.setText(f"Loaded: {Path(file).name}")
    
    def execute_all(self):
        """Execute all loaded workflows"""
        if not self.workflows:
            self.status_label.setText("❌ No workflows loaded!")
            return
        
        self.status_label.setText("Executing workflows...")
        
        for name, workflow_path in self.workflows.items():
            executor = WorkflowExecutor(workflow_path, self.source_manager, name)  # Pass name
            executor.progress.connect(self.on_progress)
            executor.completed.connect(lambda outputs, n=name: self.on_workflow_complete(n, outputs))
            executor.error.connect(self.on_error)
            
            self.threads[name] = executor
            executor.start()
    
    def on_progress(self, message: str):
        """Handle progress updates"""
        self.status_label.setText(message)
    
    def on_workflow_complete(self, workflow_name: str, outputs: dict):
        """Handle completed workflow execution"""
        images_list = []
        table_data = {}
        
        # Extract images and tables from outputs
        for node_name, node_data in outputs.items():
            results = node_data["results"]
            node_type = node_data["type"]
            
            print(f"[{workflow_name}] Processing node: {node_type} - {node_name}")
            print(f"  Results type: {type(results)}, length: {len(results) if isinstance(results, list) else 'N/A'}")
            
            # Extract images
            if isinstance(results, list):
                for i, result in enumerate(results):
                    print(f"  Result {i}: {type(result).__name__}")
                    if isinstance(result, (ColorImage, GrayScaleImage)):
                        if result.value is not None:
                            try:
                                qimg = convert_cv_to_qt(result.value)
                                pixmap = QPixmap.fromImage(qimg)
                                images_list.append(pixmap)
                                print(f"    ✅ Added image to list (size: {pixmap.width()}x{pixmap.height()})")
                            except Exception as e:
                                print(f"    ❌ Error converting image: {e}")
                        else:
                            print(f"    ⚠️ Image value is None")
            
            # Extract numerical data (if node produces CSV-like data)
            if node_type in ["HistogramNode", "StatsNode", "ClassificationNode"]:
                table_data[node_name] = {"data": str(results)}
        
        print(f"Total images collected: {len(images_list)}")
        
        # Add to comparison widgets
        if images_list:
            self.image_widget.add_workflow_images(workflow_name, images_list)
        else:
            print(f"⚠️ No images found for {workflow_name}")
        
        if table_data:
            self.table_widget.add_workflow_table(workflow_name, table_data)
        
        self.status_label.setText(f"✅ {workflow_name} completed! ({len(images_list)} images)")

    def on_error(self, error_message: str):
        """Handle workflow execution errors"""
        self.status_label.setText(f"❌ Error: {error_message}")