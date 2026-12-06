"""Continuous logger: streams to disk until Ctrl+C (or --seconds).

    python -m daq.logger --out logs/run1 --note "arm idle"
    python -m daq.logger --simulate --seconds 5 --out logs/sim

Writes <out>.f32 (interleaved float32: accel_g, mic_pa) and <out>.json (metadata).
Load with daq.analyze.load().
"""
import argparse
import json
import time
import numpy as np
from daq.source import open_source, add_args, cfg_from_args


def main():
    ap = argparse.ArgumentParser()
    add_args(ap)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seconds", type=float, default=0, help="0 = until Ctrl+C")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    cfg = cfg_from_args(a)
    t0 = time.time()
    n = 0
    try:
        with open_source(cfg) as src, open(a.out + ".f32", "wb") as f:
            for acc, mic in src.blocks():
                np.column_stack([acc, mic]).astype("<f4").tofile(f)
                n += len(acc)
                print(f"\r{n / cfg.fs:7.1f} s  accel rms {acc.std():.4g} g  "
                      f"mic rms {mic.std():.4g} Pa", end="", flush=True)
                if a.seconds and n >= a.seconds * cfg.fs:
                    break
    except KeyboardInterrupt:
        pass
    meta = dict(fs=cfg.fs, samples=n, t_start=t0, note=a.note, accel_sens_mV_g=cfg.accel_sens,
                mic_sens_mV_Pa=cfg.mic_sens, channels=["accel_g", "mic_pa"], simulated=cfg.simulate)
    with open(a.out + ".json", "w") as f:
        json.dump(meta, f, indent=2)
    print(f"\nsaved {a.out}.f32 / .json  ({n} samples)")


if __name__ == "__main__":
    main()
