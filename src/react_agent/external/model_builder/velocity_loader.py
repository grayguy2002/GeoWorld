"""Velocity Model Loader and Generator

This module provides utilities for loading and generating velocity models from
various sources.

Features:
- Load from JSON files
- Load from numpy arrays
- Create standard layered models
- Create gradient velocity models
- Access standard geophysical model library

Standard Models:
- Simple layered models (2-layer, 3-layer, etc.)
- Gradient models (linear, exponential)
- Homogeneous models

Example:
    >>> model = load_velocity_model(source='file', filepath='model.json')
    >>> model = create_layered_model(layers=[(2000, 100), (3000, 200)])
    >>> model = create_gradient_model(v0=2000, gradient=0.5, nz=100, nx=100)
"""

from __future__ import annotations

import numpy as np
import json
from pathlib import Path
from typing import Dict, Any, List, Tuple, Union, Optional
import warnings


def load_velocity_model(
    source: str,
    **kwargs
) -> Dict[str, Any]:
    """Load velocity model from various sources

    Args:
        source: Source type. Options:
            - 'file': Load from JSON file (requires filepath)
            - 'array': Load from numpy array (requires array)
            - 'layered': Create layered model (requires layers)
            - 'gradient': Create gradient model (requires parameters)
            - 'standard': Load from standard model library (requires name)
        **kwargs: Source-specific parameters

    Returns:
        Dictionary containing:
            - 'status': 'success' or 'error'
            - 'velocity': Velocity array (m/s)
            - 'nx', 'nz': Model dimensions
            - 'dx', 'dz': Grid spacing (m)
            - 'metadata': Model metadata
    """
    try:
        if source == 'file':
            return _load_from_file(**kwargs)
        elif source == 'array':
            return _load_from_array(**kwargs)
        elif source == 'layered':
            return create_layered_model(**kwargs)
        elif source == 'gradient':
            return create_gradient_model(**kwargs)
        elif source == 'standard':
            return get_standard_model(**kwargs)
        else:
            return {
                'status': 'error',
                'error': f"Unknown source: {source}. Use 'file', 'array', 'layered', 'gradient', or 'standard'",
                'error_type': 'ValueError'
            }

    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__
        }


def _load_from_file(filepath: str) -> Dict[str, Any]:
    """Load velocity model from JSON file

    JSON format:
    {
        "velocity": [[v11, v12, ...], [v21, v22, ...], ...],
        "nx": 100,
        "nz": 100,
        "dx": 10.0,
        "dz": 10.0,
        "metadata": {...}
    }

    Args:
        filepath: Path to JSON file

    Returns:
        Velocity model dictionary
    """
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {filepath}")

    if path.suffix.lower() != '.json':
        raise ValueError(f"Only JSON files are supported, got: {path.suffix}")

    with open(path, 'r') as f:
        data = json.load(f)

    # Validate required fields
    if 'velocity' not in data:
        raise KeyError("JSON file must contain 'velocity' field")

    velocity = np.array(data['velocity'], dtype=np.float32)

    # Extract or infer dimensions
    nz, nx = velocity.shape
    dx = data.get('dx', 10.0)
    dz = data.get('dz', 10.0)

    return {
        'status': 'success',
        'velocity': velocity,
        'nx': nx,
        'nz': nz,
        'dx': dx,
        'dz': dz,
        'metadata': {
            'source': 'file',
            'filepath': str(path),
            **data.get('metadata', {})
        }
    }


def _load_from_array(
    array: np.ndarray,
    dx: float = 10.0,
    dz: float = 10.0,
    **metadata
) -> Dict[str, Any]:
    """Load velocity model from numpy array

    Args:
        array: Velocity array (nz, nx) in m/s
        dx: Grid spacing in x direction (m)
        dz: Grid spacing in z direction (m)
        **metadata: Additional metadata

    Returns:
        Velocity model dictionary
    """
    velocity = np.asarray(array, dtype=np.float32)

    if velocity.ndim != 2:
        raise ValueError(f"Velocity array must be 2D, got shape: {velocity.shape}")

    if np.any(velocity <= 0):
        raise ValueError("All velocity values must be positive")

    nz, nx = velocity.shape

    return {
        'status': 'success',
        'velocity': velocity,
        'nx': nx,
        'nz': nz,
        'dx': dx,
        'dz': dz,
        'metadata': {
            'source': 'array',
            **metadata
        }
    }


