"""User settings that survive power cycles (proposal A12 / C11)."""
from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Optional

RANGES = ("near", "medium", "far")
MODES = ("continuous", "warning")
SENSITIVITIES = ("low", "normal", "high")
SOUND_INTERVAL = (0.5, 2.0)  # multiplier on the time between beeps (the close-range burst is fixed)


@dataclass
class UserSettings:
    power: bool = True
    volume: int = 6  # 0..10
    range: str = "medium"  # near | medium | far
    mode: str = "continuous"  # continuous | warning
    warning_distance: float = 1.2
    sensitivity: str = "normal"  # low | normal | high: evidence needed before an obstacle is cued
    profile: str = "tone"  # tone | click | soft
    sound_interval: float = 1.0  # 0.5 = beeps twice as close together, 2.0 = twice as far apart
    report_off_path: bool = False
    logging: bool = False  # session logging is for the evaluation period only
    near_mode: bool = False  # hardware near mode where the sensor has it, plus close-range memory
    announce: bool = False  # say "Person ahead" / "Vehicle left" automatically when one appears
    # device fitting (caregiver): chest-mount height and tilt; None = profile default
    mount_height: Optional[float] = None
    mount_pitch: Optional[float] = None
    head_height: Optional[float] = None
    ear_height: Optional[float] = None
    fitting_checked: bool = False


class SettingsStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = threading.Lock()
        self.s = UserSettings()
        self.load()

    def load(self):
        try:
            data = json.loads(self.path.read_text())
            names = {f.name for f in fields(UserSettings)}
            self.s = UserSettings(**{k: v for k, v in data.items() if k in names})
        except FileNotFoundError:
            pass
        except Exception as e:
            print(f"[settings] could not read {self.path}: {e}; using defaults")
        self._sanitize()

    def _sanitize(self):
        s = self.s
        s.volume = int(min(10, max(0, s.volume)))
        if s.range not in RANGES:
            s.range = "medium"
        if s.mode not in MODES:
            s.mode = "continuous"
        if s.sensitivity not in SENSITIVITIES:
            s.sensitivity = "normal"
        try:
            v = float(s.sound_interval)
        except (TypeError, ValueError):
            v = 1.0
        s.sound_interval = round(min(SOUND_INTERVAL[1], max(SOUND_INTERVAL[0], v if v == v else 1.0)), 2)

    def save(self):
        with self._lock:
            self._sanitize()
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self.s), indent=2))
            os.replace(tmp, self.path)  # atomic: a power cut never leaves a half-written file

    def update(self, **kw):
        for k, v in kw.items():
            if hasattr(self.s, k):
                setattr(self.s, k, v)
        self.save()

    def to_dict(self):
        return asdict(self.s)
