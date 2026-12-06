"""Live waveform + spectrum viewer.   python -m daq.live [--simulate] [--window 2]"""
import argparse
import numpy as np
import matplotlib.pyplot as plt
from daq.source import open_source, add_args, cfg_from_args


def main():
    ap = argparse.ArgumentParser()
    add_args(ap)
    ap.add_argument("--window", type=float, default=2.0, help="seconds shown")
    a = ap.parse_args()
    cfg = cfg_from_args(a)
    N = int(cfg.fs * a.window)
    buf = np.zeros((2, N))
    fig, ax = plt.subplots(2, 2, figsize=(12, 6))
    t = np.linspace(-a.window, 0, N)
    f = np.fft.rfftfreq(N, 1 / cfg.fs)
    lines = []
    for i, (name, u) in enumerate([("Accel", "g"), ("Mic", "Pa")]):
        l1, = ax[i, 0].plot(t, buf[i], lw=.5)
        l2, = ax[i, 1].semilogy(f, np.full_like(f, 1e-9), lw=.5)
        ax[i, 0].set_ylabel(f"{name} [{u}]"); ax[i, 1].set_ylim(1e-6, 10)
        ax[i, 1].set_xlabel("Hz"); ax[i, 0].set_xlabel("s")
        lines.append((l1, l2))
    plt.tight_layout()
    w = np.hanning(N)
    try:
        with open_source(cfg) as src:
            for acc, mic in src.blocks():
                k = len(acc)
                buf = np.roll(buf, -k, axis=1)
                buf[0, -k:], buf[1, -k:] = acc, mic
                for i in range(2):
                    lines[i][0].set_ydata(buf[i])
                    ax[i, 0].set_ylim(buf[i].min() - 1e-3, buf[i].max() + 1e-3)
                    s = np.abs(np.fft.rfft((buf[i] - buf[i].mean()) * w)) * 2 / w.sum()
                    lines[i][1].set_ydata(s + 1e-12)
                plt.pause(0.001)
                if not plt.fignum_exists(fig.number):
                    break
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
