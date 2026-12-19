"""Paired statistics for eyes-open vs eyes-closed alpha power."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats


def reshape_results(df: pd.DataFrame) -> pd.DataFrame:
    """Pivot long-format per-subject results into one row per subject."""
    rel = df.pivot(index="subject", columns="condition", values="alpha_occ_rel")
    ab = df.pivot(index="subject", columns="condition", values="alpha_occ_abs")
    rel = rel.rename(columns={"EO": "rel_EO", "EC": "rel_EC"})
    ab = ab.rename(columns={"EO": "abs_EO", "EC": "abs_EC"})
    out = rel.join(ab).dropna().copy()
    out["log2_ratio"] = np.log2(out["rel_EC"] / out["rel_EO"])
    out["ratio"] = out["rel_EC"] / out["rel_EO"]
    return out.sort_index()


def paired_report(merged: pd.DataFrame) -> dict:
    """Paired t-test + Wilcoxon + Cohen's dz on relative alpha power."""
    eo = merged["rel_EO"].to_numpy(dtype=float)
    ec = merged["rel_EC"].to_numpy(dtype=float)
    diff = ec - eo
    n = len(diff)

    t_res = stats.ttest_rel(ec, eo)
    try:
        w_res = stats.wilcoxon(diff, zero_method="wilcox")
        w_stat, w_p = float(w_res.statistic), float(w_res.pvalue)
    except ValueError:
        w_stat, w_p = float("nan"), float("nan")

    sd = diff.std(ddof=1)
    se = sd / np.sqrt(n)
    tcrit = stats.t.ppf(0.975, n - 1)

    return {
        "n_subjects": int(n),
        "EO_mean_rel_alpha": float(eo.mean()),
        "EO_sd_rel_alpha": float(eo.std(ddof=1)),
        "EC_mean_rel_alpha": float(ec.mean()),
        "EC_sd_rel_alpha": float(ec.std(ddof=1)),
        "mean_diff_EC_minus_EO": float(diff.mean()),
        "ci95_low": float(diff.mean() - tcrit * se),
        "ci95_high": float(diff.mean() + tcrit * se),
        "t_stat": float(t_res.statistic),
        "p_value": float(t_res.pvalue),
        "cohen_dz": float(diff.mean() / sd) if sd > 0 else float("nan"),
        "wilcoxon_stat": w_stat,
        "wilcoxon_p": w_p,
        "median_ratio_EC_over_EO": float(np.median(ec / eo)),
        "n_EC_gt_EO": int((ec > eo).sum()),
    }


def format_report(rep: dict) -> str:
    lines = [
        "Paired analysis: eyes-closed (EC) vs eyes-open (EO), relative alpha power (8-13 Hz / 1-40 Hz)",
        f"N subjects: {rep['n_subjects']}",
        f"EO: mean = {rep['EO_mean_rel_alpha']:.4f}, SD = {rep['EO_sd_rel_alpha']:.4f}",
        f"EC: mean = {rep['EC_mean_rel_alpha']:.4f}, SD = {rep['EC_sd_rel_alpha']:.4f}",
        f"Mean difference (EC - EO): {rep['mean_diff_EC_minus_EO']:.4f}, "
        f"95% CI [{rep['ci95_low']:.4f}, {rep['ci95_high']:.4f}]",
        f"Paired t = {rep['t_stat']:.3f}, p = {rep['p_value']:.4g}, Cohen's dz = {rep['cohen_dz']:.3f}",
        f"Wilcoxon W = {rep['wilcoxon_stat']:.1f}, p = {rep['wilcoxon_p']:.4g}",
        f"Median ratio EC/EO = {rep['median_ratio_EC_over_EO']:.3f}; "
        f"{rep['n_EC_gt_EO']}/{rep['n_subjects']} subjects show EC > EO",
    ]
    return "\n".join(lines)


def save_report(rep: dict, json_path: Path, txt_path: Path) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    txt_path.write_text(format_report(rep) + "\n", encoding="utf-8")
