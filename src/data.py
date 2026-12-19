"""Download and load PhysioNet EEGBCI runs (subjects 1-109, runs 1 and 2).

Data source: https://physionet.org/content/eegmmidb/1.0.0/
Run 1 = baseline, eyes open (60 s)
Run 2 = baseline, eyes closed (60 s)

We download the EDF files directly from the public S3 mirror instead of
using ``mne.datasets.eegbci.load_data`` because the pooch downloader in MNE
is single-threaded and very slow on some networks. Files are cached under
``data/edf/Sxxx/SxxxRxx.edf`` and re-used on later runs.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import mne
import requests

from .config import EDF_DIR

BASE_URL = "https://physionet-open.s3.amazonaws.com/eegmmidb/1.0.0"
MIN_BYTES = 1_000_000  # a complete run file is ~1.28 MB


def edf_path(subject: int, run: int) -> Path:
    name = f"S{subject:03d}R{run:02d}.edf"
    return EDF_DIR / f"S{subject:03d}" / name


def download_one(subject: int, run: int, retries: int = 3) -> Path:
    """Download one EDF file if it is not already cached, and return its path."""
    target = edf_path(subject, run)
    if target.exists() and target.stat().st_size >= MIN_BYTES:
        return target

    target.parent.mkdir(parents=True, exist_ok=True)
    url = f"{BASE_URL}/S{subject:03d}/S{subject:03d}R{run:02d}.edf"
    tmp = target.with_suffix(".edf.part")
    last_err: Exception | None = None

    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True, timeout=(15, 60)) as resp:
                resp.raise_for_status()
                with open(tmp, "wb") as fh:
                    for chunk in resp.iter_content(chunk_size=64 * 1024):
                        if chunk:
                            fh.write(chunk)
            size = tmp.stat().st_size
            if size < MIN_BYTES:
                raise IOError(f"incomplete file ({size} bytes)")
            tmp.replace(target)
            return target
        except Exception as exc:  # noqa: BLE001 - retry on any network error
            last_err = exc
            time.sleep(2 * attempt)

    raise RuntimeError(f"download failed for {url}: {last_err}")


def prefetch(subjects, runs, workers: int = 4):
    """Download many EDF files in parallel. Returns (ok, failed) lists."""
    jobs = [(s, r) for s in subjects for r in sorted(set(runs))]
    ok, failed = [], []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(download_one, s, r): (s, r) for s, r in jobs}
        for i, fut in enumerate(as_completed(futures), 1):
            s, r = futures[fut]
            try:
                fut.result()
                ok.append((s, r))
                print(f"[{i}/{len(jobs)}] ok   S{s:03d} R{r:02d}", flush=True)
            except Exception as exc:  # noqa: BLE001
                failed.append((s, r, str(exc)))
                print(f"[{i}/{len(jobs)}] FAIL S{s:03d} R{r:02d}: {exc}", flush=True)
    return ok, failed


def load_raw(subject: int, run: int) -> mne.io.BaseRaw:
    """Read one run as a Raw object with standardized 10-10 channel names."""
    fname = download_one(subject, run)
    raw = mne.io.read_raw_edf(fname, preload=True, verbose="error")
    mne.datasets.eegbci.standardize(raw)
    return raw
