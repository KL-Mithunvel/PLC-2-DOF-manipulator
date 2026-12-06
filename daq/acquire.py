"""Record accelerometer (PCB 352C03) and microphone (Microtech Gefell) on an NI 9234.

Usage:
    python -m daq.acquire --list
    python -m daq.acquire --seconds 10 --out logs/run1.npz
    python -m daq.acquire --seconds 10 --mic-sens 50 --accel-sens 10.2 --plot
    python -m daq.acquire --simulate --seconds 5 --plot      # no hardware

Channels: ai0 = accelerometer, ai1 = microphone (change with --accel-ch/--mic-ch).
Sensitivities MUST come from your calibration sheets (the defaults are placeholders).
"""
import argparse
import time
import numpy as np

FS_DEFAULT = 25600  # NI 9234 rates are 51200/n, n=1..256 ; 25600 Hz is plenty for a small arm


def list_devices():
    import nidaqmx.system
    for d in nidaqmx.system.System.local().devices:
        print(d.name, d.product_type)


def record_hw(dev, accel_ch, mic_ch, fs, seconds, accel_sens, mic_sens, mic_iepe, chunk):
    import nidaqmx
    from nidaqmx.constants import (AcquisitionType, AccelUnits, SoundPressureUnits,
                                   ExcitationSource, TerminalConfiguration)
    n = int(fs * seconds)
    with nidaqmx.Task() as t:
        # Accelerometer: IEPE 2 mA excitation, sensitivity in mV/g
        t.ai_channels.add_ai_accel_chan(
            f"{dev}/ai{accel_ch}", name_to_assign_to_channel="accel",
            sensitivity=accel_sens, max_val=50.0, min_val=-50.0,
            units=AccelUnits.G, current_excit_source=ExcitationSource.INTERNAL,
            current_excit_val=0.002)
        # Microphone: sensitivity in mV/Pa. Pressure ref 20 uPa -> output in Pa
        t.ai_channels.add_ai_microphone_chan(
            f"{dev}/ai{mic_ch}", name_to_assign_to_channel="mic",
            units=SoundPressureUnits.PA, mic_sensitivity=mic_sens, max_snd_press_level=130.0,
            current_excit_source=(ExcitationSource.INTERNAL if mic_iepe else ExcitationSource.NONE),
            current_excit_val=0.002)
        t.timing.cfg_samp_clk_timing(fs, sample_mode=AcquisitionType.FINITE, samps_per_chan=n)
        data = np.empty((2, n))
        t.start()
        got = 0
        while got < n:
            k = min(chunk, n - got)
            blk = np.array(t.read(number_of_samples_per_channel=k, timeout=10.0))
            data[:, got:got + k] = blk
            got += k
        return data[0], data[1]


def record_sim(fs, seconds):
    n = int(fs * seconds)
    t = np.arange(n) / fs
    rng = np.random.default_rng(0)
    acc = 0.05 * np.sin(2 * np.pi * 50 * t) + 0.01 * rng.standard_normal(n)
    mic = 0.02 * np.sin(2 * np.pi * 440 * t) + 0.005 * rng.standard_normal(n)
    return acc, mic


def spectrum(x, fs):
    x = x - x.mean()
    w = np.hanning(len(x))
    f = np.fft.rfftfreq(len(x), 1 / fs)
    a = np.abs(np.fft.rfft(x * w)) * 2 / w.sum()
    return f, a


def summary(name, x, unit, fs):
    f, a = spectrum(x, fs)
    pk = f[1:][np.argmax(a[1:])]
    print(f"{name}: rms={np.sqrt(np.mean((x - x.mean())**2)):.5g} {unit}  "
          f"peak={np.abs(x).max():.5g} {unit}  dominant={pk:.1f} Hz")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--dev", default="cDAQ1Mod1", help="module name from NI MAX / --list")
    ap.add_argument("--accel-ch", type=int, default=0)
    ap.add_argument("--mic-ch", type=int, default=1)
    ap.add_argument("--fs", type=float, default=FS_DEFAULT)
    ap.add_argument("--seconds", type=float, default=10)
    ap.add_argument("--accel-sens", type=float, default=10.0, help="mV/g from cal sheet")
    ap.add_argument("--mic-sens", type=float, default=50.0, help="mV/Pa from cal sheet")
    ap.add_argument("--mic-no-iepe", action="store_true",
                    help="mic has its own powered preamp (no IEPE from the 9234)")
    ap.add_argument("--chunk", type=int, default=4096)
    ap.add_argument("--out", default=None, help=".npz output path")
    ap.add_argument("--plot", action="store_true")
    a = ap.parse_args()

    if a.list:
        return list_devices()
    t0 = time.time()
    if a.simulate:
        acc, mic = record_sim(a.fs, a.seconds)
    else:
        acc, mic = record_hw(a.dev, a.accel_ch, a.mic_ch, a.fs, a.seconds,
                             a.accel_sens, a.mic_sens, not a.mic_no_iepe, a.chunk)
    summary("accel", acc, "g", a.fs)
    summary("mic  ", mic, "Pa", a.fs)
    if a.out:
        np.savez(a.out, accel_g=acc, mic_pa=mic, fs=a.fs, t_start=t0)
        print("saved", a.out)
    if a.plot:
        import matplotlib.pyplot as plt
        t = np.arange(len(acc)) / a.fs
        fig, ax = plt.subplots(2, 2, figsize=(11, 6))
        for i, (x, n, u) in enumerate([(acc, "Accel", "g"), (mic, "Mic", "Pa")]):
            ax[i, 0].plot(t, x, lw=.5); ax[i, 0].set_ylabel(f"{n} [{u}]"); ax[i, 0].set_xlabel("s")
            f, s = spectrum(x, a.fs)
            ax[i, 1].semilogy(f, s + 1e-12, lw=.5); ax[i, 1].set_xlabel("Hz")
        plt.tight_layout(); plt.show()


if __name__ == "__main__":
    main()
