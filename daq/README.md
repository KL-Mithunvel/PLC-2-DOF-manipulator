# Vibration + sound with NI 9234

Hardware: NI 9234 (4-ch, 24-bit, IEPE 2 mA), PCB 352C03 accelerometer, Microtech Gefell mic.

Setup
1. Install NI-DAQmx driver (ni.com), then `pip install nidaqmx numpy matplotlib`.
2. Open NI MAX, note the module name (e.g. `cDAQ1Mod1`), or run `python -m daq.acquire --list`.
3. Wiring: 352C03 -> BNC to ai0 (IEPE on). Mic -> ai1.
4. Put calibration-sheet sensitivities in `--accel-sens` (mV/g) and `--mic-sens` (mV/Pa).
