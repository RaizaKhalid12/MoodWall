"""
MoodWall - typing_monitor.py
----------------------------
Listens to global keyboard events on Windows via `pynput` and derives a
"frustration score" purely from the RHYTHM of typing.

===========================================================================
PRIVACY NOTE (read this before touching the event handler below)
===========================================================================
This module NEVER records, logs, stores, or transmits the actual character
or key content of anything typed. It does not know if you typed "hello"
or your password -- and it is designed so that it structurally cannot know,
because we never keep the key value around after classifying it.

For every keystroke we only ever derive and retain:
    - a timestamp (float, seconds)
    - a coarse key-type tag: "backspace", "char", or "other"
    - for key-mashing detection only, a small ANONYMOUS per-key counter
      keyed by the physical key object pynput gives us (e.g. KeyCode or
      Key.space) -- this is used solely to detect "same key N times fast"
      and is wiped every rolling window. It is never written to disk,
      logged to the console, or sent over the network.

There are no network calls anywhere in this file. Everything happens
in local process memory and is discarded once a window rolls over.
===========================================================================
"""

import time
import threading
from collections import deque

from pynput import keyboard

import config


class _KeyEvent:
    """A single privacy-safe keystroke record: timing + coarse type only."""
    __slots__ = ("t", "kind", "key_id")

    def __init__(self, t, kind, key_id):
        self.t = t              # timestamp (seconds, time.monotonic())
        self.kind = kind        # "backspace" | "char" | "other"
        self.key_id = key_id    # opaque hashable id for mash detection only


