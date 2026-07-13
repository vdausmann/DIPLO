from typing import Any, Optional, override, TYPE_CHECKING
import random
import numpy as np
import cv2 as cv
import json
import os
from pathlib import Path

# Import required libraries
import torch
try:
    from transformers import ViTForImageClassification
except ImportError:
    from transformers.models.vit import ViTForImageClassification
from torch.utils.data import Dataset, DataLoader
from PIL import Image
import pandas as pd
import torchvision.transforms.functional as F
try:
    from skimage import measure
except ImportError:
    print("Error: skimage not installed. Install with: pip install scikit-image")

if TYPE_CHECKING:
    from ..utils.source_manager import SourceManager  # GUI-only; kept out of the headless import path
from .nodes import Node, Graph
from .types import ColorImage, Float, GrayScaleImage, Int, MorphologyTypes, ThresholdType, Contours, String, Labels

class IDXNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [], [("Idx", Int)])

    @override
    def compute_function(self, inputs):
        idx = random.randint(0, 100)
        print(idx)
        return [idx]


class SourceNode(Node):
    def __init__(self, graph: Graph, source_manager: "SourceManager", n_frames: int = 1,
                 grayscale_mode: bool = False, enable_resize: bool = True, target_size: tuple[int, int] = (2560, 2560)):

        if grayscale_mode:
            super().__init__(graph, [("Offset", Int)], [*[("Image", GrayScaleImage) for _ in
                                                 range(n_frames)]])
        else:
            super().__init__(graph, [("Offset", Int)], [*[("Image", ColorImage) for _ in
                                                 range(n_frames)]])

        self.n_frames = n_frames
        self.grayscale_mode = grayscale_mode
        self.source_manager = source_manager
        
        # Add target size for resizing
        self.target_size = target_size  # Target dimensions (width, height)
        self.enable_resize = enable_resize  # Enable/disable resizing

        self.name = "SourceNode"

        self.min_values = [Int(value=0)]
        self.max_values = [Int(value=self.source_manager.get_number_of_frames())]
        self.default_values = [Int(value=0)]

    @override
    def to_dict(self):
        d = super().to_dict()
        d["params"] = {
            "n_frames": self.n_frames,
            "grayscale_mode": self.grayscale_mode,
            "enable_resize": self.enable_resize,
            "target_size": self.target_size
        }
        return d

    def resize_if_needed(self, img):
        """Resize image if it's larger than target size"""
        if img is None or not self.enable_resize:
            return img
        
        height, width = img.shape[:2]
        target_h, target_w = self.target_size
        
        # Only resize if image is larger than target
        if height > target_h or width > target_w:
            print(f"Resizing image from {width}x{height} to {target_w}x{target_h}")
            img = cv.resize(img, (target_w, target_h), interpolation=cv.INTER_AREA)
        
        return img

    @override
    def compute_function(self, inputs):
        offset = inputs[0].value
        frames = self.source_manager.get_next_n_frames(self.n_frames, offset, self.grayscale_mode)
        
        if frames is None:
            if self.grayscale_mode:
                frames = [GrayScaleImage(None) for _ in range(self.n_frames)]
            else:
                frames = [ColorImage(None) for _ in range(self.n_frames)]
        else:
            # Resize each frame if needed
            resized_frames = []
            for frame in frames:
                if frame.value is not None:
                    resized_img = self.resize_if_needed(frame.value)
                    if self.grayscale_mode:
                        resized_frames.append(GrayScaleImage(value=resized_img))
                    else:
                        resized_frames.append(ColorImage(value=resized_img))
                else:
                    resized_frames.append(frame)
            frames = resized_frames
        
        return frames

    @override
    def to_dict(self):
        d = super().to_dict()
        d["params"] = {"n_frames": self.n_frames, "grayscale_mode": self.grayscale_mode}
        return d


class ABSDiffNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image 1", GrayScaleImage), ("Image 2", GrayScaleImage)],
                         [("Result Image", GrayScaleImage)])
        self.name = "AbsDiffNode"

    @override
    def compute_function(self, inputs: list[Optional[GrayScaleImage]]):
        if inputs[0] is None or inputs[1] is None:
            return [GrayScaleImage(value=None)]
        img1 = inputs[0].value
        img2 = inputs[1].value
        if img1 is None or img2 is None:
            return [GrayScaleImage(value=None)]
        img = cv.absdiff(img1, img2)
        return [GrayScaleImage(value=img)]


class ThresholdNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image 1", GrayScaleImage), ("Threshold value", Float),
                                 ("New value", Int), ("Type", ThresholdType)],
                         [("Result Image", GrayScaleImage), ("Threshold value", Float), ("Type", ThresholdType)])
        self.name = "ThresholdNode"

        self.min_values[1] = Float(value=0)
        self.min_values[2] = Int(value=0)
        self.max_values[1] = Float(value=255)
        self.max_values[2] = Int(value=255)

        self.default_values[1] = Float(value=10)
        self.default_values[2] = Int(value=255)
        self.default_values[3] = ThresholdType(value="Binary")

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [GrayScaleImage(value=None), Float(value=0), inputs[3]]
        img1 = inputs[0].value
        if img1 is None:
            return [GrayScaleImage(value=None), Float(value=0), inputs[3]]

        t, img = cv.threshold(img1, inputs[1].value, inputs[2].value, ThresholdType.options[inputs[3].value])
        return [GrayScaleImage(value=img), Float(value=t), inputs[3]]


class InvertNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image 1", GrayScaleImage)],
                         [("Result Image", GrayScaleImage)])
        self.name = "InvertNode"

    @override
    def compute_function(self, inputs: list[Optional[GrayScaleImage]]):
        if inputs[0] is None:
            return [GrayScaleImage(value=None)]
        img1 = inputs[0].value
        if img1 is None:
            return [GrayScaleImage(value=None)]
        img = cv.bitwise_not(img1)
        return [GrayScaleImage(value=img)]

class MinNode(Node):
    def __init__(self, graph: Graph, n_inputs: int = 2):
        input_sockets = [("Image " + str(i+1), GrayScaleImage) for i in range(n_inputs)]
        super().__init__(graph, input_sockets, [("Result Image", GrayScaleImage)])
        self.n_inputs = n_inputs
        self.name = "MinNode"

    @override
    def compute_function(self, inputs: list[Optional[GrayScaleImage]]):
        # Filter out None inputs
        valid_images = []
        for inp in inputs:
            if inp is not None and inp.value is not None:
                valid_images.append(inp.value)
        
        if len(valid_images) == 0:
            return [GrayScaleImage(value=None)]
        
        # Compute minimum across all valid images
        img = np.minimum.reduce(valid_images)
        return [GrayScaleImage(value=img)]
    
    @override
    def to_dict(self):
        d = super().to_dict()
        d["params"] = {"n_inputs": self.n_inputs}
        return d


class MaxNode(Node):
    def __init__(self, graph: Graph, n_inputs: int = 2):
        input_sockets = [("Image " + str(i+1), GrayScaleImage) for i in range(n_inputs)]
        super().__init__(graph, input_sockets, [("Result Image", GrayScaleImage)])
        self.n_inputs = n_inputs
        self.name = "MaxNode"

    @override
    def compute_function(self, inputs: list[Optional[GrayScaleImage]]):
        # Filter out None inputs
        valid_images = []
        for inp in inputs:
            if inp is not None and inp.value is not None:
                valid_images.append(inp.value)
        
        if len(valid_images) == 0:
            return [GrayScaleImage(value=None)]
        
        # Compute maximum across all valid images
        img = np.maximum.reduce(valid_images)
        return [GrayScaleImage(value=img)]
    
    @override
    def to_dict(self):
        d = super().to_dict()
        d["params"] = {"n_inputs": self.n_inputs}
        return d


class ClampedDiffNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph,
                         parameter_template=[
                             ("Image 1", GrayScaleImage),
                             ("Image 2", GrayScaleImage),
                             ("Cutoff", Int)
                         ],
                         result_template=[
                             ("Result Image", GrayScaleImage)
                         ])

        self.min_values[2] = Int(0)
        self.max_values[2] = Int(255)
        self.default_values[2] = Int(0)

        self.name = "ClampedDiff"

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None or inputs[1] is None:
            return [GrayScaleImage(value=None)]
        img1 = inputs[0].value
        img2 = inputs[1].value
        if img1 is None or img2 is None:
            return [GrayScaleImage(value=None)]
        res = img1.astype(np.int32) - img2.astype(np.int32)
        res[res < inputs[2].value] = 0
        res = res.astype(np.uint8)
        return [GrayScaleImage(value=res)]


class SplitChannelNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image", ColorImage)],
                         [("Channel 1", GrayScaleImage), ("Channel 2", GrayScaleImage),
                          ("Channel 3", GrayScaleImage)])
        self.name = "SplitChannelsNode"

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [GrayScaleImage(value=None), GrayScaleImage(value=None), GrayScaleImage(value=None)]
        img1 = inputs[0].value
        if img1 is None:
            return [GrayScaleImage(value=None), GrayScaleImage(value=None), GrayScaleImage(value=None)]

        ch1, ch2, ch3 = cv.split(img1)
        return [GrayScaleImage(value=ch1), GrayScaleImage(ch2), GrayScaleImage(ch3)]


class RegionOfInterestNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image", GrayScaleImage), ("x", Int), ("y", Int),
                                 ("width", Int), ("height", Int)],
                         [("Result Image", GrayScaleImage)])
        self.name = "RegionOfInterestNode"

        self.default_values[1] = Int(0)
        self.default_values[2] = Int(0)
        self.default_values[3] = Int(-1)
        self.default_values[4] = Int(-1)

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [GrayScaleImage(value=None)]
        img = inputs[0].value
        if img is None:
            return [GrayScaleImage(value=None)]

        x = inputs[1].value
        y = inputs[2].value
        width = inputs[3].value
        height = inputs[4].value 

        if width <= 0:
            width = img.shape[1] - x
        if height <= 0:
            height = img.shape[0] - y

        res = img[y:y+height, x:x+width]
        return [GrayScaleImage(value=res)]


class ErodeNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image", GrayScaleImage), ("kernelSize", Int),
                                 ("iterations", Int)],
                         [("Result Image", GrayScaleImage)])
        self.name = "ErodeNode"

        self.min_values[1] = Int(0)
        self.min_values[2] = Int(0)

        self.default_values[1] = Int(3)
        self.default_values[2] = Int(1)

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [GrayScaleImage(value=None)]
        img = inputs[0].value
        if img is None:
            return [GrayScaleImage(value=None)]

        kernel = np.ones((inputs[1].value, inputs[1].value))
        res = cv.erode(img, kernel, iterations=inputs[2].value)
        return [GrayScaleImage(value=res)]

class DilateNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image", GrayScaleImage), ("kernelSize", Int),
                                 ("iterations", Int)],
                         [("Result Image", GrayScaleImage)])
        self.name = "DilateNode"

        self.min_values[1] = Int(0)
        self.min_values[2] = Int(0)

        self.default_values[1] = Int(3)
        self.default_values[2] = Int(1)

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [GrayScaleImage(value=None)]
        img = inputs[0].value
        if img is None:
            return [GrayScaleImage(value=None)]

        kernel = np.ones((inputs[1].value, inputs[1].value))
        res = cv.dilate(img, kernel, iterations=inputs[2].value)
        return [GrayScaleImage(value=res)]


class PixelwiseAnd(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph,
                         parameter_template=[
                             ("Image 1", GrayScaleImage),
                             ("Image 2", GrayScaleImage),
                         ],
                         result_template=[
                             ("Result Image", GrayScaleImage)
                         ])

        self.name = "PixelwiseAnd"

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None or inputs[1] is None:
            return [GrayScaleImage(value=None)]
        img1 = inputs[0].value
        img2 = inputs[1].value
        if img1 is None or img2 is None:
            return [GrayScaleImage(value=None)]
        res = cv.bitwise_and(img1, img2)
        return [GrayScaleImage(value=res)]

class MorphologyOperationNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, [("Image", GrayScaleImage), ("operation", MorphologyTypes), ("kernelSize", Int),
                                 ("iterations", Int)],
                         [("Result Image", GrayScaleImage)])
        self.name = "MorphologyOperationNode"

        self.min_values[2] = Int(0)
        self.min_values[3] = Int(0)

        self.default_values[2] = Int(3)
        self.default_values[3] = Int(1)
        self.default_values[1] = MorphologyTypes("Close")

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [GrayScaleImage(value=None)]
        img = inputs[0].value
        if img is None:
            return [GrayScaleImage(value=None)]

        kernel = np.ones((inputs[2].value, inputs[2].value))
        res = cv.morphologyEx(img, MorphologyTypes.options[inputs[1].value], kernel, iterations=inputs[3].value)
        return [GrayScaleImage(value=res)]

class FindContoursNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, 
                         parameter_template=[
                             ("Input Image", GrayScaleImage),
                             ("Draw On Image", GrayScaleImage),
                             ("Mode", Int),
                             ("Method", Int),
                             ("Min Area", Int),
                             ("Draw Color R", Int),
                             ("Draw Color G", Int),
                             ("Draw Color B", Int),
                             ("Thickness", Int)
                         ],
                         result_template=[
                             ("Result Image", ColorImage),
                             ("Contour Count", Int),
                             ("Contours", Contours)
                         ])
        
        self.name = "FindContoursNode"
        
        # Set default values
        self.default_values[2] = Int(cv.RETR_EXTERNAL)
        self.default_values[3] = Int(cv.CHAIN_APPROX_SIMPLE)
        self.default_values[4] = Int(100)  # NEW: Default min area = 100
        self.default_values[5] = Int(0)    # Red = 0
        self.default_values[6] = Int(255)  # Green = 255
        self.default_values[7] = Int(0)    # Blue = 0
        self.default_values[8] = Int(2)    # Thickness
        
        # Set min/max values
        self.min_values[4] = Int(0)        # NEW: Min Area min value
        self.max_values[4] = Int(10000)    # NEW: Min Area max value
        
        # Set min/max values for colors
        self.min_values[5] = Int(0)
        self.max_values[5] = Int(255)
        self.min_values[6] = Int(0)
        self.max_values[6] = Int(255)
        self.min_values[7] = Int(0)
        self.max_values[7] = Int(255)
        self.min_values[8] = Int(-1)  # -1 means filled
        self.max_values[8] = Int(50)

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [ColorImage(value=None), Int(0), Contours(value=[])]
        
        img = inputs[0].value
        if img is None:
            return [ColorImage(value=None), Int(0), Contours(value=[])]
        
        # Determine which image to draw on
        if inputs[1] is not None and inputs[1].value is not None:
            draw_img = inputs[1].value
        else:
            draw_img = img
        
        # Find contours on the input image
        all_contours, _ = cv.findContours(img, inputs[2].value, inputs[3].value)
        
        # NEW: Filter contours by minimum area
        min_area = inputs[4].value
        filtered_contours = []
        for contour in all_contours:
            area = cv.contourArea(contour)
            if area >= min_area:
                filtered_contours.append(contour)
        
        print(f"FindContoursNode: Found {len(all_contours)} total contours, {len(filtered_contours)} after area filter (min_area={min_area})")
        
        # Convert draw image to color if it's grayscale
        if len(draw_img.shape) == 2:
            result_img = cv.cvtColor(draw_img, cv.COLOR_GRAY2BGR)
        else:
            result_img = draw_img.copy()
        
        # Create BGR color tuple from RGB inputs (OpenCV uses BGR)
        color = (inputs[7].value, inputs[6].value, inputs[5].value)  # BGR order
        
        # Draw only the filtered contours
        cv.drawContours(result_img, filtered_contours, -1, color, inputs[8].value)
        
        return [ColorImage(value=result_img), Int(len(filtered_contours)), Contours(value=filtered_contours)]


class SaveContourCropsNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, 
                         parameter_template=[
                             ("Input Image", GrayScaleImage),
                             ("Contours", Contours),
                             ("Padding", Int),
                             ("Min Area", Int)
                         ],
                         result_template=[
                             ("Saved Count", Int),
                             ("Output Directory", String),
                             ("Status", String)
                         ])
        
        self.name = "SaveContourCropsNode"
        
        # Internal attributes - use WORKFLOW_DIR if available
        workflow_dir = os.environ.get("WORKFLOW_DIR", ".")
        self.output_directory = str(Path(workflow_dir) / "contour_crops")
        self.filename_prefix = "crop"
        self.metadata_filename = "crops_metadata.json"
        
        # Set default values
        self.default_values[2] = Int(value=5)  # Padding
        self.default_values[3] = Int(value=100)  # Min Area
        
        # Set min/max values
        self.min_values[2] = Int(value=0)
        self.max_values[2] = Int(value=100)
        self.min_values[3] = Int(value=0)
        self.max_values[3] = Int(value=10000)

    def clear_output_directory(self):
        """Remove all files from the output directory"""
        import glob
        import os
        
        if not os.path.exists(self.output_directory):
            print(f"Directory {self.output_directory} does not exist, nothing to clear")
            return
        
        # Remove all image files
        patterns = ['*.png', '*.jpg', '*.jpeg', '*.tif', '*.tiff']
        removed_count = 0
        
        for pattern in patterns:
            files = glob.glob(os.path.join(self.output_directory, pattern))
            for file in files:
                try:
                    os.remove(file)
                    removed_count += 1
                except Exception as e:
                    print(f"Error removing {file}: {e}")
        
        # Also remove old metadata file if it exists
        metadata_path = os.path.join(self.output_directory, self.metadata_filename)
        if os.path.exists(metadata_path):
            try:
                os.remove(metadata_path)
                print(f"Removed old metadata file: {metadata_path}")
            except Exception as e:
                print(f"Error removing metadata file: {e}")
        
        print(f"Cleared {removed_count} files from {self.output_directory}")
        return removed_count

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None or inputs[1] is None:
            return [Int(value=0), String(value=""), String(value="Error: Missing inputs")]
        
        img = inputs[0].value
        contours = inputs[1].value
        
        if img is None or not contours:
            return [Int(value=0), String(value=""), String(value="Error: Invalid inputs")]
        
        padding = inputs[2].value
        min_area = inputs[3].value
        
        # Create output directory if it doesn't exist
        os.makedirs(self.output_directory, exist_ok=True)
        
        # Clear directory before saving new crops
        self.clear_output_directory()
        
        # Metadata list to store crop information
        metadata = []
        
        saved_count = 0
        for i, contour in enumerate(contours):
            # Filter by area
            area = cv.contourArea(contour)
            if area < min_area:
                continue
            
            # Get bounding box (without padding for metadata)
            x_orig, y_orig, w_orig, h_orig = cv.boundingRect(contour)
            
            # Add padding for actual crop
            x = max(0, x_orig - padding)
            y = max(0, y_orig - padding)
            w = min(img.shape[1] - x, w_orig + 2 * padding)
            h = min(img.shape[0] - y, h_orig + 2 * padding)
            
            # Crop image
            crop = img[y:y+h, x:x+w]
            
            # Save crop
            filename = f"{self.filename_prefix}_{saved_count:04d}.png"
            filepath = os.path.join(self.output_directory, filename)
            cv.imwrite(filepath, crop)
            
            # Store metadata with both original bbox and padded bbox
            crop_metadata = {
                "filename": filename,
                "crop_index": saved_count,
                "bbox": {
                    "x": int(x),
                    "y": int(y),
                    "width": int(w),
                    "height": int(h)
                },
                "bbox_original": {
                    "x": int(x_orig),
                    "y": int(y_orig),
                    "width": int(w_orig),
                    "height": int(h_orig)
                },
                "area": float(area),
                "padding_used": int(padding)
            }
            metadata.append(crop_metadata)
            
            saved_count += 1
        
        # Save metadata to JSON file
        metadata_path = os.path.join(self.output_directory, self.metadata_filename)
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Saved {saved_count} crops and metadata to {self.output_directory}")
        
        status = f"Saved {saved_count} crops to {self.output_directory}"
        return [Int(value=saved_count), String(value=self.output_directory), String(value=status)]


class ClassificationNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, 
                         parameter_template=[
                             ("Original Image", GrayScaleImage),
                             ("Crops Directory", String),
                             ("Entropy Threshold", Float),
                             ("Temperature", Float),
                             ("Batch Size", Int)
                         ],
                         result_template=[
                             ("Annotated Image", ColorImage),
                             ("Classification Count", Int),
                             ("Status", String)
                         ])
        
        self.name = "ClassificationNode"
        
        # Internal attributes - use WORKFLOW_DIR if available
        workflow_dir = os.environ.get("WORKFLOW_DIR", ".")
        
        # Hugging Face model ID (change to your own model)
        # You can upload your trained ViT model to HF Hub and use the model ID here
        self.hf_model_id = "Veit/diplo-vit-plankton"  # Default model; customize to your trained model
        self.output_csv = str(Path(workflow_dir) / "classifications.csv")
        self.binary_mode = False
        self.font_scale = 2  # Changed from 0.6 to 1.2 (double the size)
        self.font_thickness = 4  # Changed from 2 to 3 (thicker text)
        self.size_bar = False  # Remove scale bar from images
        
        # Set default values
        workflow_relative_crops = str(Path(workflow_dir) / "contour_crops")
        self.default_values[1] = String(value=workflow_relative_crops)
        self.default_values[2] = Float(value=1.0)
        self.default_values[3] = Float(value=1.5)
        self.default_values[4] = Int(value=64)
        
        # Set min/max values
        self.min_values[2] = Float(value=0.0)
        self.max_values[2] = Float(value=5.0)
        self.min_values[3] = Float(value=0.1)
        self.max_values[3] = Float(value=3.0)
        self.min_values[4] = Int(value=1)
        self.max_values[4] = Int(value=256)

        # Add color mapping for classes
        self.class_colors = {}
        self.default_color = (0, 255, 0)  # Green for unknown classes
        self.ood_color = (0, 0, 255)  # Red for OOD
        
        # Generate consistent colors for classes using hash
        self.color_seed = 42  # For reproducible colors
    
    def get_color_for_class(self, class_name, is_ood=False):
        """Get a consistent color for a given class name"""
        if is_ood:
            return self.ood_color
        
        # If we've seen this class before, return its color
        if class_name in self.class_colors:
            return self.class_colors[class_name]
        
        # Generate a new color based on class name hash
        import hashlib
        hash_value = int(hashlib.md5(class_name.encode()).hexdigest(), 16)
        
        # Generate bright, distinguishable colors
        # Use HSV color space for better visual separation
        hue = (hash_value % 180)  # 0-179 in OpenCV HSV
        saturation = 200 + (hash_value % 56)  # 200-255 for vibrant colors
        value = 200 + (hash_value % 56)  # 200-255 for bright colors
        
        # Convert HSV to BGR
        import cv2 as cv
        hsv_color = np.uint8([[[hue, saturation, value]]])
        bgr_color = cv.cvtColor(hsv_color, cv.COLOR_HSV2BGR)[0][0]
        color = tuple(int(c) for c in bgr_color)
        
        # Store for consistency
        self.class_colors[class_name] = color
        return color

    def resize_to_larger_edge(self, image, target_size):
        """Resize image so larger edge equals target_size"""
        
        original_width, original_height = image.size
        larger_edge = max(original_width, original_height)
        scale_factor = target_size / larger_edge
        
        new_width = int(original_width * scale_factor)
        new_height = int(original_height * scale_factor)
        
        try:
            resized_image = F.resize(image, (new_height, new_width))
        except ValueError:
            print(f"Skipping: image size: {image.size}, new height: {new_height}, new width: {new_width}")
            return None
        return resized_image

    def custom_image_processor(self, image, target_size=(224, 224), padding_color=255):
        """Custom preprocessing matching your training routine"""
        from PIL import Image
        import torchvision.transforms as transforms
        
        if image.mode != 'RGB':
            image = image.convert('RGB')

        if self.size_bar:
            # Remove scale bar by cropping bottom 50 pixels
            width, height = image.size
            image = image.crop((0, 0, width, height - 50))
        
        # Resize the image
        resized_image = self.resize_to_larger_edge(image, 224)
        if resized_image is None:
            return None

        # Calculate padding
        new_width, new_height = resized_image.size
        padding_left = (target_size[0] - new_width) // 2
        padding_right = target_size[0] - new_width - padding_left
        padding_top = (target_size[1] - new_height) // 2
        padding_bottom = target_size[1] - new_height - padding_top

        # Apply padding
        padding = (padding_left, padding_top, padding_right, padding_bottom)
        pad_transform = transforms.Pad(padding, fill=padding_color)
        padded_image = pad_transform(resized_image)

        # Apply transformations
        transform_chain = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
        ])
        
        return transform_chain(padded_image)

    def find_non_overlapping_position(self, x, y, w, h, text_width, text_height, 
                                     occupied_regions, img_shape):
        """Find a position for the label that doesn't overlap with existing labels"""
        # Try positions in order: top, bottom, left, right
        positions = [
            (x, y - text_height - 10, 'top'),           # Above box
            (x, y + h + text_height, 'bottom'),         # Below box
            (x - text_width - 10, y, 'left'),           # Left of box
            (x + w + 10, y, 'right')                    # Right of box
        ]
        
        for px, py, position_type in positions:
            # Check bounds
            if px < 0 or py < 0 or px + text_width > img_shape[1] or py > img_shape[0]:
                continue
            
            # Check for overlap with existing labels
            new_rect = (px, py, px + text_width, py + text_height)
            overlaps = False
            
            for occupied in occupied_regions:
                ox1, oy1, ox2, oy2 = occupied
                # Check if rectangles overlap
                if not (new_rect[2] < ox1 or new_rect[0] > ox2 or 
                       new_rect[3] < oy1 or new_rect[1] > oy2):
                    overlaps = True
                    break
            
            if not overlaps:
                return px, py, new_rect
        
        # If all positions overlap, use default (top) position
        px, py = x, y - text_height - 10
        new_rect = (px, py, px + text_width, py + text_height)
        return px, py, new_rect

    @override
    def compute_function(self, inputs: list):
        print("=" * 80)
        print("ClassificationNode.compute_function called!")
        
        if inputs[0] is None:
            print("ERROR: Missing image")
            return [ColorImage(value=None), Int(value=0), String(value="Error: Missing image")]
        
        original_img = inputs[0].value
        crop_dir = inputs[1].value
        entropy_threshold = inputs[2].value
        temperature = inputs[3].value
        batch_size = inputs[4].value
        
        print(f"Original image shape: {original_img.shape if original_img is not None else 'None'}")
        print(f"Crop directory: {crop_dir}")
        
        if original_img is None:
            return [ColorImage(value=None), Int(value=0), String(value="Error: Invalid image")]
        
        # Convert grayscale to color if needed
        if len(original_img.shape) == 2:
            original_img = cv.cvtColor(original_img, cv.COLOR_GRAY2BGR)
        
        import os
        from pathlib import Path
        
        print(f"Checking crop directory: {crop_dir}")
        print(f"  Exists: {os.path.exists(crop_dir)}")
        if os.path.exists(crop_dir):
            files = list(Path(crop_dir).glob("*.png")) + list(Path(crop_dir).glob("*.jpg"))
            print(f"  Number of files: {len(files)}")
        
        print(f"Loading model from Hugging Face Hub: {self.hf_model_id}")
        
        if not os.path.exists(crop_dir):
            return [ColorImage(value=None), Int(value=0), String(value=f"Error: Directory {crop_dir} not found")]
        
        # Load metadata file
        metadata_path = os.path.join(crop_dir, "crops_metadata.json")
        if not os.path.exists(metadata_path):
            return [ColorImage(value=None), Int(value=0), String(value=f"Error: Metadata file not found at {metadata_path}")]
        
        try:
            with open(metadata_path, 'r') as f:
                crops_metadata = json.load(f)
            print(f"Loaded metadata for {len(crops_metadata)} crops")
        except Exception as e:
            return [ColorImage(value=None), Int(value=0), String(value=f"Error loading metadata: {str(e)}")]
        
        # Create a mapping from filename to metadata
        metadata_dict = {item['filename']: item for item in crops_metadata}
        
        try:
            
            # Custom dataset using your preprocessing
            class ImageFolderDataset(Dataset):
                def __init__(self, image_dir, processor_func):
                    self.image_dir = Path(image_dir)
                    self.image_files = sorted(list(self.image_dir.glob("*.png")) + \
                                             list(self.image_dir.glob("*.jpg")) + \
                                             list(self.image_dir.glob("*.jpeg")))
                    self.processor_func = processor_func
                
                def __len__(self):
                    return len(self.image_files)
                
                def __getitem__(self, idx):
                    img_path = self.image_files[idx]
                    image = Image.open(img_path)
                    
                    # Use custom processor
                    pixel_values = self.processor_func(image)
                    
                    if pixel_values is None:
                        # Return a dummy tensor if processing failed
                        pixel_values = torch.zeros((3, 224, 224))
                    
                    return {
                        'pixel_values': pixel_values,
                        'label': img_path.name,
                        'index': idx,
                        'path': str(img_path)
                    }
            
            print("Loading model from Hugging Face Hub...")
            try:
                vit = ViTForImageClassification.from_pretrained(self.hf_model_id)
            except Exception as e:
                error_msg = f"Failed to load model from Hugging Face Hub: {str(e)}\nModel ID: {self.hf_model_id}\nMake sure you have internet access or the model is cached locally."
                print(error_msg)
                return [ColorImage(value=None), Int(value=0), String(value=error_msg)]

            # Use cuda if available
            if torch.cuda.is_available():
                device = torch.device("cuda")
                print("Using CUDA")
            # Use MPS on Mac if available, otherwise CPU
            elif torch.backends.mps.is_available():
                device = torch.device("mps")
                print("Using MPS (Apple Silicon)")
            else:
                device = torch.device("cpu")
                print("Using CPU")

            # Load model directly to the target device using device_map
            vit.to(device)
            vit.eval()
            
            # Create dataset with custom processor
            dataset = ImageFolderDataset(crop_dir, self.custom_image_processor)
            print(f"Dataset size: {len(dataset)}")
            
            dataloader = DataLoader(
                dataset,
                batch_size=batch_size,
                shuffle=False,
                num_workers=0
            )
            
            predictions = []
            filenames = []
            probabilities = []
            entropy_scores = []
            ood_flags = []
            crop_paths = []
            
            print("Processing images...")
            for batch in dataloader:
                inputs_batch = batch['pixel_values'].to(device)
                
                with torch.no_grad():
                    outputs = vit(pixel_values=inputs_batch)
                
                # Apply temperature scaling
                scaled_logits = outputs.logits / temperature
                probs = torch.nn.functional.softmax(scaled_logits, dim=-1)
                
                # Calculate entropy
                entropy = -torch.sum(probs * torch.log(probs + 1e-10), dim=-1)
                
                if self.binary_mode:
                    top_probs, top_indices = torch.max(probs, dim=-1)
                    batch_labels = [[vit.config.id2label[idx.item()]] 
                                  for idx in top_indices]
                    top_probs_np = top_probs.unsqueeze(-1).cpu().numpy()
                else:
                    top_probs, top_indices = torch.topk(probs, min(5, probs.shape[-1]), dim=-1)
                    batch_labels = [[vit.config.id2label[idx.item()] for idx in indices_tensor] 
                                  for indices_tensor in top_indices]
                    top_probs_np = top_probs.cpu().numpy()
                
                batch_ood = (entropy > entropy_threshold).cpu().numpy()
                
                predictions.extend(batch_labels)
                filenames.extend(batch['label'])
                probabilities.extend(top_probs_np)
                entropy_scores.extend(entropy.cpu().numpy())
                ood_flags.extend(batch_ood)
                crop_paths.extend(batch['path'])
            
            print(f"Total predictions: {len(predictions)}")
            
            # Update metadata with classification results
            for i, (filename, prediction, probability, entropy, is_ood) in enumerate(zip(
                    filenames, predictions, probabilities, entropy_scores, ood_flags)):
                if filename in metadata_dict:
                    metadata_dict[filename]['classification'] = {
                        'prediction': prediction[0],
                        'probability': float(probability[0]),
                        'entropy': float(entropy),
                        'is_ood': bool(is_ood),
                        'top_5_predictions': [str(p) for p in prediction],
                        'top_5_probabilities': [float(p) for p in probability]
                    }
            
            # Save updated metadata back to file
            updated_metadata = list(metadata_dict.values())
            with open(metadata_path, 'w') as f:
                json.dump(updated_metadata, f, indent=2)
            print(f"Updated metadata saved to {metadata_path}")
            
            # # Save results to CSV (for backwards compatibility)
            # results_df = pd.DataFrame({
            #     'filename': filenames,
            #     'prediction': [pred[0] for pred in predictions],
            #     'probability': [prob[0] for prob in probabilities],
            #     'entropy': entropy_scores,
            #     'is_ood': ood_flags,
            #     'all_predictions': [str(pred) for pred in predictions],
            #     'all_probabilities': [str(prob) for prob in probabilities]
            # })
            
            # results_df.to_csv(self.output_csv, index=False)
            # print(f"Results saved to {self.output_csv}")
            
            # Create annotated image using metadata bboxes
            annotated_img = original_img.copy()
            occupied_regions = []  # Track occupied label regions

            # Clear class colors for new image
            self.class_colors.clear()
            
            for filename, prediction, probability, is_ood in zip(filenames, predictions, 
                                                                 probabilities, ood_flags):
                if filename not in metadata_dict:
                    print(f"Warning: No metadata found for {filename}")
                    continue
                
                metadata = metadata_dict[filename]
                bbox = metadata['bbox']
                
                x = bbox['x']
                y = bbox['y']
                w = bbox['width']
                h = bbox['height']
                
                print(f"Processing {filename}: {prediction[0]}, prob: {probability[0]:.2f}, OOD: {is_ood}")
                print(f"  BBox from metadata: x={x}, y={y}, w={w}, h={h}")
                
                # Get color based on class name
                label = prediction[0]
                color = self.get_color_for_class(label, is_ood)
                
                # Draw bounding box
                cv.rectangle(annotated_img, (x, y), (x + w, y + h), color, 2)
                
                # Prepare text
                prob = probability[0]
                text = f"{label}: {prob:.2f}"
                if is_ood:
                    text += " (OOD)"
                
                # Get text size for background
                (text_width, text_height), baseline = cv.getTextSize(
                    text, cv.FONT_HERSHEY_SIMPLEX, self.font_scale, self.font_thickness
                )
                
                # Find non-overlapping position
                text_x, text_y, occupied_rect = self.find_non_overlapping_position(
                    x, y, w, h, text_width, text_height + baseline + 10, 
                    occupied_regions, annotated_img.shape
                )
                occupied_regions.append(occupied_rect)
                
                # Draw text background
                cv.rectangle(annotated_img, 
                           (text_x, text_y - text_height - 5),
                           (text_x + text_width, text_y + 5),
                           color, -1)
                
                # Draw text
                cv.putText(annotated_img, text, (text_x, text_y - 5),
                          cv.FONT_HERSHEY_SIMPLEX, self.font_scale, (255, 255, 255),
                          self.font_thickness, cv.LINE_AA)
                
                # Optional: Draw line from box to label if label is displaced
                if abs(text_x - x) > 5 or abs(text_y - (y + h)) > 15:
                    cv.line(annotated_img, (x + w//2, y + h//2), 
                        (text_x + text_width//2, text_y), color, 2)
            
            print(f"Annotated {len(predictions)} crops")
            status = f"Classified {len(predictions)} crops. Results saved to {self.output_csv} and {metadata_path}"
            return [ColorImage(value=annotated_img), Int(value=len(predictions)), String(value=status)]
            
        except Exception as e:
            import traceback
            error_msg = f"Error during classification: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return [ColorImage(value=None), Int(value=0), String(value=error_msg)]

class PlotContourAreaHistogramNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(
            graph,
            parameter_template=[
                ("Contours", Contours),
                ("Bins", Int),
                ("Min Area (0=auto)", Int),
                ("Max Area (0=auto)", Int),
                ("Output Dir", String),
                ("Filename Prefix", String),
            ],
            result_template=[
                ("Histogram Image", ColorImage),
                ("Saved Path", String),
                ("Status", String),
            ]
        )
        self.name = "PlotContourAreaHistogramNode"

        # Use WORKFLOW_DIR for default output
        workflow_dir = os.environ.get("WORKFLOW_DIR", ".")
        
        self.default_values[1] = Int(value=20)
        self.default_values[2] = Int(value=0)
        self.default_values[3] = Int(value=0)
        self.default_values[4] = String(value=str(Path(workflow_dir) / "histograms"))  # UPDATED
        self.default_values[5] = String(value="contour_area_hist")

        self.min_values[1] = Int(value=1)
        self.max_values[1] = Int(value=200)

        self.min_values[2] = Int(value=0)
        self.max_values[2] = Int(value=10_000_000)
        
        self.min_values[3] = Int(value=0)
        self.max_values[3] = Int(value=10_000_000)

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None or inputs[0].value is None:
            return [ColorImage(value=None), String(value=""), String(value="Error: Missing contours")]

        contours = inputs[0].value
        if not contours:
            empty = np.zeros((300, 400, 3), dtype=np.uint8)
            return [ColorImage(value=empty), String(value=""), String(value="No contours found")]

        bins = max(1, int(inputs[1].value))
        min_area_input = int(inputs[2].value)
        max_area_input = int(inputs[3].value)
        output_dir = inputs[4].value if inputs[4] else "./histograms"
        filename_prefix = inputs[5].value if inputs[5] else "contour_area_hist"

        # Compute contour areas
        areas = [cv.contourArea(c) for c in contours if c is not None]
        if not areas:
            empty = np.zeros((300, 400, 3), dtype=np.uint8)
            return [ColorImage(value=empty), String(value=""), String(value="No valid contour areas")]

        # Auto-detect min/max if not specified
        min_area = min_area_input if min_area_input > 0 else min(areas)
        max_area = max_area_input if max_area_input > 0 else max(areas)

        # Filter areas by min/max range
        filtered_areas = [a for a in areas if min_area <= a <= max_area]
        filtered_count = len(filtered_areas)

        # Matplotlib (headless)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        ax.hist(areas, bins=bins, range=(min_area, max_area), color="#64B5F6", edgecolor="black")
        ax.set_xlabel("Contour Area (px)")
        ax.set_ylabel("Count")
        ax.set_title("Contour Area Histogram")
                
        # Add filtered contour count text to figure
        ax.text(0.98, 0.97, f"Contours in Range: {filtered_count}", 
                transform=ax.transAxes, fontsize=11, fontweight='bold',
                verticalalignment='top', horizontalalignment='right',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
        
        fig.tight_layout()


        # Convert to numpy image
        fig.canvas.draw()
        w, h = fig.canvas.get_width_height()
        # Use buffer_rgba() instead of deprecated tostring_rgb()
        buf = fig.canvas.buffer_rgba()
        img = np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4)
        # Convert RGBA to RGB by dropping alpha channel
        img = img[:, :, :3]
        plt.close(fig)

        # Save to disk
        os.makedirs(output_dir, exist_ok=True)
        filename = f"{filename_prefix}_bins{bins}_min{int(min_area)}_max{int(max_area)}.png"
        save_path = os.path.join(output_dir, filename)
        cv.imwrite(save_path, cv.cvtColor(img, cv.COLOR_RGB2BGR))

        status = f"Histogram saved: {save_path}"
        return [ColorImage(value=img), String(value=save_path), String(value=status)]
class DeconvolutionNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, 
                         parameter_template=[
                             ("Input Image", GrayScaleImage),
                             ("Batch Size", Int),
                             ("Min StdDev", Float)  # Minimum std dev to process
                         ],
                         result_template=[
                             ("Deconvolved Image", GrayScaleImage),
                             ("Status", String)
                         ])
        
        self.name = "DeconvolutionNode"
        self.help_text = (
            "Applies the LUCYD deconvolution model to enhance microscopy images.\n\n"
            "References:\n"
            "- Code: https://github.com/ctom2/lucyd-deconvolution\n"
            "- Paper: https://link.springer.com/chapter/10.1007/978-3-031-43993-3_63\n"
        )
        
        # Internal attributes
        self.model_name = 'lucyd-edof-plankton_231204.pth'
        # Zenodo record URL - update with your actual Zenodo record
        self.zenodo_url = "https://zenodo.org/records/18699076/files/lucyd-edof-plankton_231204.pth?download=1"
        self.model = None
        self.device = None
        
        # Set default values
        self.default_values[1] = Int(value=4)
        self.default_values[2] = Float(value=2.0)
        
        # Set min/max values
        self.min_values[1] = Int(value=1)
        self.max_values[1] = Int(value=32)
        self.min_values[2] = Float(value=0.0)
        self.max_values[2] = Float(value=100.0)

    def load_model(self):
        """Load the LUCYD model with automatic Zenodo download and caching (called once on first use)"""
        if self.model is not None:
            return True  # Already loaded
        
        import torch
        import os
        
        try:
            from .lucyd import LUCYD
        except ImportError:
            print("ERROR: lucyd package not found. Please install it.")
            return False
        
        try:
            from .model_utils import load_lucyd_model_with_cache
        except ImportError:
            print("ERROR: model_utils module not found.")
            return False
        
        print("Loading LUCYD deconvolution model...")
        
        # Try to load with automatic Zenodo download and caching
        try:
            model_path = load_lucyd_model_with_cache(self.zenodo_url, self.model_name)
            print(f"Using model at: {model_path}")
        except RuntimeError as e:
            print(f"ERROR: {e}")
            print(f"\nTo manually download the model:")
            print(f"1. Visit your Zenodo record at: {self.zenodo_url}")
            print(f"2. Download {self.model_name}")
            print(f"3. Place it in: diplo_lib/core/models/")
            return False
        
        # Initialize model
        self.model = LUCYD(num_res=1)
        
        # Check if CUDA is available
        if torch.cuda.is_available():
            self.device = torch.device('cuda')
            print("CUDA is available, using GPU.")
            if torch.cuda.device_count() > 1:
                print(f"Using {torch.cuda.device_count()} GPUs.")
        else:
            # Check for MPS (Apple Silicon)
            if torch.backends.mps.is_available():
                self.device = torch.device('mps')
                print("Using MPS (Apple Silicon)")
            else:
                self.device = torch.device('cpu')
                print("Warning! Using CPU (slower).")
        
        # Load weights
        self.model.load_state_dict(torch.load(model_path, map_location=self.device))
        
        # Use DataParallel if multiple GPUs available
        if torch.cuda.is_available() and torch.cuda.device_count() > 1:
            self.model = torch.nn.DataParallel(self.model)
        
        self.model.to(self.device)
        self.model.eval()
        
        print("Model loaded successfully!")
        return True

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None:
            return [GrayScaleImage(value=None), String(value="Error: Missing input image")]
        
        img = inputs[0].value
        batch_size = inputs[1].value
        min_stddev = inputs[2].value
        
        if img is None:
            return [GrayScaleImage(value=None), String(value="Error: Invalid input image")]
        
        # Load model on first use
        if self.model is None:
            if not self.load_model():
                return [GrayScaleImage(value=None), String(value="Error: Failed to load model")]
        
        try:
            import torch
            
            # Check image statistics
            mean = np.mean(img)
            stddev = np.std(img)
            
            print(f"Image stats - Mean: {mean:.2f}, StdDev: {stddev:.2f}")
            
            if stddev < min_stddev:
                status = f"Skipped: StdDev {stddev:.2f} < threshold {min_stddev}"
                print(status)
                return [GrayScaleImage(value=img), String(value=status)]
            
            # Prepare image for deconvolution
            x = img / 255.0
            x = x.astype(np.float32)  # Add this line - convert to float32 for MPS compatibility
            x_t = torch.from_numpy(x).to(self.device)
            x_t = x_t.unsqueeze(0).unsqueeze(0)  # Add batch and channel dimensions
            
            # Perform deconvolution
            print("Running deconvolution...")
            with torch.no_grad():
                y_hat, _, _ = self.model(x_t.float())  # .float() ensures float32
            
            # Convert back to numpy
            deconv = y_hat.detach().cpu().numpy()[0, 0]
            deconv = deconv * 255.0
            deconv = np.clip(deconv, 0, 255).astype(np.uint8)
            
            status = f"Deconvolved successfully (StdDev: {stddev:.2f})"
            print(status)
            
            return [GrayScaleImage(value=deconv), String(value=status)]
            
        except Exception as e:
            import traceback
            error_msg = f"Error during deconvolution: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return [GrayScaleImage(value=None), String(value=error_msg)]

class PlotClassificationHistogramNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(
            graph,
            parameter_template=[
                ("Crops Directory", String),
                ("Bins", Int),
                ("Min Area (0=auto)", Int),
                ("Max Area (0=auto)", Int),
                ("Output Dir", String),
                ("Filename Prefix", String),
            ],
            result_template=[
                ("Histogram Image", ColorImage),
                ("Saved Path", String),
                ("Status", String),
            ]
        )
        self.name = "PlotClassificationHistogramNode"

        # Use WORKFLOW_DIR for default paths
        workflow_dir = os.environ.get("WORKFLOW_DIR", ".")
        
        self.default_values[0] = String(value=str(Path(workflow_dir) / "contour_crops"))  # UPDATED
        self.default_values[1] = Int(value=20)
        self.default_values[2] = Int(value=0)
        self.default_values[3] = Int(value=0)
        self.default_values[4] = String(value=str(Path(workflow_dir) / "class_histograms"))  # UPDATED
        self.default_values[5] = String(value="class_hist")

        self.min_values[1] = Int(value=1)
        self.max_values[1] = Int(value=200)

        self.min_values[2] = Int(value=0)
        self.max_values[2] = Int(value=10_000_000)

        self.min_values[3] = Int(value=0)
        self.max_values[3] = Int(value=10_000_000)

    @override
    def compute_function(self, inputs: list):
        crop_dir = inputs[0].value if inputs[0] else "./contour_crops"
        bins = max(1, int(inputs[1].value))
        
        # Handle backward compatibility: old workflows had AxisChoice at position 2
        # If inputs[2] is a string (from AxisChoice), use default values
        try:
            min_area_input = int(inputs[2].value)
        except (ValueError, AttributeError):
            print("Warning: Old workflow format detected, using default min area")
            min_area_input = 0
            
        try:
            max_area_input = int(inputs[3].value)
        except (ValueError, AttributeError):
            print("Warning: Old workflow format detected, using default max area")
            max_area_input = 0
            
        output_dir = inputs[4].value if inputs[4] else "./class_histograms"
        filename_prefix = inputs[5].value if inputs[5] else "class_hist"

        # Load metadata
        metadata_path = os.path.join(crop_dir, "crops_metadata.json")
        if not os.path.exists(metadata_path):
            return [ColorImage(value=None), String(value=""), String(value=f"Error: {metadata_path} not found")]

        try:
            with open(metadata_path, "r") as f:
                crops_metadata = json.load(f)
        except Exception as e:
            return [ColorImage(value=None), String(value=""), String(value=f"Error loading metadata: {e}")]

        # Collect areas by class
        class_areas: dict[str, list[float]] = {}
        all_areas = []

        for item in crops_metadata:
            area = item.get("area")
            if area is None:
                continue
            
            all_areas.append(area)
            
            cls = item.get("classification")
            if cls:
                label = cls.get("prediction", "Unknown")
            else:
                label = "Unclassified"
            
            class_areas.setdefault(label, []).append(float(area))

        if not all_areas:
            empty = np.zeros((300, 400, 3), dtype=np.uint8)
            return [ColorImage(value=empty), String(value=""), String(value="No data found")]

        # Auto-detect min/max if not specified
        min_area = min_area_input if min_area_input > 0 else min(all_areas)
        max_area = max_area_input if max_area_input > 0 else max(all_areas)

        # Filter areas by range for each class
        filtered_class_areas = {}
        total_filtered = 0
        for label, areas in class_areas.items():
            filtered = [a for a in areas if min_area <= a <= max_area]
            if filtered:
                filtered_class_areas[label] = filtered
                total_filtered += len(filtered)

        if not filtered_class_areas:
            empty = np.zeros((300, 400, 3), dtype=np.uint8)
            return [ColorImage(value=empty), String(value=""), String(value="No contours in area range")]

        # Create histogram
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7, 4), dpi=100)

        # Create bins
        edges = np.linspace(min_area, max_area, bins + 1)
        bin_width = edges[1] - edges[0]
        bin_lefts = edges[:-1]

        # Stack histograms by class
        bottoms = np.zeros(bins)
        for label, areas in sorted(filtered_class_areas.items()):
            hist, _ = np.histogram(areas, bins=edges)
            ax.bar(bin_lefts, hist, width=bin_width, bottom=bottoms, align="edge", 
                label=label, edgecolor="black", linewidth=0.5)
            bottoms = bottoms + hist

        ax.set_xlabel("Contour Area (px)")
        ax.set_ylabel("Count")
        ax.set_title(f"Classification Histogram by Contour Area (n={total_filtered})")
        ax.legend(fontsize=8, loc="upper right")

        fig.tight_layout()

        # Convert to numpy image
        fig.canvas.draw()
        w, h = fig.canvas.get_width_height()
        buf = fig.canvas.buffer_rgba()
        img = np.frombuffer(buf, dtype=np.uint8).reshape(h, w, 4)[:, :, :3]
        plt.close(fig)

        # Save to disk
        os.makedirs(output_dir, exist_ok=True)
        filename = f"{filename_prefix}_bins{bins}_min{int(min_area)}_max{int(max_area)}.png"
        save_path = os.path.join(output_dir, filename)
        cv.imwrite(save_path, cv.cvtColor(img, cv.COLOR_RGB2BGR))

        status = f"Histogram saved: {save_path}"
        return [ColorImage(value=img), String(value=save_path), String(value=status)]
    


