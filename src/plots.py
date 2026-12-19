"""Figure generation (all figures use English labels to avoid font issues)."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from mne.channels import make_standard_montage  # noqa: E402
from mne.viz import plot_topomap  # noqa: E402

from .config import ALPHA_BAND  # noqa: E402

COLOR_EO = "#1f77b4"
COLOR_EC = "#d62728"


def _mean_sem(x: np.ndarray):
    mean = np.nanmean(x, axis=0)
    n = np.sum(~np.isnan(x), axis=0)
    sem = np.nanstd(x, axis=0, ddof=1) / np.sqrt(np.maximum(n, 1))
    return mean, sem


def plot_mean_psd(freqs: np.ndarray, psd_eo: np.ndarray, psd_ec: np.ndarray, out_path: Path) -> None:
    """Mean occipital PSD +/- SEM for eyes-open vs eyes-closed."""
    m_eo, s_eo = _mean_sem(psd_eo)
    m_ec, s_ec = _mean_sem(psd_ec)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.axvspan(ALPHA_BAND[0], ALPHA_BAND[1], color="0.85", alpha=0.6, lw=0, label="alpha band (8-13 Hz)")
    ax.plot(freqs, m_eo, color=COLOR_EO, lw=1.8, label="eyes open")
    ax.fill_between(freqs, m_eo - s_eo, m_eo + s_eo, color=COLOR_EO, alpha=0.18, lw=0)
    ax.plot(freqs, m_ec, color=COLOR_EC, lw=1.8, label="eyes closed")
    ax.fill_between(freqs, m_ec - s_ec, m_ec + s_ec, color=COLOR_EC, alpha=0.18, lw=0)
    ax.set_xlim(1, 30)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Occipital PSD (uV^2/Hz)")
    ax.set_title(f"Occipital PSD by condition (mean +/- SEM, N={psd_eo.shape[0]})")
    ax.legend(frameon=False, loc="upper right")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def plot_paired(merged: pd.DataFrame, report: dict, out_path: Path) -> None:
    """Subject-level paired plot of relative alpha power."""
    eo = merged["rel_EO"].to_numpy(dtype=float)
    ec = merged["rel_EC"].to_numpy(dtype=float)

    fig, ax = plt.subplots(figsize=(4.6, 4.6))
    for i in range(len(eo)):
        ax.plot([0, 1], [eo[i], ec[i]], color="0.75", lw=0.9, zorder=1)
    ax.scatter(np.zeros(len(eo)), eo, s=22, color=COLOR_EO, zorder=2, label="eyes open")
    ax.scatter(np.ones(len(ec)), ec, s=22, color=COLOR_EC, zorder=2, label="eyes closed")
    ax.scatter([0], [eo.mean()], marker="D", s=85, color="black", zorder=3)
    ax.scatter([1], [ec.mean()], marker="D", s=85, color="black", zorder=3, label="mean")
    ax.set_xlim(-0.35, 1.35)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["EO", "EC"])
    ax.set_ylabel("Relative alpha power")
    ax.set_title(
        f"Paired t = {report['t_stat']:.2f}, p = {report['p_value']:.2g}, "
        f"dz = {report['cohen_dz']:.2f}\nN = {report['n_subjects']}",
        fontsize=9.5,
    )
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)


def plot_log_ratio_topomap(ch_names: list[str], log2_ratio: np.ndarray, out_path: Path) -> None:
    """Topographic map of subject-averaged log2(EC / EO) relative alpha power."""
    montage = make_standard_montage("colin27_1005")
    ch_pos = montage.get_positions()["ch_pos"]

    keep = [i for i, ch in enumerate(ch_names) if ch in ch_pos]
    xy = np.array([[ch_pos[ch_names[i]][0], ch_pos[ch_names[i]][1]] for i in keep])
    vals = log2_ratio[keep]

    vlim = float(np.nanpercentile(np.abs(vals), 98))
    vlim = vlim if vlim > 0 else 1.0
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    im, _ = plot_topomap(
        vals,
        xy,
        axes=ax,
        cmap="RdBu_r",
        vlim=(-vlim, vlim),
        contours=6,
        sensors=True,
        show=False,
    )
    cbar = fig.colorbar(im, ax=ax, shrink=0.8)
    cbar.set_label("log2(EC / EO) relative alpha power")
    ax.set_title("Eyes-closed minus eyes-open alpha power (group mean)")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
