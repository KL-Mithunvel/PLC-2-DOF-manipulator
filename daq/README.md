# Vibration + sound with NI 9234

Hardware: NI 9234 (4-ch, 24-bit, IEPE 2 mA), PCB 352C03 accelerometer, Microtech Gefell mic.

Setup
1. Install NI-DAQmx driver (ni.com), then `pip install nidaqmx numpy matplotlib`.
2. Open NI MAX, note the module name (e.g. `cDAQ1Mod1`), or run `python -m daq.acquire --list`.
3. Wiring: 352C03 -> BNC to ai0 (IEPE on). Mic -> ai1.
4. Put calibration-sheet sensitivities in `--accel-sens` (mV/g) and `--mic-sens` (mV/Pa).

## Tools (all accept `--simulate`)
- `python -m daq.live` - live waveform + spectrum
- `python -m daq.logger --out logs/run1 --note "arm idle"` - stream to disk until Ctrl+C (`--seconds N` to stop)
- `python -m daq.analyze logs/run1 --plot` - RMS, crest, kurtosis, dominant Hz, band RMS, dB SPL/dBA, 1/3-octave, spectrogram
- `python -m daq.acquire` - one-shot fixed-length capture

Shared hardware/simulator code is in `daq/source.py`.
