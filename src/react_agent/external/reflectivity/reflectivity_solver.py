"""1D Reflectivity Method for Layered Media

This module implements the 1D reflectivity method for computing synthetic
seismograms in horizontally layered media.

Physical Equation:
    - Reflection coefficient: R = (Z₂ - Z₁) / (Z₂ + Z₁)
    - Transmission coefficient: T = 2Z₂ / (Z₂ + Z₁)
    - Impedance: Z = ρ × vₚ

Where:
    Z = acoustic impedance
    ρ = density
    vₚ = P-wave velocity

Features:
- Normal incidence P-wave propagation
- Includes primary reflections and multiples
- Frequency-domain calculation with IFFT
- Handles arbitrary number of layers

Limitations:
- Only 1D (no lateral heterogeneity)
- Normal incidence approximation
- P-wave only (no S-wave conversions)
- No attenuation (Q-factor)

Reference:
- Kennett, B.L.N. (1983). Seismic Wave Propagation in Stratified Media.
- Sheriff & Geldart (1995). Exploration Seismology (2nd ed).

Example:
    >>> layer_model = LayerModel(
    ...     vp=[2000, 3000, 4000],  # m/s
    ...     vs=[1000, 1500, 2000],  # m/s (not used in P-wave only mode)
    ...     rho=[2000, 2200, 2400],  # kg/m³
    ...     thickness=[100, 200, np.inf]  # m (last layer infinite)
    ... )
    >>> result = reflectivity_1d(
    ...     layer_model=layer_model,
    ...     source_depth=0.0,
    ...     receiver_depth=0.0,
    ...     time_samples=1000,
    ...     dt=0.001
    ... )
"""

from __future__ import annotations

import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Dict, Any, Optional
import warnings


@dataclass
class LayerModel:
    """1D layered earth model

    Attributes:
        vp: P-wave velocities for each layer (m/s)
        vs: S-wave velocities for each layer (m/s) [optional, not used in P-only mode]
        rho: Densities for each layer (kg/m³)
        thickness: Layer thicknesses (m) [last layer should be np.inf or very large]
        n_layers: Number of layers (computed)
    """
    vp: List[float]
    vs: List[float]
    rho: List[float]
    thickness: List[float]

    def __post_init__(self):
        """Validate layer model"""
        n = len(self.vp)
        if not (len(self.vs) == len(self.rho) == len(self.thickness) == n):
            raise ValueError(
                f"All layer properties must have same length. "
                f"Got vp={len(self.vp)}, vs={len(self.vs)}, "
                f"rho={len(self.rho)}, thickness={len(self.thickness)}"
            )

        if n < 2:
            raise ValueError(f"Need at least 2 layers, got {n}")

        # Check for non-positive values
        if any(v <= 0 for v in self.vp):
            raise ValueError("All vp values must be positive")
        if any(v < 0 for v in self.vs):
            raise ValueError("All vs values must be non-negative")
        if any(r <= 0 for r in self.rho):
            raise ValueError("All rho values must be positive")
        if any(t <= 0 for t in self.thickness[:-1]):  # Exclude last layer
            raise ValueError("All layer thicknesses (except last) must be positive")

    @property
    def n_layers(self) -> int:
        return len(self.vp)

    @property
    def impedance(self) -> List[float]:
        """Acoustic impedance Z = ρ × vₚ for each layer"""
        return [rho * vp for rho, vp in zip(self.rho, self.vp)]


@dataclass
class ReflectivityResult:
    """Result from reflectivity calculation

    Attributes:
        seismogram: Synthetic seismogram (time series)
        time_axis: Time axis (s)
        reflectivity_series: Reflection coefficient series (sparse)
        metadata: Computation metadata
    """
    seismogram: np.ndarray
    time_axis: np.ndarray
    reflectivity_series: np.ndarray
    metadata: Dict[str, Any]


def compute_reflection_coefficients(
    impedance: List[float]
) -> np.ndarray:
    """Compute reflection coefficients at each interface

    For normal incidence P-wave:
        R = (Z₂ - Z₁) / (Z₂ + Z₁)

    Args:
        impedance: List of acoustic impedances for each layer

    Returns:
        Array of reflection coefficients at interfaces (n_layers - 1)
    """
    n_layers = len(impedance)
    rc = np.zeros(n_layers - 1)

    for i in range(n_layers - 1):
        z1 = impedance[i]
        z2 = impedance[i + 1]
        rc[i] = (z2 - z1) / (z2 + z1)

    return rc


def compute_two_way_traveltime(
    layer_model: LayerModel,
    source_depth: float,
    receiver_depth: float
) -> Tuple[np.ndarray, np.ndarray]:
    """Compute two-way traveltimes to each interface

    Args:
        layer_model: Layered earth model
        source_depth: Source depth (m)
        receiver_depth: Receiver depth (m)

    Returns:
        Tuple of (interface_times, interface_indices)
    """
    # Simplified: assume source and receiver at same depth (z=0)
    # Two-way traveltime to interface i: TWT = 2 * Σ(thickness / vp)

    n_layers = layer_model.n_layers
    interface_times = []
    interface_depths = []

    cumulative_depth = 0.0
    cumulative_time = 0.0

    for i in range(n_layers - 1):  # Exclude last layer (half-space)
        cumulative_depth += layer_model.thickness[i]
        cumulative_time += 2.0 * layer_model.thickness[i] / layer_model.vp[i]

        interface_times.append(cumulative_time)
        interface_depths.append(cumulative_depth)

    return np.array(interface_times), np.array(interface_depths)


