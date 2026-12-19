"""End-to-end pipeline: download -> preprocess -> features -> stats -> figures.

Usage (from the repository root):
    python -m src.run_all --subjects 1-30 --workers 8 --skip-existing
    python -m src.run_all --subjects 1-30 --workers 8 --channels alt   # sensitivity run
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
from .plots import plot_diff_topomap, plot_mean_psd, plot_paired
from .stats import format_report, paired_report, reshape_results, save_report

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


def upsert_csv(df: pd.DataFrame, new_rows: list[dict], csv_path: Path) -> pd.DataFrame:
    new_df = pd.DataFrame(new_rows)
    if len(df):
        mask = df["subject"].isin(new_df["subject"]) & df["condition"].isin(new_df["condition"])
        df = df[~mask]
        df = pd.concat([df, new_df], ignore_index=True)
    else:
        df = new_df
    df = df[CSV_COLUMNS].sort_values(["subject", "condition"]).reset_index(drop=True)
    df.to_csv(csv_path, index=False)
    return df


def process_subject(subject: int, channels, per_subject_dir: Path) -> list[dict]:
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

    per_subject_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(per_subject_dir / f"S{subject:03d}.npz", **payload)
    return rows


def aggregate_figures(
    merged: pd.DataFrame,
    report: dict,
    per_subject_dir: Path,
    fig_dir: Path,
    fig_prefix: str = "",
) -> None:
    ch_names: list[str] | None = None
    freqs = None
    psd_eo, psd_ec, diffs = [], [], []
    for subject in merged.index:
        npz_path = per_subject_dir / f"S{subject:03d}.npz"
        if not npz_path.exists():
            continue
        d = np.load(npz_path, allow_pickle=True)
        ch_names = [str(c) for c in d["ch_names"]]
        freqs = d["freqs"]
        psd_eo.append(d["psd_EO_occ"])
        psd_ec.append(d["psd_EC_occ"])
        diffs.append(d["rel_EC"] - d["rel_EO"])

    if not psd_eo or ch_names is None or freqs is None:
        print("No per-subject cache found; skip figures.")
        return

    fig_dir.mkdir(parents=True, exist_ok=True)
    plot_mean_psd(freqs, np.vstack(psd_eo), np.vstack(psd_ec), fig_dir / f"{fig_prefix}01_psd_eo_vs_ec.png")
    plot_paired(merged, report, fig_dir / f"{fig_prefix}02_paired_rel_alpha.png")
    plot_diff_topomap(ch_names, np.mean(np.vstack(diffs), axis=0), fig_dir / f"{fig_prefix}03_topomap_ec_minus_eo.png")
    print(f"Figures written to: {fig_dir}")


def main() -> int:
    parser = argparse.ArgumentParser(description="EEG alpha reactivity pipeline")
    parser.add_argument("--subjects", default=None, help="e.g. 1-30 or 1,2,3 (default: 1-30)")
    parser.add_argument("--workers", type=int, default=4, help="parallel EDF downloads")
    parser.add_argument("--skip-existing", action="store_true", help="skip subjects with a cached npz")
    parser.add_argument(
        "--channels",
        default="occipital",
        choices=["occipital", "alt"],
        help="occipital = O1/Oz/O2 (main); alt = PO3/POz/PO4 (sensitivity)",
    )
    args = parser.parse_args()

    subjects = parse_subjects(args.subjects) if args.subjects else list(SUBJECTS)
    channels = OCCIPITAL_CHANNELS if args.channels == "occipital" else ALT_OCCIPITAL_CHANNELS

    # The sensitivity run writes to its own files and never touches the main results.
    tag = "" if args.channels == "occipital" else "_alt"
    csv_path = RESULTS_DIR / f"alpha_by_subject{tag}.csv"
    per_subject_dir = PER_SUBJECT_DIR if not tag else RESULTS_DIR / "per_subject_alt"
    fig_prefix = "" if not tag else "alt_"
    stats_json = RESULTS_DIR / f"stats{tag}.json"
    stats_txt = RESULTS_DIR / f"stats{tag}.txt"

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    print(f"Subjects: {len(subjects)} ({subjects[0]}-{subjects[-1]}); channels: {channels}")
    print("Step 1/3: downloading EDF files (cached files are skipped)...")
    ok, failed = prefetch(subjects, list(RUNS.values()), workers=args.workers)
    print(f"Download finished: {len(ok)} ok, {len(failed)} failed")
    if failed:
        print("Failed files (will retry next run):", failed[:5])

    if csv_path.exists():
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame(columns=CSV_COLUMNS)

    failed_subjects: list[int] = []
    for i, subject in enumerate(subjects, 1):
        npz_path = per_subject_dir / f"S{subject:03d}.npz"
        if args.skip_existing and npz_path.exists():
            print(f"[{i}/{len(subjects)}] S{subject:03d} cached, skipped")
            continue
        try:
            rows = process_subject(subject, channels, per_subject_dir)
            df = upsert_csv(df, rows, csv_path)
            print(
                f"[{i}/{len(subjects)}] S{subject:03d} done  "
                f"rel_alpha EO={rows[0]['alpha_occ_rel']:.3f} EC={rows[1]['alpha_occ_rel']:.3f}"
            )
        except Exception as exc:  # noqa: BLE001
            failed_subjects.append(subject)
            print(f"[{i}/{len(subjects)}] S{subject:03d} FAILED: {exc}", flush=True)

    merged = reshape_results(df)
    if len(merged) < 2:
        print(f"Not enough subjects with both conditions ({len(merged)}); stopping before stats.")
        return 1

    print(f"Step 2/3: paired statistics on {len(merged)} subjects ...")
    report = paired_report(merged)
    save_report(report, stats_json, stats_txt)
    print(format_report(report))

    print("Step 3/3: figures ...")
    aggregate_figures(merged, report, per_subject_dir, FIG_DIR, fig_prefix)

    print(f"Done in {time.time() - t0:.1f} s. Results in: {RESULTS_DIR}")
    if failed_subjects:
        print("Subjects that failed (re-run later):", failed_subjects)
    return 0


if __name__ == "__main__":
    sys.exit(main())
