from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QSplitter, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel
from PySide6.QtCore import Qt
from importlib import reload
import sys
from pathlib import Path
import json

from .tab_widget import TabWidget
from .workflow_tab.workflow_tab import WorkflowTabWidget

from ..utils.source_manager import SourceManager

class CVImageSequencerWidget(QWidget):

    def __init__(self, app: QApplication):
        super().__init__()

        self.source_manager = SourceManager()
        self.second_tab_widget = None
        self.is_split = False

        app.aboutToQuit.connect(self.on_quit)

        self.init_ui()
        
        # Don't hardcode source directory - let state restore it
        # If no state exists, load() will handle the default

    def init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        # Add toolbar with split controls
        toolbar = QWidget()
        toolbar_layout = QHBoxLayout(toolbar)
        toolbar_layout.setContentsMargins(5, 5, 5, 5)
        
        self.split_button = QPushButton("Split View")
        self.split_button.clicked.connect(self.toggle_split_view)
        toolbar_layout.addWidget(self.split_button)
        
        toolbar_layout.addStretch()
        
        self.main_layout.addWidget(toolbar)

        # Create a horizontal splitter for side-by-side tab viewing
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Create the main tab widget
        self.tab_widget = TabWidget(self.source_manager, allow_drag_out=True)
        self.tab_widget.tab_dragged_out.connect(self.on_tab_dragged_out)
        self.splitter.addWidget(self.tab_widget)

        self.main_layout.addWidget(self.splitter)

        state = self._read_state()

        self.tab_widget.load()

        split_state = state.get("SplitView", {})
        if split_state.get("enabled"):
            self.create_split_view()
            if self.second_tab_widget:
                self.second_tab_widget.load()
                sizes = split_state.get("sizes")
                if isinstance(sizes, list) and len(sizes) == 2:
                    self.splitter.setSizes(sizes)

    def toggle_split_view(self):
        """Toggle split view on/off"""
        if self.is_split:
            # Merge views
            self.merge_split_view()
        else:
            # Create split view
            self.create_split_view()

    def create_split_view(self):
        """Create a second tab widget for split view"""
        if self.second_tab_widget is not None:
            return
        
        self.second_tab_widget = TabWidget(self.source_manager, allow_drag_out=True, is_secondary=True)
        self.second_tab_widget.tab_dragged_out.connect(self.on_tab_dragged_out_secondary)
        self.splitter.addWidget(self.second_tab_widget)
        
        # Set equal sizes
        total_width = self.splitter.width()
        self.splitter.setSizes([total_width // 2, total_width // 2])
        
        self.is_split = True
        self.split_button.setText("Merge View")

    def merge_split_view(self):
        """Merge the split view back into single view"""
        if self.second_tab_widget is None:
            return
        
        # Move all workflow tabs back to main widget
        for tab in list(self.second_tab_widget.workflow_tabs):
            tab_text = self.second_tab_widget.tabText(self.second_tab_widget.indexOf(tab))
            self.second_tab_widget.removeTab(self.second_tab_widget.indexOf(tab))
            
            # Add to main widget
            insert_index = self.tab_widget.count() - 1  # Before "+" tab
            self.tab_widget.insertTab(insert_index, tab, tab_text)
            self.tab_widget.workflow_tabs.append(tab)
        
        # Remove second widget
        self.splitter.widget(1).deleteLater()
        self.second_tab_widget = None
        
        self.is_split = False
        self.split_button.setText("Split View")

    def on_tab_dragged_out(self, tab_widget: WorkflowTabWidget, tab_text: str):
        """Handle tab dragged from main widget to secondary"""
        if not self.is_split:
            self.create_split_view()
        
        if self.second_tab_widget:
            # Remove from main widget
            if tab_widget in self.tab_widget.workflow_tabs:
                self.tab_widget.workflow_tabs.remove(tab_widget)
            
            # Add to secondary widget
            insert_index = self.second_tab_widget.count() - 1
            self.second_tab_widget.insertTab(insert_index, tab_widget, tab_text)
            self.second_tab_widget.workflow_tabs.append(tab_widget)
            self.second_tab_widget.setCurrentWidget(tab_widget)

    def on_tab_dragged_out_secondary(self, tab_widget: WorkflowTabWidget, tab_text: str):
        """Handle tab dragged from secondary widget back to main"""
        if self.second_tab_widget:
            # Remove from secondary widget
            if tab_widget in self.second_tab_widget.workflow_tabs:
                self.second_tab_widget.workflow_tabs.remove(tab_widget)
            
            # If secondary is empty (except Source and +), merge
            if len(self.second_tab_widget.workflow_tabs) == 0:
                self.merge_split_view()
            
            # Add to main widget
            insert_index = self.tab_widget.count() - 1
            self.tab_widget.insertTab(insert_index, tab_widget, tab_text)
            self.tab_widget.workflow_tabs.append(tab_widget)
            self.tab_widget.setCurrentWidget(tab_widget)

    def on_quit(self):
        self.tab_widget.save()
        if self.second_tab_widget:
            self.second_tab_widget.save()

        state = self._read_state()
        split_state = {"enabled": self.is_split}
        if self.is_split:
            split_state["sizes"] = self.splitter.sizes()

        state["SplitView"] = split_state

        if not self.is_split:
            state.pop("SecondaryWorkflows", None)

        with open(self.tab_widget.state_file, "w") as f:
            json.dump(state, f, indent=2)

    def reload_widget(self):
        reload(sys.modules["TabBar"])
        self.main_layout.removeWidget(self.splitter)
        self.splitter.deleteLater()
        
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.tab_widget = TabWidget(self.source_manager)
        self.splitter.addWidget(self.tab_widget)
        self.main_layout.addWidget(self.splitter)
        print("✅ Widget reloaded.")

    def _read_state(self):
        state_file = self.tab_widget.state_file
        if not state_file.exists():
            return {}
        try:
            with open(state_file, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}