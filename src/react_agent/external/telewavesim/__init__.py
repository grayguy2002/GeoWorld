"""Telewavesim Reflectivity Method Adapter

This module provides adapters for the telewavesim library to perform 1D reflectivity
method forward modeling for layered elastic media.

Key Features:
- 1D reflectivity method (exact solution)
- Full elastic wave propagation (P-wave, S-wave)
- Multiple reflections support
- Transmission/reflection coefficients calculation

Limitations:
- Only 1D layered models (horizontal layers)
- Computationally expensive for high frequencies
- CPU-only (no acceleration)

Dependencies:
- telewavesim
- numpy
- scipy

Physical Principles:
- Reflectivity method (Fuchs & Müller, 1971)
- Elastic wave equation in layered media
- Full wave propagation (P, S, multiples)

Typical Use Cases:
- Synthetic seismogram generation for layered models
- P/S wave separation analysis
- Multiple reflection analysis
- Elastic medium modeling

Example:
    >>> from react_agent.external.telewavesim import reflectivity_1d
    >>> result = reflectivity_1d(
    ...     velocity_model=...,
    ...     density_model=...,
    ...     source_wavelet=...,
    ...     receiver_offset=1000.0
    ... )
    >>> p_wave = result['p_component']
    >>> s_wave = result['s_component']

Reference:
- telewavesim: https://github.com/paudetseis/Telewavesim
- Fuchs & Müller (1971). "Computation of synthetic seismograms with the reflectivity
  method and comparison with observations." Geophysical Journal International.
"""

__all__ = []

# Note: Actual implementations will be added in subsequent commits
