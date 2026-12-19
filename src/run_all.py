"""End-to-end pipeline: download -> preprocess -> features -> stats -> figures.

Usage (from the repository root):
    python -m src.run_all --subjects 1-30 --workers 4 --skip-existing
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from .config import (
    ALT_OCCIPITAL_CHANNELS,
    FIG_DIR,
    OCCIPITAL_CHANNELS,
    PER_SUBJECT_DIR,
    RESULTS_DIR,
    RUNS,
    SUBJECTS,
)
from .data import load_raw, prefetch
from .features import alpha_features, compute_psd, preprocess
from .plots import plot_log_ratio_topomap, plot_mean_psd, plot_paired
from .stats import format_report, paired_report, reshape_results, save_report

CSV_PATH = RESULTS_DIR / "alpha_by_subject.csv"
CSV_COLUMNS = ["subject", "condition", "alpha_occ_abs", "alpha_occ_rel", "total_occ_abs"]


def parse_subjects(text: str) -> list[int]:
    parts = [p.strip() for p in text.split(",") if p.strip()]
    out: list[int] = []
    for part in parts:
        if "-" in part:
            a, b = part.split("-", 1)
            out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def upsert_csv(df: pd.DataFrame, new_rows: list[dict]) -> pd.DataFrame:
    new_df = pd.DataFrame(new_rows)
    if len(df):
        mask = df["subject"].isin(new_df["subject"]) & df["condition"].isin(new_df["condition"])
        df = df[~mask]
        df = pd.concat([df, new_df], ignore_index=True)
    else:
        df = new_df
    df = df[CSV_COLUMNS].sort_values(["subject", "condition"]).reset_index(drop=True)
    df.to_csv(CSV_PATH, index=False)
    return df


def process_subject(subject: int, channels) -> list[dict]:
    rows: list[dict] = []
    payload: dict[str, np.ndarray] = {}
    for cond, run in RUNS.items():
        raw = preprocess(load_raw(subject, run))
        psds, freqs = compute_psd(raw)
        feats = alpha_features(psds, freqs, raw, channels)
        rows.append(
            {
                "subject": subject,
                "condition": cond,
                "alpha_occ_abs": feats["alpha_occ_abs"],
                "alpha_occ_rel": feats["alpha_occ_rel"],
                "total_occ_abs": feats["total_occ_abs"],
            }
        )
        payload[f"rel_{cond}"] = feats["rel_by_channel"]
        payload[f"psd_{cond}_occ"] = feats["psd_occ"]
        ch_names = raw.ch_names
    payload["ch_names"] = np.asarray(ch_names, dtype=object)
    payload["freqs"] = freqs

    PER_SUBJECT_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(PER_SUBJECT_DIR / f"S{subject:03d}.npz", **payload)
    return rows


def aggregate_figures(merged: pd.DataFrame) -> None:
    ch_names: list[str] | None = None
    freqs = None
    psd_eo, psd_ec, log_ratios = [], [], []
    eps = 1e-12
    for subject in merged.index:
        npz_path = PER_SUBJECT_DIR / f"S{subject:03d}.npz"
        if not npz_path.exists():
            continue
        d = np.load(npz_path, allow_pickle=True)
        ch_names = [str(c) for c in d["ch_names"]]
        freqs = d["freqs"]
        psd_eo.append(d["psd_EO_occ"])
        psd_ec.append(d["psd_EC_occ"])
        log_ratios.append(np.log2((d["rel_EC"] + eps) / (d["rel_EO"] + eps)))

    if not psd_eo or ch_names is None or freqs is None:
        print("No per-subject cache found; skip figures.")
        return

    plot_mean_psd(freqs, np.vstack(psd_eo), np.vstack(psd_ec), FIG_DIR / "01_psd_eo_vs_ec.png")
    plot_paired(merged, paired_report(merged), FIG_DIR / "02_paired_rel_alpha.png")
    plot_log_ratio_topomap(ch_names, np.mean(np.vstack(log_ratios), axis=0), FIG_DIR / "03_topomap_log2_ratio.png")
    print(f"Figures written to: {FIG_DIR}")


def main() -> int:
    parser = argparse.ArgumentParser(description="EEG alpha reactivity pipeline")
    parser.add_argument("--subjects", default=None, help="e.g. 1-30 or 1,2,3 (default: 1-30)")
    parser.add_argument("--workers", type=int, default=4, help="parallel EDF downloads")
    parser.add_argument("--skip-existing", action="store_true", help="skip subjects with a cached npz")
    parser.add_argument("--channels", default="occipital", choices=["occipital", "alt"], help="occipital channel set")
    args = parser.parse_args()

    subjects = parse_subjects(args.subjects) if args.subjects else list(SUBJECTS)
    channels = OCCIPITAL_CHANNELS if args.channels == "occipital" else ALT_OCCIPITAL_CHANNELS
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    print(f"Subjects: {len(subjects)} ({subjects[0]}-{subjects[-1]}); channels: {channels}")
    print("Step 1/3: downloading EDF files (cached files are skipped)...")
    ok, failed = prefetch(subjects, list(RUNS.values()), workers=args.workers)
    print(f"Download finished: {len(ok)} ok, {len(failed)} failed")
    if failed:
        print("Failed files (will retry next run):", failed[:5])

    if CSV_PATH.exists():
        df = pd.read_csv(CSV_PATH)
    else:
        df = pd.DataFrame(columns=CSV_COLUMNS)

    failed_subjects: list[int] = []
    for i, subject in enumerate(subjects, 1):
        npz_path = PER_SUBJECT_DIR / f"S{subject:03d}.npz"
        if args.skip_existing and npz_path.exists():
            print(f"[{i}/{len(subjects)}] S{subject:03d} cached, skipped")
            continue
        try:
            rows = process_subject(subject, channels)
            df = upsert_csv(df, rows)
            print(f"[{i}/{len(subjects)}] S{subject:03d} done  rel_alpha EO={rows[0]['alpha_occ_rel']:.3f} EC={rows[1]['alpha_occ_rel']:.3f}")
        except Exception as exc:  # noqa: BLE001
            failed_subjects.append(subject)
            print(f"[{i}/{len(subjects)}] S{subject:03d} FAILED: {exc}", flush=True)

    merged = reshape_results(df)
    if len(merged) < 2:
        print(f"Not enough subjects with both conditions ({len(merged)}); stopping before stats.")
        return 1

    print(f"Step 2/3: paired statistics on {len(merged)} subjects ...")
    report = paired_report(merged)
    save_report(report, RESULTS_DIR / "stats.json", RESULTS_DIR / "stats.txt")
    print(format_report(report))

    print("Step 3/3: figures ...")
    aggregate_figures(merged)

    print(f"Done in {time.time() - t0:.1f} s. Results in: {RESULTS_DIR}")
    if failed_subjects:
        print("Subjects that failed (re-run later):", failed_subjects)
    return 0


if __name__ == "__main__":
    sys.exit(main())
