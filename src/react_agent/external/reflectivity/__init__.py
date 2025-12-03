"""Reflectivity Method for 1D Layered Media

This module provides 1D reflectivity method for synthetic seismogram generation
in layered media.

Key Features:
- 1D layered earth model (P-wave, S-wave, density)
- Frequency-domain calculation
- Includes multiples and conversions
- Accurate for horizontally layered media

Limitations:
- Only 1D (layered) models
- Normal incidence approximation
- No lateral heterogeneity

Physical Principles:
- Reflection/transmission coefficients
- Propagator matrix method
- Frequency-domain synthesis

Example:
    >>> from react_agent.external.reflectivity import reflectivity_1d
    >>> result = reflectivity_1d(
    ...     layer_model={'vp': [2000, 3000, 4000], 'vs': [...], 'rho': [...]},
    ...     source_depth=0.0,
    ...     receiver_depth=0.0,
    ...     time_samples=1000,
    ...     dt=0.001
    ... )
    >>> seismogram = result['seismogram']

Reference:
- Kennett, B.L.N. (1983). Seismic Wave Propagation in Stratified Media.
- Fuchs, K., & Müller, G. (1971). Computation of synthetic seismograms.
"""

from .reflectivity_solver import (
    reflectivity_1d,
    LayerModel,
    ReflectivityResult
)

__all__ = [
    'reflectivity_1d',
    'LayerModel',
    'ReflectivityResult'
]
