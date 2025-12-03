"""Devito 2D Seismic Forward Modeling Adapter

This module provides adapters for the Devito library to perform 2D acoustic
wave equation forward modeling using Finite-Difference Time-Domain (FDTD) method.

Key Features:
- 2D acoustic wave equation FDTD solver
- PML (Perfectly Matched Layer) absorbing boundary conditions
- CPU-only implementation (no GPU acceleration)
- Optimized for models < 500x500 to control computational cost

Limitations:
- Only 2D modeling (no 3D support)
- Acoustic approximation only (no elastic waves)
- CPU computation (may be slow for large models)

Dependencies:
- devito >= 4.8.0 (installed via Docker or pip)
- numpy
- matplotlib

Example:
    >>> from react_agent.external.devito import acoustic_forward_2d
    >>> result = acoustic_forward_2d(
    ...     velocity_model=...,
    ...     source_position=(250, 50),
    ...     receiver_positions=[(x, 50) for x in range(0, 500, 10)],
    ...     time_range=(0, 2.0),
    ...     dt=0.001
    ... )

Reference:
- Devito: https://www.devitoproject.org/
- Louboutin et al. (2019). "Devito: An embedded DSL for finite differences."
  Geoscientific Model Development.
"""

from .acoustic_solver import (
    acoustic_forward_2d,
    WavefieldSnapshot,
    SeismicRecord,
    check_cfl_stability,
    ricker_wavelet
)

__all__ = [
    'acoustic_forward_2d',
    'WavefieldSnapshot',
    'SeismicRecord',
    'check_cfl_stability',
    'ricker_wavelet'
]
