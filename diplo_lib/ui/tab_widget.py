import os
from PySide6.QtWidgets import QTabBar, QWidget, QTabWidget, QLineEdit, QMenu, QMessageBox
from PySide6.QtWidgets import QFileDialog, QInputDialog, QPushButton, QSplitter, QWidget, QLabel, QVBoxLayout, QHBoxLayout, QScrollArea, QMessageBox
from PySide6.QtCore import Signal, Qt, QPoint
from PySide6.QtGui import QAction, QCursor
import json
from pathlib import Path

from ..utils.source_manager import SourceManager

from .source_tab.source_tab import SourcePlayerTab
from .workflow_tab.workflow_tab import WorkflowTabWidget


class TabBar(QTabBar):
    plus_clicked_signal = Signal()
    tab_context_menu = Signal(int, QPoint)  # index, position

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.line_edit = None
        self.editing_index = -1
        self.setMovable(True)  # Enable tab dragging to reorder
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)

    def show_context_menu(self, pos):
        """Show context menu for tab"""
        idx = self.tabAt(pos)
        if idx >= 1 and idx < self.count() - 1:  # Workflow tabs only
            self.tab_context_menu.emit(idx, self.mapToGlobal(pos))

    def mouseReleaseEvent(self, event) -> None:
        idx = self.tabAt(event.pos())
        if idx >= 0 and self.tabText(idx) == "+":
            self.plus_clicked_signal.emit()
            return
        return super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        idx = self.tabAt(event.pos())
        # exclude Source tab and "+" tab
        if idx >= 1 and idx < self.count() - 1:
            self.start_editing(idx)
        return super().mouseDoubleClickEvent(event)

    def start_editing(self, index: int):
        if self.line_edit is not None:
            return

        rect = self.tabRect(index)
        self.line_edit = QLineEdit(self)
        self.line_edit.setText(self.tabText(index))
        self.line_edit.setGeometry(rect)
        self.line_edit.setFocus()
        self.line_edit.selectAll()
        self.line_edit.editingFinished.connect(self.finish_editing)
        self.line_edit.show()
        self.editing_index = index

    def finish_editing(self):
        if self.line_edit and self.editing_index >= 0:
            new_text = self.line_edit.text().strip()
            if new_text:
                self.setTabText(self.editing_index, new_text)
            self.line_edit.deleteLater()
            self.line_edit = None
            self.editing_index = -1


