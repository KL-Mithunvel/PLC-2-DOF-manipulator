# Sound + vibration (NI 9234): status and what to check next

Tools are in `daq/` (see [daq/README.md](../daq/README.md)). Written and tested on the simulator
only, as of 2026-12-06. Nothing has run against real hardware yet.

## Where things stand

| Item | State |
|---|---|
| `daq/` code (source, live, logger, analyze, acquire) | done, simulator-tested, pushed |
| Python packages (numpy, matplotlib, nidaqmx 1.7.0) | installed in `.venv` |
| NI-DAQmx 26.5 driver | installed with `winget install NI.ni-daqmx` on 2026-12-06 |
| Reboot after the driver install | **pending** |
| NI chassis + NI 9234 connected | not yet |
| Real recordings | none |

Before the reboot, `python -m daq.acquire --list` failed with `DaqError -200090`
("Failed to retrieve error description"). Expected to clear after the reboot, not yet confirmed.

## After the reboot: check in this order

1. `bash daq/check_setup.sh` (use `--fix` if a Python package is missing).
   - Expected without hardware: only a `[WARN] no NI devices found`, no `[FAIL]`.
   - If the driver check still fails with -200090: open NI MAX, check the NI services are running,
     try repairing NI-DAQmx from NI Package Manager, then report it.
2. Connect the cDAQ chassis with the NI 9234 and run the script again. It should list the module and
   say `NI 9234 found`. Note the module name (for example `cDAQ1Mod1`) for `--dev`.
3. Open NI MAX, Self-Test the module, and use a test panel on ai0/ai1 to confirm IEPE excitation
   (accelerometer shows a DC bias around 8-12 V when the cable is fine).
4. `python -m daq.live --dev <module> --accel-sens <mV/g> --mic-sens <mV/Pa>`: tap the arm and
   speak/clap near the microphone and confirm both traces react.
5. Record a first pair of runs (arm idle, arm moving) with `daq.logger` and look at them with `daq.analyze`.

## Open points (to settle with the real parts)

- Microphone model and powering: the exact Gefell model and whether it needs `--mic-no-iepe` is not
  confirmed. Check the datasheet before connecting, powering it wrongly can damage it.
- Sensitivities: the 352C03 (mV/g) and microphone (mV/Pa) values must come from the calibration
  sheets. The defaults (10 and 50) are placeholders.
- Sample rate: 25.6 kHz default; the 9234 only allows 51200/n Hz.
- Not built yet: timestamp alignment with the PLC/shadow bag, vibration/sound features in fault
  detection, mounting position of the sensors on the arm.

See also [HARDWARE_TODO.md](HARDWARE_TODO.md).
