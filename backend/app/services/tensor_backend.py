"""
Thin tensor backend with automatic GPU/CPU selection for the cascade model.

If PyTorch + CUDA are available, the cascade forward pass runs on the GPU; otherwise it falls
back to a vectorized NumPy path. Only the reported `device` changes.
"""
import numpy as np

from app.config import Config
from app.utils.logger import get_logger

logger = get_logger(__name__)

_torch = None
_device = "cpu"
_resolved = False


def _resolve(preference: str = "auto") -> str:
    global _torch, _device, _resolved
    if _resolved:
        return _device
    pref = (preference or "auto").lower()
    if pref == "cpu":
        _device, _resolved = "cpu", True
        logger.info("Cascade backend: CPU (forced)")
        return _device
    try:
        import torch  # type: ignore
        _torch = torch
        if torch.cuda.is_available():
            _device = "cuda"
            logger.info(f"Cascade backend: CUDA ({torch.cuda.get_device_name(0)})")
        else:
            if pref == "cuda":
                raise RuntimeError("ORB_DEVICE=cuda but no CUDA device is available")
            _device = "cpu"
            logger.info("Cascade backend: CPU (torch present, no CUDA)")
    except ImportError:
        if pref == "cuda":
            raise RuntimeError("ORB_DEVICE=cuda but PyTorch is not installed")
        _torch, _device = None, "cpu"
        logger.info("Cascade backend: NumPy CPU (torch not installed)")
    _resolved = True
    return _device


def active_device(config: type = Config) -> str:
    return _resolve(config.ORB_DEVICE)


def proximity_weighted_density(densities: list[float], distances: list[float],
                               decay: float = 6.0) -> float:
    """
    Core cascade primitive: sum of wall densities weighted by closeness to price.
    A dense wall right next to price contributes far more 'loaded pressure' than a
    far one. weight = exp(-decay * distance_fraction). GPU via torch, else NumPy.
    """
    device = active_device()
    if _torch is not None:
        d = _torch.tensor(densities, dtype=_torch.float32, device=device)
        x = _torch.tensor(distances, dtype=_torch.float32, device=device)
        w = _torch.exp(-decay * x.abs())
        return float((d * w).sum().item())
    d = np.asarray(densities, dtype=np.float64)
    x = np.asarray(distances, dtype=np.float64)
    w = np.exp(-decay * np.abs(x))
    return float((d * w).sum())


def sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))
