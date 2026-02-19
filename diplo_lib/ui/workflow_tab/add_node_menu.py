from PySide6.QtGui import QAction, Qt
from PySide6.QtWidgets import (
    QGraphicsSceneMouseEvent,
    QInputDialog,
    QMenu,
)

from ...core.custom_nodes import (
    DilateNode, ErodeNode, MaxNode, MinNode, MorphologyOperationNode, PixelwiseAnd,
    RegionOfInterestNode, SourceNode, ABSDiffNode, SplitChannelNode, ThresholdNode,
    InvertNode, ClampedDiffNode, FindContoursNode, SaveContourCropsNode,
    ClassificationNode, DeconvolutionNode, PlotContourAreaHistogramNode,
    PlotClassificationHistogramNode,
    CalculateRegionPropsNode,
)  


class AddNodeMenu(QMenu):

    def __init__(self, event: QGraphicsSceneMouseEvent):
        super().__init__()
        self._event = event
        self._actions: dict[QAction, type] = {}

        self.init_ui()

    def init_ui(self):
        action = QAction("Source Node", self)
        self._actions[action] = SourceNode
        self.addAction(action)

        ################################################
        ## Three channel image nodes
        ################################################
        menu_3C = self.addMenu("3 channel operations") 
        # action = QAction("Invert", self)
        # self._actions[action] = Invert3CNode
        # menu_3C.addAction(action)
        action = QAction("Split channels", self)
        self._actions[action] = SplitChannelNode
        menu_3C.addAction(action)


        ################################################
        ## One channel image nodes
        ################################################
        menu_1C = self.addMenu("1 channel operations") 

        menu_morph = menu_1C.addMenu("Morphology operations") 
        action = QAction("MorphologyOperation", self)
        self._actions[action] = MorphologyOperationNode
        menu_morph.addAction(action)
        action = QAction("Dilate", self)
        self._actions[action] = DilateNode
        menu_morph.addAction(action)
        action = QAction("Erode", self)
        self._actions[action] = ErodeNode
        menu_morph.addAction(action)

        menu_pxwise = menu_1C.addMenu("Pixelwise operations") 
        action = QAction("Pixelwise Min", self)
        self._actions[action] = MinNode
        menu_pxwise.addAction(action)
        action = QAction("Pixelwise Max", self)
        self._actions[action] = MaxNode
        menu_pxwise.addAction(action)
        action = QAction("Invert", self)
        self._actions[action] = InvertNode
        menu_pxwise.addAction(action)
        action = QAction("PixelwiseAnd", self)
        self._actions[action] = PixelwiseAnd
        menu_pxwise.addAction(action)

        action = QAction("Threshold", self)
        self._actions[action] = ThresholdNode
        menu_1C.addAction(action)
        action = QAction("Absolute Diff", self)
        self._actions[action] = ABSDiffNode
        menu_1C.addAction(action)
        action = QAction("Clamped Diff", self)
        self._actions[action] = ClampedDiffNode
        menu_1C.addAction(action)
        action = QAction("ROI", self)
        self._actions[action] = RegionOfInterestNode
        menu_1C.addAction(action)
        action = QAction("Find Contours", self)
        self._actions[action] = FindContoursNode
        menu_1C.addAction(action)
        action = QAction("Save Contour Crops", self)  # Add this
        self._actions[action] = SaveContourCropsNode  # Add this
        menu_1C.addAction(action)  # Add this
        action = QAction("Classification", self)
        self._actions[action] = ClassificationNode
        menu_1C.addAction(action)
        action = QAction("Deconvolution", self)
        self._actions[action] = DeconvolutionNode
        menu_1C.addAction(action)
        action = QAction("Plot Contour Area Histogram", self)
        self._actions[action] = PlotContourAreaHistogramNode
        menu_1C.addAction(action)
        action = QAction("Plot Classification Histogram", self)
        self._actions[action] = PlotClassificationHistogramNode
        menu_1C.addAction(action)
        action = QAction("Calculate Region Props", self)
        self._actions[action] = CalculateRegionPropsNode
        menu_1C.addAction(action)


    def run(self):
        res = self.exec_(self._event.screenPos())
        if res is None:
            return None, {}

        params = {}
        if self._actions[res] == SourceNode:
            color, ok = QInputDialog.getItem(
                None, "Parameters",
                "Colortype", ["Color", "Gray"], 0,
                False, Qt.WindowType.WindowStaysOnTopHint
            )
            if not ok:
                return None, {}

            frames, ok = QInputDialog.getInt(
                None, "Set number of frames", "Number of frames:", 1, 1, 10, 1
            )
            if not ok:
                return None, {}

            resize_choice, ok = QInputDialog.getItem(
                None, "Resize", "Enable resize?", ["Yes", "No"], 0,
                False, Qt.WindowType.WindowStaysOnTopHint
            )
            if not ok:
                return None, {}

            params["grayscale_mode"] = color == "Gray"
            params["n_frames"] = frames

            if resize_choice == "Yes":
                width, ok = QInputDialog.getInt(
                    None, "Resize width", "Target width:", 2560, 1, 10000, 10
                )
                if not ok:
                    return None, {}

                height, ok = QInputDialog.getInt(
                    None, "Resize height", "Target height:", 2560, 1, 10000, 10
                )
                if not ok:
                    return None, {}

                params["enable_resize"] = True
                params["target_size"] = (width, height)
            else:
                params["enable_resize"] = False

            return SourceNode, params

        # NEW: prompt for number of inputs on Min/Max
        if self._actions[res] in (MinNode, MaxNode):
            value, ok = QInputDialog.getInt(
                None,
                "Set number of inputs",
                "Number of input images:",
                2, 2, 20, 1
            )
            if ok:
                params["n_inputs"] = value
            else:
                return None, {}
            return self._actions[res], params

        return self._actions[res], {}