def create_layered_model(
    layers: List[Tuple[float, float]],
    nx: int = 100,
    dx: float = 10.0,
    dz: float = 10.0
) -> Dict[str, Any]:
    """Create a layered velocity model

    Args:
        layers: List of (velocity, thickness) tuples
            - velocity in m/s
            - thickness in m
        nx: Number of grid points in x direction
        dx: Grid spacing in x direction (m)
        dz: Grid spacing in z direction (m)

    Returns:
        Velocity model dictionary

    Example:
        >>> model = create_layered_model(
        ...     layers=[(2000, 100), (3000, 200), (4000, 300)],
        ...     nx=100
        ... )
    """
    if len(layers) < 1:
        raise ValueError("At least one layer is required")

    # Calculate total depth and nz
    total_depth = sum(thickness for _, thickness in layers)
    nz = int(np.ceil(total_depth / dz))

    # Create velocity model
    velocity = np.zeros((nz, nx), dtype=np.float32)

    z_idx = 0
    for v, thickness in layers:
        if v <= 0:
            raise ValueError(f"Velocity must be positive, got: {v}")
        if thickness <= 0:
            raise ValueError(f"Thickness must be positive, got: {thickness}")

        # Number of grid points for this layer
        nz_layer = int(np.round(thickness / dz))

        # Fill layer with velocity
        z_end = min(z_idx + nz_layer, nz)
        velocity[z_idx:z_end, :] = v

        z_idx = z_end
        if z_idx >= nz:
            break

    # If there's remaining space, fill with last layer velocity
    if z_idx < nz:
        velocity[z_idx:, :] = layers[-1][0]

    return {
        'status': 'success',
        'velocity': velocity,
        'nx': nx,
        'nz': nz,
        'dx': dx,
        'dz': dz,
        'metadata': {
            'source': 'layered',
            'n_layers': len(layers),
            'layers': [{'velocity': v, 'thickness': t} for v, t in layers],
            'total_depth': total_depth
        }
    }


def create_gradient_model(
    v0: float,
    gradient: float,
    nz: int,
    nx: int,
    dx: float = 10.0,
    dz: float = 10.0,
    gradient_type: str = 'linear'
) -> Dict[str, Any]:
    """Create a gradient velocity model

    Args:
        v0: Initial velocity at surface (m/s)
        gradient: Velocity gradient
            - For 'linear': dv/dz in (m/s)/m
            - For 'exponential': relative increase per meter (1/m)
        nz: Number of grid points in z direction
        nx: Number of grid points in x direction
        dx: Grid spacing in x direction (m)
        dz: Grid spacing in z direction (m)
        gradient_type: 'linear' or 'exponential'

    Returns:
        Velocity model dictionary

    Example:
        >>> # Linear gradient: v(z) = 2000 + 0.5*z
        >>> model = create_gradient_model(v0=2000, gradient=0.5, nz=100, nx=100)
    """
    if v0 <= 0:
        raise ValueError(f"Initial velocity must be positive, got: {v0}")

    if nz <= 0 or nx <= 0:
        raise ValueError(f"Grid dimensions must be positive, got nz={nz}, nx={nx}")

    # Create depth array
    z = np.arange(nz) * dz

    # Compute velocity profile
    if gradient_type == 'linear':
        # v(z) = v0 + gradient * z
        v_profile = v0 + gradient * z

    elif gradient_type == 'exponential':
        # v(z) = v0 * exp(gradient * z)
        v_profile = v0 * np.exp(gradient * z)

    else:
        raise ValueError(f"Unknown gradient_type: {gradient_type}. Use 'linear' or 'exponential'")

    # Check for non-physical velocities
    if np.any(v_profile <= 0):
        warnings.warn(
            f"Gradient model produces non-physical velocities. "
            f"Min velocity: {np.min(v_profile):.1f} m/s"
        )
        v_profile = np.maximum(v_profile, 100.0)  # Enforce minimum 100 m/s

    # Create 2D model by repeating profile
    velocity = np.tile(v_profile[:, np.newaxis], (1, nx)).astype(np.float32)

    return {
        'status': 'success',
        'velocity': velocity,
        'nx': nx,
        'nz': nz,
        'dx': dx,
        'dz': dz,
        'metadata': {
            'source': 'gradient',
            'gradient_type': gradient_type,
            'v0': v0,
            'gradient': gradient,
            'v_min': float(np.min(velocity)),
            'v_max': float(np.max(velocity))
        }
    }


def get_standard_model(name: str) -> Dict[str, Any]:
    """Get a standard velocity model from the library

    Args:
        name: Model name. Options:
            - 'two_layer': Simple two-layer model (2000/3000 m/s)
            - 'three_layer': Three-layer model (2000/3000/4000 m/s)
            - 'gradient_simple': Simple gradient model (2000-4000 m/s)
            - 'homogeneous': Homogeneous model (3000 m/s)

    Returns:
        Velocity model dictionary
    """
    if name == 'two_layer':
        return create_layered_model(
            layers=[(2000, 100), (3000, 400)],
            nx=100,
            dx=10.0,
            dz=10.0
        )

    elif name == 'three_layer':
        return create_layered_model(
            layers=[(2000, 100), (3000, 200), (4000, 300)],
            nx=100,
            dx=10.0,
            dz=10.0
        )

    elif name == 'gradient_simple':
        return create_gradient_model(
            v0=2000,
            gradient=0.5,
            nz=100,
            nx=100,
            dx=10.0,
            dz=10.0,
            gradient_type='linear'
        )

    elif name == 'homogeneous':
        velocity = np.full((100, 100), 3000.0, dtype=np.float32)
        return _load_from_array(
            array=velocity,
            dx=10.0,
            dz=10.0,
            model_name='homogeneous',
            description='Homogeneous 3000 m/s model'
        )

    else:
        return {
            'status': 'error',
            'error': f"Unknown standard model: {name}. Available: 'two_layer', 'three_layer', 'gradient_simple', 'homogeneous'",
            'error_type': 'ValueError'
        }


__all__ = [
    'load_velocity_model',
    'create_layered_model',
    'create_gradient_model',
    'get_standard_model'
]