class TabWidget(QTabWidget):
    tab_dragged_out = Signal(WorkflowTabWidget, str)  # widget, tab_text

    def __init__(self, source_manager: SourceManager, allow_drag_out=False, is_secondary=False, parent=None) -> None:
        super().__init__(parent)

        tab_bar = TabBar()
        self.setTabBar(tab_bar)
        self.setTabsClosable(True)

        self.workflow_tabs: list[WorkflowTabWidget] = []
        self.allow_drag_out = allow_drag_out
        self.is_secondary = is_secondary

        self.source_manager = source_manager
        self.project_root = Path(__file__).parent.parent.parent
        self.state_file = self.project_root / ".state.json"

        self.init_ui()

        self.tabCloseRequested.connect(self.close_tab)
        tab_bar.plus_clicked_signal.connect(self.handle_tab_clicked)
        tab_bar.tab_context_menu.connect(self.show_tab_context_menu)

    def show_tab_context_menu(self, index: int, pos: QPoint):
        """Show context menu for tab with move option"""
        if not self.allow_drag_out:
            return
        
        widget = self.widget(index)
        if not isinstance(widget, WorkflowTabWidget):
            return
        
        menu = QMenu(self)
        
        if self.is_secondary:
            move_action = QAction("Move to Main View", self)
        else:
            move_action = QAction("Move to Split View", self)
        
        move_action.triggered.connect(lambda: self.move_tab_to_other_view(index))
        menu.addAction(move_action)
        
        menu.exec(pos)

    def move_tab_to_other_view(self, index: int):
        """Move tab to the other view (main <-> split)"""
        widget = self.widget(index)
        tab_text = self.tabText(index)
        
        if not isinstance(widget, WorkflowTabWidget):
            return
        
        # Remove from this widget
        self.removeTab(index)
        if widget in self.workflow_tabs:
            self.workflow_tabs.remove(widget)
        
        # Signal parent to handle the move
        self.tab_dragged_out.emit(widget, tab_text)

    def init_ui(self):
        self.video_tab = SourcePlayerTab(self.source_manager)
        
        self.addTab(self.video_tab, "Source")
        
        # DON'T create a default workflow - load() will handle creating workflows
        # if not self.is_secondary:
        #     workflow_tab = WorkflowTabWidget(self.source_manager)
        #     self.addTab(workflow_tab, "Workflow 1")
        #     self.workflow_tabs.append(workflow_tab)

        self.tabBar().setTabButton(0, self.tabBar().ButtonPosition.RightSide, None)

        self.add_tab_widget = QWidget()
        self.addTab(self.add_tab_widget, "+")
        self.tabBar().setTabButton(self.count() - 1, self.tabBar().ButtonPosition.RightSide, None)

        # Start on Source tab (load() will switch to workflow tab if any exist)
        self.setCurrentIndex(0)

    def handle_tab_clicked(self):
        self.insert_new_tab()

    def insert_new_tab(self, tab: WorkflowTabWidget | None = None, skip_emit=False):
        insert_index = self.count() - 1
        new_tab = tab if tab is not None else WorkflowTabWidget(self.source_manager)
        
        # If it's a new tab (not passed in), assign temp directory
        if tab is None:
            new_tab.assign_temporary_workflow_dir()
            # Connect dirty signal - handle if graph_changed doesn't exist
            try:
                new_tab.graph_vis.graph.graph_changed.connect(new_tab.mark_dirty)
                new_tab.graph_vis.graph.graph_changed.connect(lambda t=new_tab: self.update_tab_name(t))
            except AttributeError:
                print("Warning: graph_changed signal not available")
        
        tab_name = new_tab.get_display_name()
        
        self.insertTab(insert_index, new_tab, tab_name)
        self.setCurrentIndex(insert_index)
        self.workflow_tabs.append(new_tab)
        
        # Only emit frame if explicitly requested (not during load)
        if not skip_emit:
            self.source_manager.emit_frame()

    def update_tab_name(self, tab: WorkflowTabWidget):
        """Update the tab name to match the workflow"""
        index = self.indexOf(tab)
        if index >= 0:
            self.setTabText(index, tab.get_display_name())

    def close_tab(self, index, skip_temp_cleanup=False):  # Add parameter
        widget = self.widget(index)
        if index == 0:  # Don't close Source
            return
        if widget == self.add_tab_widget:  # Don't close "+"
            return
        
        # Warn about unsaved changes
        if not skip_temp_cleanup and isinstance(widget, WorkflowTabWidget):
            if widget.is_dirty:
                response = QMessageBox.question(
                    self,
                    "Unsaved Changes",
                    f"Workflow '{widget.get_display_name()}' has unsaved changes. Close anyway?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No
                )
                if response == QMessageBox.StandardButton.No:
                    return  # Don't close
        
        # Cleanup temporary workflow directories
        if widget.workflow_dir and "temp_workflow_" in str(widget.workflow_dir):
            response = QMessageBox.question(
                self,
                "Temporary Workflow",
                f"Delete temporary results in {widget.workflow_dir.name}?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if response == QMessageBox.StandardButton.Yes:
                import shutil
                try:
                    shutil.rmtree(widget.workflow_dir)
                except Exception as e:
                    print(f"Could not delete: {e}")
    
        # Remove from list BEFORE removing from UI
        if isinstance(widget, WorkflowTabWidget) and widget in self.workflow_tabs:
            self.workflow_tabs.remove(widget)
        
        self.removeTab(index)
        widget.deleteLater()

    def _build_workflow_state(self):
        state = {
            "SavedWorkflows": [],
            "UnsavedWorkflows": []
        }

        for tab in self.workflow_tabs:
            if tab.workflow_file_path and not tab.is_dirty:
                try:
                    rel_path = Path(tab.workflow_file_path).relative_to(self.project_root)
                    state["SavedWorkflows"].append(str(rel_path))
                except ValueError:
                    state["SavedWorkflows"].append(tab.workflow_file_path)
            else:
                file_path_to_store = None
                if tab.workflow_file_path:
                    try:
                        file_path_to_store = str(Path(tab.workflow_file_path).relative_to(self.project_root))
                    except ValueError:
                        file_path_to_store = tab.workflow_file_path

                state["UnsavedWorkflows"].append({
                    "name": tab.get_display_name(),
                    "file_path": file_path_to_store,
                    "state": tab.get_state()
                })

        return state

    def save(self):
        """Save state of open workflow tabs and source directory"""
        state = {}
        if self.state_file.exists():
            try:
                with open(self.state_file, "r") as f:
                    state = json.load(f)
            except (json.JSONDecodeError, FileNotFoundError):
                state = {}

        if not self.is_secondary:
            if self.source_manager.image_directory:
                try:
                    rel_path = Path(self.source_manager.image_directory).relative_to(self.project_root)
                    state["SourceDirectory"] = str(rel_path)
                except ValueError:
                    state["SourceDirectory"] = self.source_manager.image_directory

            state["MainWorkflows"] = self._build_workflow_state()
        else:
            state["SecondaryWorkflows"] = self._build_workflow_state()

        with open(self.state_file, "w") as f:
            json.dump(state, f, indent=2)

    def load(self):
        """Load previously open workflows and source directory from state"""
        try:
            with open(self.state_file, "r") as f:
                state = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print(".state.json not found or invalid, creating blank workspace")
            if not self.is_secondary:
                self.insert_new_tab(skip_emit=True)
            return

        if not self.is_secondary:
            source_dir = state.get("SourceDirectory")
            if source_dir:
                dir_path = self.project_root / source_dir
                if not dir_path.exists():
                    dir_path = Path(source_dir)
                if dir_path.exists():
                    self.source_manager.load_directory(str(dir_path))
                    print(f"Restored source directory: {dir_path}")

        if self.is_secondary:
            workflows_state = state.get("SecondaryWorkflows")
        else:
            workflows_state = state.get("MainWorkflows")
            if workflows_state is None:
                # Backward compatibility with old format
                workflows_state = {
                    "SavedWorkflows": state.get("SavedWorkflows", []),
                    "UnsavedWorkflows": state.get("UnsavedWorkflows", [])
                }

        saved_workflows = workflows_state.get("SavedWorkflows", []) if workflows_state else []
        unsaved_workflows = workflows_state.get("UnsavedWorkflows", []) if workflows_state else []

        for rel_path_str in saved_workflows:
            file_path = self.project_root / rel_path_str
            if not file_path.exists():
                file_path = Path(rel_path_str)

            if file_path.exists():
                try:
                    workflow_tab = WorkflowTabWidget(self.source_manager)
                    workflow_tab.load_workflow_from_path(str(file_path))
                    try:
                        workflow_tab.graph_vis.graph.graph_changed.connect(workflow_tab.mark_dirty)
                        workflow_tab.graph_vis.graph.graph_changed.connect(
                            lambda t=workflow_tab: self.update_tab_name(t)
                        )
                    except AttributeError:
                        print("Warning: graph_changed signal not available")
                    self.insert_new_tab(workflow_tab, skip_emit=True)
                except Exception as e:
                    print(f"Error loading workflow {file_path}: {e}")
            else:
                print(f"Workflow file not found: {file_path}")

        for workflow_info in unsaved_workflows:
            try:
                workflow_tab = WorkflowTabWidget(self.source_manager)
                workflow_tab.load_state(workflow_info["state"])

                if workflow_info.get("file_path"):
                    file_path = self.project_root / workflow_info["file_path"]
                    if not file_path.exists():
                        file_path = Path(workflow_info["file_path"])
                    workflow_tab.workflow_file_path = str(file_path) if file_path.exists() else None

                workflow_tab.assign_temporary_workflow_dir()
                workflow_tab.is_dirty = True
                try:
                    workflow_tab.graph_vis.graph.graph_changed.connect(workflow_tab.mark_dirty)
                    workflow_tab.graph_vis.graph.graph_changed.connect(
                        lambda t=workflow_tab: self.update_tab_name(t)
                    )
                except AttributeError:
                    print("Warning: graph_changed signal not available")
                self.insert_new_tab(workflow_tab, skip_emit=True)
            except Exception as e:
                print(f"Error loading unsaved workflow: {e}")

        if not self.workflow_tabs and not self.is_secondary:
            self.insert_new_tab(skip_emit=True)

        if not self.is_secondary:
            self.source_manager.emit_frame()