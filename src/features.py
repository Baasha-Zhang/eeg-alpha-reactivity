"""Preprocessing and alpha-power feature extraction."""
from __future__ import annotations

import mne
import numpy as np

from .config import (
    ALPHA_BAND,
    CROP_TEND,
    CROP_TSTART,
    FILTER_BAND,
    TOTAL_BAND,
    WELCH_NFFT,
    WELCH_NOVERLAP,
)


def preprocess(raw: mne.io.BaseRaw) -> mne.io.BaseRaw:
    """Filter, re-reference and crop a baseline run in place."""
    raw.set_montage("colin27_1005", on_missing="ignore")
    raw.filter(FILTER_BAND[0], FILTER_BAND[1], verbose="error")
    raw.set_eeg_reference("average", verbose="error")
    raw.crop(CROP_TSTART, CROP_TEND)
    return raw


def channel_indices(raw: mne.io.BaseRaw, channels) -> list[int]:
    idx = [raw.ch_names.index(ch) for ch in channels if ch in raw.ch_names]
    if not idx:
        raise ValueError(f"none of {channels} found in raw.ch_names")
    return idx


def compute_psd(raw: mne.io.BaseRaw):
    """Welch PSD for all channels. Returns (psds[n_ch, n_freq], freqs[n_freq])."""
    spectrum = raw.compute_psd(
        method="welch",
        fmin=TOTAL_BAND[0],
        fmax=TOTAL_BAND[1],
        n_fft=WELCH_NFFT,
        n_overlap=WELCH_NOVERLAP,
        verbose="error",
    )
    psds = np.asarray(spectrum.get_data(), dtype=float)
    freqs = np.asarray(spectrum.freqs, dtype=float)
    return psds, freqs


def band_power(psds: np.ndarray, freqs: np.ndarray, band) -> np.ndarray:
    """Integrated power in a band (sum over frequency bins; bin width cancels in ratios)."""
    mask = (freqs >= band[0]) & (freqs <= band[1])
    return psds[:, mask].sum(axis=1)


def alpha_features(psds: np.ndarray, freqs: np.ndarray, raw: mne.io.BaseRaw, channels):
    """Compute relative alpha power at occipital channels (plus full-channel vector)."""
    idx = channel_indices(raw, channels)
    alpha = band_power(psds, freqs, ALPHA_BAND)
    total = band_power(psds, freqs, TOTAL_BAND)
    rel = alpha / total
    occ_psd = psds[idx].mean(axis=0)
    return {
        "alpha_occ_abs": float(alpha[idx].mean()),
        "total_occ_abs": float(total[idx].mean()),
        "alpha_occ_rel": float(rel[idx].mean()),
        "rel_by_channel": rel,
        "psd_occ": occ_psd,
    }