def regionprops_to_zooprocess(prop):
    """Calculate zooprocess morphometric features from a skimage regionprops object.

    Adapted from morphocut. Keys use EcoTaxa's ``object_*`` feature names (written
    verbatim as columns by the EcoTaxa export), including the bounding box
    (``bx``/``by``/``width``/``height``) used for detection matching.
    """
    return {
        # width of the smallest rectangle enclosing the object
        "width": prop.bbox[3] - prop.bbox[1],
        # height of the smallest rectangle enclosing the object
        "height": prop.bbox[2] - prop.bbox[0],
        # X coordinates of the top left point of the smallest rectangle enclosing the object
        "bx": prop.bbox[1],
        # Y coordinates of the top left point of the smallest rectangle enclosing the object
        "by": prop.bbox[0],
        # circularity : (4∗π ∗Area)/Perim^2 a value of 1 indicates a perfect circle
        "circ.": (4 * np.pi * prop.filled_area) / prop.perimeter ** 2 if prop.perimeter > 0 else 0,
        # Surface area of the object excluding holes, in square pixels
        "area_exc": prop.area,
        # Surface area of the object in square pixels
        "area_rprops": prop.filled_area,
        # Percentage of object's surface area that is comprised of holes
        "%area": 1 - (prop.area / prop.filled_area) if prop.filled_area > 0 else 0,
        # Primary axis of the best fitting ellipse for the object
        "major": prop.major_axis_length,
        # Secondary axis of the best fitting ellipse for the object
        "minor": prop.minor_axis_length,
        # Y position of the center of gravity of the object
        "centroid_y": prop.centroid[0],
        # X position of the center of gravity of the object
        "centroid_x": prop.centroid[1],
        # The area of the smallest polygon within which all points in the object fit
        "convex_area": prop.convex_area,
        # Minimum grey value within the object (0 = black)
        "min_intensity": prop.intensity_min,
        # Maximum grey value within the object (255 = white)
        "max_intensity": prop.intensity_max,
        # Average grey value within the object
        "mean_intensity": prop.intensity_mean,
        # Integrated density
        "intden": prop.filled_area * prop.mean_intensity,
        # The length of the outside boundary of the object
        "perim.": prop.perimeter,
        # major/minor
        "elongation": np.divide(prop.major_axis_length, prop.minor_axis_length) if prop.minor_axis_length > 0 else 0,
        # max-min
        "range": prop.max_intensity - prop.min_intensity,
        # perim/area_exc
        "perimareaexc": prop.perimeter / prop.area if prop.area > 0 else 0,
        # perim/major
        "perimmajor": prop.perimeter / prop.major_axis_length if prop.major_axis_length > 0 else 0,
        # (4 ∗ π ∗ Area_exc)/perim^2
        "circex": np.divide(4 * np.pi * prop.area, prop.perimeter ** 2) if prop.perimeter > 0 else 0,
        # Angle between the primary axis and a line parallel to the x-axis of the image
        "angle": prop.orientation / np.pi * 180 + 90,
        "bounding_box_area": prop.bbox_area,
        "eccentricity": prop.eccentricity,
        "equivalent_diameter": prop.equivalent_diameter,
        "euler_number": prop.euler_number,
        "extent": prop.extent,
        "local_centroid_col": prop.local_centroid[1],
        "local_centroid_row": prop.local_centroid[0],
        "solidity": prop.solidity,
    }


