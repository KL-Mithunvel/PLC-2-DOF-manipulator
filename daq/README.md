# Sound + vibration with an NI 9234

Standalone tools to record, view and analyse **vibration** and **sound** of the arm.
They don't need the PLC or the rest of this repo.

| Part | Item |
|---|---|
| DAQ | NI 9234 (4 ch, 24-bit, IEPE 2 mA) in a cDAQ chassis |
| Vibration | PCB 352C03 accelerometer (IEPE) |
| Sound | Microtech Gefell microphone (check the powering note below) |

Every tool has a `--simulate` mode, so you can try everything with no hardware.

## 1. Requirements

- Windows 10/11, 64-bit
- **Python 3.9 or newer, 64-bit** (check: `python --version`)
- **NI-DAQmx driver** (needed only for real hardware)
- Python packages: `numpy`, `matplotlib`, `nidaqmx` (listed in `daq/requirements.txt`)

## 2. Setup

Run these in Git Bash (or PowerShell) from the repo root.

```bash
# 1. Python environment (skip if .venv already exists)
python -m venv .venv
source .venv/Scripts/activate        # PowerShell: .venv\Scripts\Activate.ps1

# 2. Python packages
pip install -r daq/requirements.txt

# 3. NI-DAQmx driver (needs admin approval, then REBOOT)
winget install NI.ni-daqmx
```

Or download the driver manually from ni.com/downloads (search "NI-DAQmx").

### Check everything automatically

```bash
bash daq/check_setup.sh          # report only
bash daq/check_setup.sh --fix    # also pip-installs missing Python packages
```

It checks, in order:
1. Python version (>= 3.9) and that it is 64-bit
2. `numpy`, `matplotlib`, `nidaqmx` are installed
3. the NI-DAQmx driver works and lists connected devices (looks for the 9234)
4. a simulator run of the logger and analysis

`[FAIL]` means fix it before continuing. `[WARN]` is fine if you only want simulation
(for example, no hardware connected). The script exits non-zero on any failure.

## 3. Wiring

1. Slot the NI 9234 into the cDAQ chassis, connect the chassis to the PC (USB).
2. Open **NI MAX**, expand *Devices and Interfaces*, find the module name
   (for example `cDAQ1Mod1`). This is the `--dev` value. Or run `python -m daq.acquire --list`.
3. Accelerometer (352C03) to **ai0**, microphone to **ai1** (BNC). Change with `--accel-ch` / `--mic-ch`.

**Microphone powering:** the 9234 gives 2 mA IEPE power, which is the default.
If your microphone/preamp has its own supply, add `--mic-no-iepe`. Powering it wrongly can
damage it, so check the datasheet first.

**Sensitivities:** take them from the calibration sheets. The defaults (10 mV/g, 50 mV/Pa) are
placeholders and give wrong numbers.

## 4. Running

All commands from the repo root. Add `--simulate` to any of them to run without hardware.
Add your settings: `--dev cDAQ1Mod1 --accel-sens <mV/g> --mic-sens <mV/Pa>`.

| Goal | Command |
|---|---|
| Live waveform + spectrum | `python -m daq.live` |
| Record until Ctrl+C | `python -m daq.logger --out logs/run1 --note "arm idle"` |
| Record for N seconds | `python -m daq.logger --out logs/run1 --seconds 30` |
| Analyse a recording | `python -m daq.analyze logs/run1 --plot` |
| One-shot fixed capture | `python -m daq.acquire --seconds 10 --out logs/run1.npz --plot` |

Example session:

```bash
python -m daq.live --dev cDAQ1Mod1 --accel-sens 10.2 --mic-sens 48
python -m daq.logger --dev cDAQ1Mod1 --accel-sens 10.2 --mic-sens 48 --out logs/idle --note "arm idle"
python -m daq.logger --dev cDAQ1Mod1 --accel-sens 10.2 --mic-sens 48 --out logs/moving --note "both axes moving"
python -m daq.analyze logs/idle
python -m daq.analyze logs/moving --plot
```

### Options (common to live / logger)

| Option | Default | Meaning |
|---|---|---|
| `--dev` | `cDAQ1Mod1` | module name from NI MAX |
| `--accel-ch`, `--mic-ch` | 0, 1 | channels used |
| `--fs` | 25600 | sample rate in Hz. The 9234 only supports 51200/n (n = 1..256) |
| `--accel-sens` | 10 | accelerometer sensitivity, mV/g |
| `--mic-sens` | 50 | microphone sensitivity, mV/Pa |
| `--mic-no-iepe` | off | don't supply IEPE power to the microphone |
| `--simulate` | off | fake data, no hardware |

## 5. Output files

The logger writes two files per recording:
- `<out>.f32`: interleaved little-endian float32 samples, columns = accel [g], mic [Pa]
- `<out>.json`: sample rate, sample count, start time, note, sensitivities

Load in Python:

```python
from daq.analyze import load
accel_g, mic_pa, meta = load("logs/run1")
```

`daq.analyze` prints RMS, peak, crest factor, kurtosis, dominant frequency, band RMS,
dB SPL / dBA and 1/3-octave levels. `--plot` adds a spectrogram and spectral density.
Change the band with `--band 10 500`.

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| `DaqNotFoundError` | NI-DAQmx driver not installed (`winget install NI.ni-daqmx`), then reboot |
| `DaqError -200090` / "Failed to retrieve error description" | reboot after the driver install |
| `--list` prints nothing | chassis/module not detected: check USB, reseat the module, look in NI MAX |
| Readings look wrong by a constant factor | wrong `--accel-sens` / `--mic-sens` |
| Accelerometer reads ~0 or railed | IEPE not powered: check cable/connection, see NI MAX test panel |
| `ModuleNotFoundError` | activate the venv and run `pip install -r daq/requirements.txt` |
| Live window sluggish | lower `--fs` or raise `--chunk` |

## 7. Files

- `source.py`: hardware source + simulator (shared)
- `live.py`, `logger.py`, `analyze.py`, `acquire.py`: the tools
- `check_setup.sh`: environment check
- `requirements.txt`: Python packages
