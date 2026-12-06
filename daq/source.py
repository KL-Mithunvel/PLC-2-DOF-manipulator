"""Block source for accelerometer + microphone: real NI 9234 or a simulator.

    with open_source(cfg) as src:
        for acc_g, mic_pa in src.blocks():   # numpy arrays, cfg.chunk samples each
            ...
"""
from dataclasses import dataclass
import time
import numpy as np


@dataclass
class Config:
    dev: str = "cDAQ1Mod1"
    accel_ch: int = 0
    mic_ch: int = 1
    fs: float = 25600.0
    chunk: int = 2560           # 0.1 s per block at 25.6 kHz
    accel_sens: float = 10.0    # mV/g   (cal sheet!)
    mic_sens: float = 50.0      # mV/Pa  (cal sheet!)
    mic_iepe: bool = True
    simulate: bool = False


class SimSource:
    def __init__(self, cfg):
        self.cfg = cfg
        self.rng = np.random.default_rng(0)
        self.n = 0

    def __enter__(self): return self
    def __exit__(self, *a): pass

    def blocks(self):
        c = self.cfg
        while True:
            t = (self.n + np.arange(c.chunk)) / c.fs
            self.n += c.chunk
            acc = 0.05 * np.sin(2 * np.pi * 50 * t) + 0.01 * self.rng.standard_normal(c.chunk)
            mic = 0.02 * np.sin(2 * np.pi * 440 * t) + 0.005 * self.rng.standard_normal(c.chunk)
            time.sleep(c.chunk / c.fs)      # real-time pacing
            yield acc, mic


class HwSource:
    def __init__(self, cfg):
        self.cfg = cfg
        self.task = None

    def __enter__(self):
        import nidaqmx
        from nidaqmx.constants import (AcquisitionType, AccelUnits, SoundPressureUnits,
                                       ExcitationSource)
        c = self.cfg
        t = nidaqmx.Task()
        t.ai_channels.add_ai_accel_chan(
            f"{c.dev}/ai{c.accel_ch}", name_to_assign_to_channel="accel",
            sensitivity=c.accel_sens, max_val=50.0, min_val=-50.0, units=AccelUnits.G,
            current_excit_source=ExcitationSource.INTERNAL, current_excit_val=0.002)
        t.ai_channels.add_ai_microphone_chan(
            f"{c.dev}/ai{c.mic_ch}", name_to_assign_to_channel="mic",
            units=SoundPressureUnits.PA, mic_sensitivity=c.mic_sens, max_snd_press_level=130.0,
            current_excit_source=(ExcitationSource.INTERNAL if c.mic_iepe else ExcitationSource.NONE),
            current_excit_val=0.002)
        t.timing.cfg_samp_clk_timing(c.fs, sample_mode=AcquisitionType.CONTINUOUS,
                                     samps_per_chan=int(c.fs * 10))   # 10 s driver buffer
        t.start()
        self.task = t
        return self

    def __exit__(self, *a):
        if self.task:
            self.task.close()

    def blocks(self):
        c = self.cfg
        while True:
            d = np.array(self.task.read(number_of_samples_per_channel=c.chunk, timeout=10.0))
            yield d[0], d[1]


def open_source(cfg):
    return SimSource(cfg) if cfg.simulate else HwSource(cfg)


def add_args(ap):
    ap.add_argument("--simulate", action="store_true")
    ap.add_argument("--dev", default="cDAQ1Mod1")
    ap.add_argument("--accel-ch", type=int, default=0)
    ap.add_argument("--mic-ch", type=int, default=1)
    ap.add_argument("--fs", type=float, default=25600.0)
    ap.add_argument("--chunk", type=int, default=2560)
    ap.add_argument("--accel-sens", type=float, default=10.0, help="mV/g from cal sheet")
    ap.add_argument("--mic-sens", type=float, default=50.0, help="mV/Pa from cal sheet")
    ap.add_argument("--mic-no-iepe", action="store_true")


def cfg_from_args(a):
    return Config(a.dev, a.accel_ch, a.mic_ch, a.fs, a.chunk, a.accel_sens, a.mic_sens,
                  not a.mic_no_iepe, a.simulate)