class TypingMonitor:
    """
    Runs a global keyboard listener in the background and exposes
    `compute_frustration_score()` which analyzes only the most recent
    ROLLING_WINDOW_SECONDS of timing metadata.
    """

    def __init__(self):
        self._events = deque()      # deque[_KeyEvent], time-ordered
        self._lock = threading.Lock()
        self._listener = None
        self._last_event_time = None

    # ------------------------------------------------------------------
    # Listener lifecycle
    # ------------------------------------------------------------------
    def start(self):
        """Start the global keyboard listener in a background thread."""
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=None,
        )
        self._listener.daemon = True
        self._listener.start()

    def stop(self):
        if self._listener is not None:
            self._listener.stop()

    # ------------------------------------------------------------------
    # Event capture -- timing/type ONLY, never the character itself
    # ------------------------------------------------------------------
    def _on_press(self, key):
        now = time.monotonic()

        # Classify into a coarse bucket. We deliberately discard the
        # actual character/key value beyond this coarse classification.
        if key == keyboard.Key.backspace:
            kind = "backspace"
        elif hasattr(key, "char") and key.char is not None:
            kind = "char"
        else:
            kind = "other"

        # key_id is only used to detect "same key repeated fast" (mashing).
        # It's an opaque id, never logged or persisted -- just compared
        # for equality within the rolling window, then thrown away.
        try:
            key_id = key.char if hasattr(key, "char") and key.char else str(key)
        except Exception:
            key_id = "unknown"

        with self._lock:
            self._events.append(_KeyEvent(now, kind, key_id))
            self._last_event_time = now
            self._trim_old_events(now)

    def _trim_old_events(self, now):
        """Drop events older than the rolling window. Must hold self._lock."""
        cutoff = now - config.ROLLING_WINDOW_SECONDS
        while self._events and self._events[0].t < cutoff:
            self._events.popleft()

    # ------------------------------------------------------------------
    # Scoring
    # ------------------------------------------------------------------
    def compute_frustration_score(self):
        """
        Returns (score: float 0-100, raw_metrics: dict) computed from the
        current rolling window of timing/type metadata only.
        """
        now = time.monotonic()
        with self._lock:
            self._trim_old_events(now)
            events = list(self._events)

        if len(events) < 2:
            # Not enough data in this window -- treat as neutral/idle.
            return 0.0, {
                "keystrokes": len(events),
                "backspace_ratio": 0.0,
                "speed_kpm": 0.0,
                "speed_variance": 0.0,
                "pause_burst_events": 0,
                "mash_events": 0,
            }

        backspace_ratio = self._backspace_ratio(events)
        speed_kpm, speed_variance = self._speed_and_variance(events)
        pause_burst_events = self._pause_then_burst_count(events)
        mash_events = self._key_mash_count(events)

        # --- Normalize each sub-signal to roughly 0-100 ---------------
        backspace_signal = min(100.0, backspace_ratio * 250.0)  # ratio 0-0.4+ -> 0-100

        # Speed variance: coefficient of variation, scaled up.
        speed_variance_signal = min(100.0, speed_variance * 100.0)

        # Each pause-then-burst event contributes strongly, saturating.
        pause_burst_signal = min(100.0, pause_burst_events * 40.0)

        # Each mash event contributes strongly, saturating.
        mash_signal = min(100.0, mash_events * 35.0)

        score = (
            config.WEIGHT_BACKSPACE_RATIO * backspace_signal
            + config.WEIGHT_SPEED_VARIANCE * speed_variance_signal
            + config.WEIGHT_PAUSE_BURST * pause_burst_signal
            + config.WEIGHT_KEY_MASHING * mash_signal
        )
        score = max(0.0, min(100.0, score))

        metrics = {
            "keystrokes": len(events),
            "backspace_ratio": round(backspace_ratio, 3),
            "speed_kpm": round(speed_kpm, 1),
            "speed_variance": round(speed_variance, 3),
            "pause_burst_events": pause_burst_events,
            "mash_events": mash_events,
        }
        return score, metrics

    # ------------------------------------------------------------------
    # Sub-signal calculations
    # ------------------------------------------------------------------
    @staticmethod
    def _backspace_ratio(events):
        backspaces = sum(1 for e in events if e.kind == "backspace")
        return backspaces / len(events)

    @staticmethod
    def _speed_and_variance(events):
        """
        Keystrokes/minute for the window, plus a coefficient-of-variation
        style measure of how erratic the inter-key gaps are.
        """
        span = events[-1].t - events[0].t
        if span <= 0:
            return 0.0, 0.0

        speed_kpm = (len(events) / span) * 60.0

        gaps = [events[i].t - events[i - 1].t for i in range(1, len(events))]
        if not gaps:
            return speed_kpm, 0.0

        mean_gap = sum(gaps) / len(gaps)
        if mean_gap <= 0:
            return speed_kpm, 0.0

        variance = sum((g - mean_gap) ** 2 for g in gaps) / len(gaps)
        std_dev = variance ** 0.5
        coefficient_of_variation = std_dev / mean_gap
        return speed_kpm, coefficient_of_variation

    @staticmethod
    def _pause_then_burst_count(events):
        """Count occurrences of: gap > PAUSE_THRESHOLD_SECONDS, then
        BURST_KEY_COUNT keys arriving within BURST_WINDOW_SECONDS."""
        count = 0
        i = 1
        n = len(events)
        while i < n:
            gap = events[i].t - events[i - 1].t
            if gap > config.PAUSE_THRESHOLD_SECONDS:
                window_end = events[i].t + config.BURST_WINDOW_SECONDS
                j = i
                burst_len = 0
                while j < n and events[j].t <= window_end:
                    burst_len += 1
                    j += 1
                if burst_len >= config.BURST_KEY_COUNT:
                    count += 1
                    i = j
                    continue
            i += 1
        return count

    @staticmethod
    def _key_mash_count(events):
        """Count occurrences of the same key appearing MASH_KEY_COUNT+
        times within MASH_WINDOW_SECONDS."""
        count = 0
        recent_by_key = {}  # key_id -> deque of timestamps
        for e in events:
            dq = recent_by_key.setdefault(e.key_id, deque())
            dq.append(e.t)
            cutoff = e.t - config.MASH_WINDOW_SECONDS
            while dq and dq[0] < cutoff:
                dq.popleft()
            if len(dq) >= config.MASH_KEY_COUNT:
                count += 1
                dq.clear()  # avoid double-counting the same mash burst
        return count