def ricker_wavelet(
    frequencies: np.ndarray,
    f_peak: float
) -> np.ndarray:
    """Ricker wavelet in frequency domain

    Args:
        frequencies: Frequency array (Hz)
        f_peak: Peak frequency (Hz)

    Returns:
        Ricker wavelet spectrum (complex)
    """
    f_norm = frequencies / f_peak
    spectrum = 2.0 * np.sqrt(np.pi) * (f_norm**2) * np.exp(-(f_norm**2))
    return spectrum


def reflectivity_1d(
    layer_model: LayerModel,
    source_depth: float = 0.0,
    receiver_depth: float = 0.0,
    time_samples: int = 1000,
    dt: float = 0.001,
    source_frequency: float = 30.0,
    max_multiples: int = 3
) -> Dict[str, Any]:
    """1D Reflectivity method for synthetic seismogram generation

    Computes synthetic seismogram for a 1D layered earth model using
    the reflectivity method (normal incidence P-wave).

    Args:
        layer_model: LayerModel containing vp, vs, rho, thickness
        source_depth: Source depth (m) [currently fixed at 0]
        receiver_depth: Receiver depth (m) [currently fixed at 0]
        time_samples: Number of time samples
        dt: Time sampling interval (s)
        source_frequency: Source Ricker wavelet peak frequency (Hz)
        max_multiples: Maximum order of multiples to include

    Returns:
        Dictionary containing:
            - 'status': 'success' or 'error'
            - 'seismogram': Synthetic seismogram (1D array)
            - 'time_axis': Time axis (s)
            - 'reflectivity_series': Reflection coefficient series
            - 'metadata': Computation metadata
            - 'warnings': List of warning messages
    """
    try:
        warnings_list = []

        # Validate inputs
        if time_samples < 100:
            return {
                'status': 'error',
                'error': f'time_samples ({time_samples}) must be >= 100',
                'error_type': 'ValueError'
            }

        if dt <= 0 or dt > 0.1:
            return {
                'status': 'error',
                'error': f'dt ({dt}) must be in range (0, 0.1] seconds',
                'error_type': 'ValueError'
            }

        if source_frequency <= 0 or source_frequency > 500:
            return {
                'status': 'error',
                'error': f'source_frequency ({source_frequency}) must be in range (0, 500] Hz',
                'error_type': 'ValueError'
            }

        # Validate layer model
        layer_model.__post_init__()  # Re-run validation

        # Check if model is too large
        if layer_model.n_layers > 100:
            warnings_list.append(
                f"Large number of layers ({layer_model.n_layers}). "
                "Consider simplifying the model."
            )

        # Compute reflection coefficients
        impedance = layer_model.impedance
        rc = compute_reflection_coefficients(impedance)

        # Compute two-way traveltimes
        interface_times, interface_depths = compute_two_way_traveltime(
            layer_model, source_depth, receiver_depth
        )

        # Create reflectivity series (spike series in time)
        time_axis = np.arange(time_samples) * dt
        reflectivity_series = np.zeros(time_samples)

        # Place reflection coefficients at appropriate times
        for i, (t, r) in enumerate(zip(interface_times, rc)):
            if t < time_axis[-1]:
                idx = int(t / dt)
                if 0 <= idx < time_samples:
                    reflectivity_series[idx] += r

                    # Add multiples (simplified: only free-surface multiples)
                    if max_multiples > 0:
                        for mult in range(1, max_multiples + 1):
                            t_mult = t * (2 * mult + 1)  # Multiple traveltime
                            idx_mult = int(t_mult / dt)
                            if 0 <= idx_mult < time_samples:
                                # Multiple amplitude attenuated by R_surface and R_interface
                                amplitude = r * (-1.0)**mult * (r**mult)  # Simplified
                                reflectivity_series[idx_mult] += amplitude

        # Convolve with source wavelet in frequency domain
        # FFT of reflectivity series
        refl_fft = np.fft.rfft(reflectivity_series)

        # Frequency axis
        n_freq = len(refl_fft)
        freq_axis = np.fft.rfftfreq(time_samples, dt)

        # Ricker wavelet in frequency domain
        wavelet_fft = ricker_wavelet(freq_axis, source_frequency)

        # Convolve (multiply in frequency domain)
        seismogram_fft = refl_fft * wavelet_fft

        # IFFT to get seismogram in time domain
        seismogram = np.fft.irfft(seismogram_fft, n=time_samples)

        # Normalize
        if np.max(np.abs(seismogram)) > 0:
            seismogram = seismogram / np.max(np.abs(seismogram))

        # Metadata
        metadata = {
            'n_layers': layer_model.n_layers,
            'n_interfaces': layer_model.n_layers - 1,
            'time_samples': time_samples,
            'dt': dt,
            'duration': time_axis[-1],
            'source_frequency': source_frequency,
            'max_multiples': max_multiples,
            'impedance_range': (float(np.min(impedance)), float(np.max(impedance))),
            'velocity_range': (float(np.min(layer_model.vp)), float(np.max(layer_model.vp))),
            'rc_range': (float(np.min(rc)), float(np.max(rc))) if len(rc) > 0 else (0.0, 0.0),
            'n_primaries': int(np.sum(reflectivity_series != 0)),
            'sampling_rate': 1.0 / dt
        }

        return {
            'status': 'success',
            'seismogram': seismogram,
            'time_axis': time_axis,
            'reflectivity_series': reflectivity_series,
            'metadata': metadata,
            'warnings': warnings_list
        }

    except Exception as e:
        return {
            'status': 'error',
            'error': str(e),
            'error_type': type(e).__name__
        }


__all__ = [
    'reflectivity_1d',
    'LayerModel',
    'ReflectivityResult',
    'compute_reflection_coefficients',
    'compute_two_way_traveltime',
    'ricker_wavelet'
]