class CalculateRegionPropsNode(Node):
    def __init__(self, graph: Graph):
        super().__init__(graph, 
                         parameter_template=[
                             ("Input Image", GrayScaleImage),
                             ("Contours", Contours),
                             ("Min Area", Int),
                             ("Output CSV", String)
                         ],
                         result_template=[
                             ("Annotated Image", ColorImage),
                             ("Properties Count", Int),
                             ("CSV Path", String),
                             ("Status", String)
                         ])
        
        self.name = "CalculateRegionPropsNode"
        
        # Use WORKFLOW_DIR for default output
        workflow_dir = os.environ.get("WORKFLOW_DIR", ".")
        
        # Set default values
        self.default_values[2] = Int(value=100)
        self.default_values[3] = String(value=str(Path(workflow_dir) / "region_props.csv"))  # UPDATED
        
        # Set min/max values
        self.min_values[2] = Int(value=0)
        self.max_values[2] = Int(value=10000)

    def regionprop2zooprocess(self, prop):
        return regionprops_to_zooprocess(prop)

    @override
    def compute_function(self, inputs: list):
        if inputs[0] is None or inputs[1] is None:
            return [ColorImage(value=None), Int(value=0), String(value=""),
                    String(value="Error: Missing input image or contours")]
        
        img = inputs[0].value
        contours = inputs[1].value
        min_area = inputs[2].value
        output_csv = inputs[3].value
        
        if img is None or not contours:
            return [ColorImage(value=None), Int(value=0), String(value=""), 
                    String(value="Error: Invalid input data")]
        

        
        # Convert grayscale to color for visualization
        if len(img.shape) == 2:
            annotated_img = cv.cvtColor(img, cv.COLOR_GRAY2BGR)
        else:
            annotated_img = img.copy()
        
        # Prepare CSV data
        all_props_data = []
        properties_count = 0
        
        # Get CSV headers from the first valid contour
        csv_headers = None
        
        for i, contour in enumerate(contours):
            area = cv.contourArea(contour)
            
            if area < min_area:
                continue
            
            # Create a mask for this contour
            mask = np.zeros(img.shape[:2], dtype=np.uint8)
            cv.drawContours(mask, [contour], -1, 255, thickness=cv.FILLED)
            
            # Label the mask
            labeled_mask = measure.label(mask)
            
            # Calculate region properties
            props = measure.regionprops(labeled_mask, intensity_image=img)
            
            if len(props) == 0:
                continue
            
            # Get properties for the main region
            prop = props[0]
            region_data = self.regionprop2zooprocess(prop)
            
            # Add contour index and area
            region_data_row = {
                "contour_id": i,
                "contour_area": area,
                **region_data
            }
            
            # Set headers from first valid contour
            if csv_headers is None:
                csv_headers = list(region_data_row.keys())
            
            all_props_data.append(region_data_row)
            properties_count += 1
            
            # Draw contour and label on annotated image
            cv.drawContours(annotated_img, [contour], -1, (0, 255, 0), 2)
            
            # Get bounding box for label placement
            x, y, w, h = cv.boundingRect(contour)
            label = f"#{i}"
            cv.putText(annotated_img, label, (x, y - 5), 
                      cv.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        # Save to CSV
        if all_props_data:
            import csv
            
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(output_csv) if os.path.dirname(output_csv) else ".", exist_ok=True)
            
            with open(output_csv, 'w', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=csv_headers)
                writer.writeheader()
                writer.writerows(all_props_data)
            
            status = f"Calculated {properties_count} region properties, saved to {output_csv}"
        else:
            status = f"No contours met the minimum area threshold ({min_area})"
        
        print(status)
        
        return [ColorImage(value=annotated_img), Int(value=properties_count),
                String(value=output_csv), String(value=status)]


