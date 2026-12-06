"""Offline analysis of a logger recording.

    python -m daq.analyze logs/run1 [--plot] [--band 10 500]
Prints RMS / peak / crest factor / kurtosis, dominant frequency, band RMS,
sound level in dB SPL (and dBA) and 1/3-octave band levels.
"""
import argparse
import json
import numpy as np

P_REF = 20e-6


def load(path):
    meta = json.load(open(path + ".json"))
    d = np.fromfile(path + ".f32", dtype="<f4").reshape(-1, 2).astype(float)
    return d[:, 0], d[:, 1], meta


def psd(x, fs, seg=8192):
    """Welch PSD (Hann, 50 % overlap). Returns f, Pxx [unit^2/Hz]."""
    seg = min(seg, len(x))
    w = np.hanning(seg)
    step = seg // 2
    acc = 0
    n = 0
    for i in range(0, len(x) - seg + 1, step):
        s = (x[i:i + seg] - x[i:i + seg].mean()) * w
        acc = acc + np.abs(np.fft.rfft(s)) ** 2
        n += 1
    p = acc / n / (fs * (w ** 2).sum())
    p[1:-1] *= 2
    return np.fft.rfftfreq(seg, 1 / fs), p


def a_weight_db(f):
    f = np.maximum(f, 1e-3)
    ra = (12194**2 * f**4) / ((f**2 + 20.6**2) * np.sqrt((f**2 + 107.7**2) * (f**2 + 737.9**2))
                              * (f**2 + 12194**2))
    return 20 * np.log10(ra) + 2.0


def band_rms(f, p, lo, hi):
    m = (f >= lo) & (f <= hi)
    return np.sqrt(np.trapezoid(p[m], f[m])) if m.any() else 0.0


def third_octaves(f, p):
    centers = 1000 * 2 ** (np.arange(-17, 13) / 3)          # ~20 Hz .. 20 kHz
    out = []
    for c in centers:
        if c * 2 ** (1 / 6) < f[-1]:
            out.append((c, band_rms(f, p, c / 2 ** (1 / 6), c * 2 ** (1 / 6))))
    return out


def kurtosis(x):
    x = x - x.mean()
    return np.mean(x**4) / np.mean(x**2) ** 2


def report(acc, mic, fs, band):
    fa, pa = psd(acc, fs)
    fm, pm = psd(mic, fs)
    for name, x, f, p, u in [("accel", acc, fa, pa, "g"), ("mic", mic, fm, pm, "Pa")]:
        x0 = x - x.mean()
        rms = x0.std()
        print(f"{name}: rms={rms:.5g} {u}  peak={np.abs(x0).max():.5g}  "
              f"crest={np.abs(x0).max() / rms:.2f}  kurtosis={kurtosis(x):.2f}  "
              f"dominant={f[1:][np.argmax(p[1:])]:.1f} Hz  "
              f"band[{band[0]:g}-{band[1]:g}Hz] rms={band_rms(f, p, *band):.5g} {u}")
    spl = 20 * np.log10(max(mic.std(), 1e-12) / P_REF)
    pa_w = pm * 10 ** (a_weight_db(fm) / 10)
    spla = 20 * np.log10(max(np.sqrt(np.trapezoid(pa_w, fm)), 1e-12) / P_REF)
    print(f"sound level: {spl:.1f} dB SPL   {spla:.1f} dBA")
    print("1/3-octave (Hz: dB SPL): " + "  ".join(
        f"{c:.0f}:{20 * np.log10(max(v, 1e-12) / P_REF):.0f}" for c, v in third_octaves(fm, pm)))
    return (fa, pa), (fm, pm)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", help="recording path without extension")
    ap.add_argument("--plot", action="store_true")
    ap.add_argument("--band", type=float, nargs=2, default=[10, 500])
    a = ap.parse_args()
    acc, mic, meta = load(a.path)
    fs = meta["fs"]
    print(f"{len(acc) / fs:.1f} s @ {fs:g} Hz   note: {meta.get('note', '')}")
    (fa, pa), (fm, pm) = report(acc, mic, fs, a.band)
    if a.plot:
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(3, 2, figsize=(12, 8))
        t = np.arange(len(acc)) / fs
        for i, (x, n) in enumerate([(acc, "Accel [g]"), (mic, "Mic [Pa]")]):
            ax[0, i].plot(t, x, lw=.4); ax[0, i].set_title(n)
            ax[1, i].specgram(x - x.mean(), NFFT=2048, Fs=fs, noverlap=1024)
            ax[1, i].set_ylabel("Hz")
        ax[2, 0].loglog(fa[1:], np.sqrt(pa[1:]) + 1e-12); ax[2, 0].set_title("Accel ASD [g/√Hz]")
        ax[2, 1].loglog(fm[1:], np.sqrt(pm[1:]) + 1e-12); ax[2, 1].set_title("Mic ASD [Pa/√Hz]")
        plt.tight_layout(); plt.show()


if __name__ == "__main__":
    main()
