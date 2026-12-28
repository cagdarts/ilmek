"""Every sound keeps the device format and the limits in CODEX_BRIEF.md."""
import wave
from pathlib import Path
import numpy as np
for f in sorted((Path(__file__).resolve().parent.parent / "build").glob("*.wav")):
    w = wave.open(str(f)); assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (44100, 1, 2), f
    x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768; s = len(x) / 44100
    if f.stem == "music": assert 20 <= s <= 60 and abs(x[0] - x[-1]) < .02, (f, s)
    else: assert s <= 1.2 and abs(x[0]) < .005 and abs(x[-1]) < .005, (f, s, x[0], x[-1])
    assert abs(x).max() <= .81, f
print("  ok   seslerin bicimi, suresi ve uclari sinirlar icinde")