class EcoTaxaExportNode(Node):
    """Designated output node: write detections as an EcoTaxa archive.

    Takes a source image and its contours (optionally with per-contour
    predictions), crops each object, computes all zooprocess morphometrics, and
    writes a convention-compliant EcoTaxa export (images + ecotaxa_*.tsv). This is
    the stage-interchange format the benchmark and the classification stage
    consume. Optionally uploads the archive to EcoTaxa via upload_to_ecotaxa.py.
    """

    def __init__(self, graph: Graph):
        super().__init__(graph,
                         parameter_template=[
                             ("Input Image", GrayScaleImage),
                             ("Contours", Contours),
                             ("Predictions", Labels),
                             ("Output Dir", String),
                             ("Source Frame", String),
                             ("Min Area", Int),
                             ("Padding", Int),
                             ("Upload", Int),
                             ("Upload Config", String),
                         ],
                         result_template=[
                             ("Archive Dir", String),
                             ("Object Count", Int),
                             ("Status", String),
                         ])

        self.name = "EcoTaxaExportNode"
        self.help_text = (
            "Writes detected objects as an EcoTaxa archive (images + ecotaxa_*.tsv).\n"
            "Predictions (optional, aligned to contours) go in the object_prediction\n"
            "column; object_annotation_category is left for validated ground truth.\n"
            "Set Upload=1 with an Upload Config path to push it to EcoTaxa."
        )

        workflow_dir = os.environ.get("WORKFLOW_DIR", ".")
        self.default_values[3] = String(value=str(Path(workflow_dir) / "ecotaxa_export"))
        self.default_values[4] = String(value="")
        self.default_values[5] = Int(value=100)
        self.default_values[6] = Int(value=5)
        self.default_values[7] = Int(value=0)
        self.default_values[8] = String(value="")

        self.min_values[5] = Int(value=0)
        self.max_values[5] = Int(value=10000)
        self.min_values[6] = Int(value=0)
        self.max_values[6] = Int(value=100)
        self.min_values[7] = Int(value=0)
        self.max_values[7] = Int(value=1)

    def _upload(self, archive_dir: str, config_path: str) -> str:
        """Zip the archive and hand it to upload_to_ecotaxa.py (best effort)."""
        import subprocess
        import sys
        import shutil

        if not config_path:
            return "upload skipped: no Upload Config path set"
        config = Path(config_path)
        if not config.exists():
            return f"upload skipped: config not found at {config_path}"
        script = Path(__file__).resolve().parents[2] / "upload_to_ecotaxa.py"
        if not script.exists():
            return "upload skipped: upload_to_ecotaxa.py not found"

        archive = Path(archive_dir)
        zip_path = shutil.make_archive(str(archive.parent / archive.name), "zip", root_dir=str(archive))
        try:
            proc = subprocess.run(
                [sys.executable, str(script), zip_path, "--config", str(config)],
                capture_output=True, text=True, timeout=600,
            )
            if proc.returncode == 0:
                return f"uploaded {zip_path} to EcoTaxa"
            return f"upload failed (exit {proc.returncode}): {proc.stderr.strip()[:200]}"
        except Exception as e:  # network/tooling failures shouldn't crash the workflow
            return f"upload error: {e}"

    @override
    def compute_function(self, inputs: list):
        from ..eval.ecotaxa import EcoTaxaWriteRecord, write_ecotaxa_export

        if inputs[0] is None or inputs[1] is None:
            return [String(value=""), Int(value=0), String(value="Error: Missing image or contours")]

        img = inputs[0].value
        contours = inputs[1].value
        if img is None or not contours:
            return [String(value=""), Int(value=0), String(value="Error: Invalid image or contours")]

        labels = inputs[2].value if inputs[2] is not None else None
        output_dir = inputs[3].value
        source_frame = inputs[4].value if inputs[4] is not None else ""
        min_area = inputs[5].value
        padding = inputs[6].value
        upload = inputs[7].value
        upload_config = inputs[8].value if inputs[8] is not None else ""

        frame_stem = Path(source_frame).stem if source_frame else "frame"

        records = []
        for i, contour in enumerate(contours):
            area = cv.contourArea(contour)
            if area < min_area:
                continue

            x, y, w, h = cv.boundingRect(contour)
            px = max(0, x - padding)
            py = max(0, y - padding)
            pw = min(img.shape[1] - px, w + 2 * padding)
            ph = min(img.shape[0] - py, h + 2 * padding)
            crop = img[py:py + ph, px:px + pw]

            # Full zooprocess morphometrics (bbox in full-frame coords for detection scoring).
            mask = np.zeros(img.shape[:2], dtype=np.uint8)
            cv.drawContours(mask, [contour], -1, 255, thickness=cv.FILLED)
            props = measure.regionprops(measure.label(mask), intensity_image=img)
            features = regionprops_to_zooprocess(props[0]) if props else {}
            features["contour_area"] = float(area)

            prediction = labels[i] if (labels is not None and i < len(labels)) else None

            records.append(EcoTaxaWriteRecord(
                object_id=f"{frame_stem}_{i}",
                image=crop,
                prediction=prediction,
                status="predicted" if prediction else "",
                sample_id=source_frame,
                features=features,
            ))

        if not records:
            return [String(value=output_dir), Int(value=0),
                    String(value=f"No contours met min area {min_area}")]

        write_ecotaxa_export(records, output_dir)
        status = f"Wrote {len(records)} objects to EcoTaxa export at {output_dir}"
        if upload:
            status += " | " + self._upload(output_dir, upload_config)

        return [String(value=output_dir), Int(value=len(records)), String(value=status)]