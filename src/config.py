from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
EDF_DIR = DATA_DIR / "edf"
RESULTS_DIR = ROOT / "results"
PER_SUBJECT_DIR = RESULTS_DIR / "per_subject"
FIG_DIR = RESULTS_DIR / "figures"

# Default cohort: subjects 1-30 (extend to 1-109 if time allows).
SUBJECTS = list(range(1, 31))
RUNS = {"EO": 1, "EC": 2}

ALPHA_BAND = (8.0, 13.0)
TOTAL_BAND = (1.0, 40.0)
OCCIPITAL_CHANNELS = ("O1", "Oz", "O2")
ALT_OCCIPITAL_CHANNELS = ("PO3", "POz", "PO4")

CROP_TSTART = 5.0
CROP_TEND = 55.0
FILTER_BAND = (1.0, 40.0)
WELCH_NFFT = 1024
WELCH_NOVERLAP = 512
