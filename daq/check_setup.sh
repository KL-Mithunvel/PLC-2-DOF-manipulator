#!/usr/bin/env bash
# Checks everything needed for the sound + vibration tools. Run from anywhere:
#   bash daq/check_setup.sh            (Git Bash on Windows, or any bash)
#   bash daq/check_setup.sh --fix      (also pip-installs missing Python packages)
cd "$(dirname "$0")/.." || exit 1
FIX=0; [ "$1" = "--fix" ] && FIX=1
PASS=0; FAIL=0; WARN=0
ok()   { echo "  [ OK ] $*"; PASS=$((PASS+1)); }
bad()  { echo "  [FAIL] $*"; FAIL=$((FAIL+1)); }
warn() { echo "  [WARN] $*"; WARN=$((WARN+1)); }

# pick python: project venv first, then PATH
if   [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe; SRC=".venv"
elif [ -x .venv/bin/python ];         then PY=.venv/bin/python;         SRC=".venv"
elif command -v python  >/dev/null;   then PY=python;  SRC="system PATH"
elif command -v python3 >/dev/null;   then PY=python3; SRC="system PATH"
else PY=""; fi

echo "1. Python"
if [ -z "$PY" ]; then
  bad "Python not found. Install 3.9+ from python.org (tick 'Add to PATH')."
else
  VER=$($PY -c 'import sys;print("%d.%d.%d"%sys.version_info[:3])')
  if $PY -c 'import sys;sys.exit(0 if sys.version_info>=(3,9) else 1)'; then
    ok "Python $VER ($SRC)"
  else
    bad "Python $VER is too old, need 3.9 or newer"
  fi
  $PY -c 'import struct,sys;sys.exit(0 if struct.calcsize("P")==8 else 1)' \
    && ok "64-bit Python" || bad "32-bit Python: NI-DAQmx needs 64-bit"
fi

echo "2. Python packages"
if [ -n "$PY" ]; then
  for pkg in numpy matplotlib nidaqmx; do
    if $PY -c "import $pkg" 2>/dev/null; then
      ok "$pkg $($PY -c "import importlib.metadata as m;print(m.version('$pkg'))")"
    elif [ $FIX -eq 1 ]; then
      echo "  installing $pkg ..."; $PY -m pip install -q -r daq/requirements.txt
      $PY -c "import $pkg" 2>/dev/null && ok "$pkg installed" || bad "$pkg still missing"
    else
      bad "$pkg missing -> $PY -m pip install -r daq/requirements.txt  (or rerun with --fix)"
    fi
  done
fi

echo "3. NI-DAQmx driver and hardware"
if [ -n "$PY" ] && $PY -c "import nidaqmx" 2>/dev/null; then
  OUT=$($PY - <<'PYEOF' 2>&1
import nidaqmx.system as s
try:
    ds = list(s.System.local().devices)
except Exception as e:
    print("ERR", type(e).__name__, str(e).splitlines()[0] if str(e) else ""); raise SystemExit
print("DRV", s.System.local().driver_version)
for d in ds: print("DEV", d.name, d.product_type)
PYEOF
)
  if echo "$OUT" | grep -q '^ERR DaqNotFoundError'; then
    bad "NI-DAQmx driver not installed -> winget install NI.ni-daqmx  (then reboot)"
  elif echo "$OUT" | grep -q '^ERR'; then
    bad "driver error: $(echo "$OUT" | grep '^ERR')  -> reboot after installing the driver"
  else
    echo "$OUT" | grep '^DRV' | sed 's/^DRV/  [ OK ] NI-DAQmx driver version/' && PASS=$((PASS+1))
    DEVS=$(echo "$OUT" | grep '^DEV' | sed 's/^DEV //')
    if [ -z "$DEVS" ]; then
      warn "no NI devices found: connect the chassis + NI 9234 (simulate mode still works)"
    else
      echo "$DEVS" | while read -r l; do echo "         device: $l"; done
      echo "$DEVS" | grep -q 9234 && ok "NI 9234 found" || warn "devices found but none is a 9234"
    fi
  fi
else
  warn "skipped (nidaqmx Python package missing)"
fi

echo "4. Simulator smoke test (no hardware needed)"
if [ -n "$PY" ] && $PY -c "import numpy" 2>/dev/null; then
  TMP="$(mktemp -u)_daqcheck"
  if $PY -m daq.logger --simulate --seconds 1 --out "$TMP" >/dev/null 2>&1 \
     && $PY -m daq.analyze "$TMP" 2>/dev/null | grep -q "dominant=50"; then
    ok "logger + analyze work (found the 50 Hz simulated tone)"
  else
    bad "simulator test failed: run  $PY -m daq.logger --simulate --seconds 1 --out x  to see the error"
  fi
  rm -f "$TMP".f32 "$TMP".json
fi

echo
echo "Result: $PASS ok, $WARN warning(s), $FAIL failure(s)"
[ $FAIL -eq 0 ]
