"""Day 1 smoke test: load subject 1 run 1, preprocess, plot occipital PSD.

Run from the repository root:
    .venv\\Scripts\\python.exe scripts\\day1_smoke_test.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src.data import load_raw  # noqa: E402
from src.features import compute_psd, preprocess  # noqa: E402


def main() -> None:
    subject, run = 1, 1
    raw = load_raw(subject, run)
    print(f"Loaded subject {subject}, run {run}")
    print(f"  channels : {len(raw.ch_names)}  e.g. {raw.ch_names[:6]}")
    occ = [ch for ch in raw.ch_names if ch.startswith("O")]
    print(f"  occipital: {occ}")
    print(f"  sfreq    : {raw.info['sfreq']} Hz")
    print(f"  duration : {raw.times[-1]:.1f} s")

    raw = preprocess(raw)
    psds, freqs = compute_psd(raw)
    occ_idx = [raw.ch_names.index(ch) for ch in occ]
    mean_occ = psds[occ_idx].mean(axis=0)

    alpha_mask = (freqs >= 8) & (freqs <= 13)
    total_mask = (freqs >= 1) & (freqs <= 40)
    rel_alpha = mean_occ[alpha_mask].sum() / mean_occ[total_mask].sum()
    print(f"  relative alpha power (subject {subject}, run {run}): {rel_alpha:.4f}")

    out = ROOT / "results" / "figures" / "day1_psd_smoke_test.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.axvspan(8, 13, color="0.85", alpha=0.6, lw=0)
    ax.plot(freqs, mean_occ, color="#1f77b4")
    ax.set_xlim(1, 30)
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("PSD (uV^2/Hz)")
    ax.set_title(f"Subject {subject}, run {run} (eyes open): occipital PSD")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print(f"Saved: {out}")
    print("Day 1 smoke test passed.")


if __name__ == "__main__":
    main()
