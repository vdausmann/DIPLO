"""Model download utilities for DIPLO.

Handles downloading and caching models from external sources:
- Hugging Face Hub for ViT classification
- Zenodo for LUCYD deconvolution
"""

import os
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional
import hashlib


def get_model_cache_dir() -> Path:
    """Get the model cache directory, creating it if needed."""
    cache_dir = Path.home() / ".cache" / "diplo" / "models"
    cache_dir.mkdir(parents=True, exist_ok=True)
    return cache_dir


def download_zenodo_model(
    zenodo_url: str,
    filename: str,
    expected_hash: Optional[str] = None,
    force_redownload: bool = False
) -> Path:
    """
    Download a model from Zenodo with caching and optional hash verification.
    
    Args:
        zenodo_url: Direct download URL from Zenodo
        filename: Name to save as (e.g., 'lucyd-edof-plankton.pth')
        expected_hash: Optional SHA256 hash for verification
        force_redownload: Force re-download even if cached
    
    Returns:
        Path to cached model file
    
    Raises:
        RuntimeError: If download fails or hash doesn't match
    """
    cache_dir = get_model_cache_dir()
    model_path = cache_dir / filename
    
    # Return cached file if it exists and not forcing redownload
    if model_path.exists() and not force_redownload:
        print(f"Using cached model: {model_path}")
        return model_path
    
    print(f"Downloading model from Zenodo: {zenodo_url}")
    try:
        urllib.request.urlretrieve(zenodo_url, model_path)
        print(f"Downloaded to: {model_path}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Failed to download model from Zenodo: {e}")
    
    # Verify hash if provided
    if expected_hash:
        print("Verifying model hash...")
        computed_hash = compute_file_hash(model_path)
        if computed_hash != expected_hash:
            model_path.unlink()  # Remove corrupted file
            raise RuntimeError(
                f"Model hash mismatch. Expected {expected_hash}, got {computed_hash}"
            )
        print("Hash verified!")
    
    return model_path


def compute_file_hash(file_path: Path, algorithm: str = "sha256") -> str:
    """Compute hash of a file."""
    hash_obj = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_obj.update(chunk)
    return hash_obj.hexdigest()


def load_lucyd_model_with_cache(
    zenodo_url: str,
    model_filename: str = "lucyd-edof-plankton_231204.pth",
    expected_hash: Optional[str] = None
) -> Path:
    """
    Load LUCYD model with automatic caching from Zenodo.
    Falls back to local file if network unavailable.
    
    Args:
        zenodo_url: Direct download URL from Zenodo record
        model_filename: Filename to cache as
        expected_hash: Optional SHA256 hash for verification
    
    Returns:
        Path to model file
    """
    # First, check if model exists locally in project
    current_dir = Path(__file__).parent.parent / "core" / "models"
    local_model = current_dir / model_filename
    
    if local_model.exists():
        print(f"Using local model: {local_model}")
        return local_model
    
    # Try to download and cache
    try:
        return download_zenodo_model(zenodo_url, model_filename, expected_hash)
    except RuntimeError as e:
        print(f"Warning: {e}")
        print("Falling back to local model (if it exists)...")
        if local_model.exists():
            return local_model
        raise RuntimeError(
            f"Model not found locally and could not download from Zenodo. "
            f"Please download manually from {zenodo_url}"
        )
