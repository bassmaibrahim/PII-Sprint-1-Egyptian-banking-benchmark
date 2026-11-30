#!/usr/bin/env python3
"""Run a LLaMA-Factory training job with logging, GPU-memory sampling and an honest status file.

Writes ``<run_dir>/run_status.json`` with status in {COMPLETED, FAILED_RESOURCE_LIMIT, FAILED}.
It NEVER substitutes another method on failure: an OOM is reported as FAILED_RESOURCE_LIMIT.

Example (repo root):
    python dpl_01_lora_prep/scripts/run_training.py --config dpl_01_lora_prep/configs/lora_finetuning.yaml \
        --name lora --override per_device_train_batch_size=4
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))
from shared.logging.setup import get_logger  # noqa: E402

LOG = get_logger("run_training")
OOM_MARKERS = ("CUDA out of memory", "OutOfMemoryError", "CUBLAS_STATUS_ALLOC_FAILED")


class GpuMonitor(threading.Thread):
    """Samples ``nvidia-smi`` memory.used (MiB). Includes allocator cache -> an UPPER bound."""

    def __init__(self, interval: float = 2.0) -> None:
        super().__init__(daemon=True)
        self.interval, self.peak_mib, self.samples, self._stop = interval, 0, 0, threading.Event()

    def run(self) -> None:
        while not self._stop.is_set():
            try:
                out = subprocess.run(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
                    capture_output=True, text=True, timeout=10)
                self.peak_mib = max(self.peak_mib, int(out.stdout.strip().splitlines()[0]))
                self.samples += 1
            except Exception:  # noqa: BLE001 - monitoring must never kill training
                pass
            self._stop.wait(self.interval)

    def stop(self) -> None:
        self._stop.set()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", type=Path, required=True)
    ap.add_argument("--name", required=True, help="run name, e.g. full or lora")
    ap.add_argument("--results-dir", type=Path, default=REPO_ROOT / "dpl_01_lora_prep" / "results")
    ap.add_argument("--override", nargs="*", default=[], help="key=value overrides passed to llamafactory-cli")
    args = ap.parse_args()

    run_dir = args.results_dir / args.name
    run_dir.mkdir(parents=True, exist_ok=True)
    log_path = run_dir / "train.log"
    cmd = ["llamafactory-cli", "train", str(args.config), *args.override]
    LOG.info("Command: %s", " ".join(cmd))
    shutil.copy(args.config, run_dir / "config_used.yaml")

    monitor = GpuMonitor()
    monitor.start()
    t0 = time.time()
    oom = False
    with log_path.open("w", encoding="utf-8") as logf:
        proc = subprocess.Popen(cmd, cwd=REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, bufsize=1)
        assert proc.stdout is not None
        for line in proc.stdout:
            logf.write(line)
            oom = oom or any(m in line for m in OOM_MARKERS)
            sys.stdout.write(line)
        rc = proc.wait()
    monitor.stop()

    status = "COMPLETED" if rc == 0 else ("FAILED_RESOURCE_LIMIT" if oom else "FAILED")
    info = {"status": status, "return_code": rc, "wall_clock_seconds": round(time.time() - t0, 1),
            "peak_gpu_memory_mib_nvidia_smi": monitor.peak_mib, "gpu_samples": monitor.samples,
            "command": cmd, "memory_note": "nvidia-smi 'used' includes PyTorch cache: upper bound of true need"}
    (run_dir / "run_status.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")
    LOG.info("Run status: %s", status)
    if status == "FAILED_RESOURCE_LIMIT":
        LOG.error("Out of GPU memory. See docs/troubleshooting.md and configs/alternatives/. "
                  "No fallback method was substituted.")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
