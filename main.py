"""
MoodWall - main.py
==============================================================================
PRIVACY & ETHICS NOTICE (please read)
==============================================================================
MoodWall watches HOW you type, never WHAT you type.

    - No keystroke content (letters, words, passwords, anything you actually
      typed) is ever stored, logged, printed, or transmitted.
    - The only data retained -- and only in RAM, only for a short rolling
      window of a few seconds to a couple of minutes -- is:
          * keystroke TIMESTAMPS
          * a coarse KEY-TYPE tag ("backspace" / "char" / "other")
          * an opaque, in-memory-only key identifier used solely to detect
            "the same key pressed repeatedly, fast" (key mashing). This
            identifier is never logged, displayed, or written anywhere.
    - This is enforced structurally in typing_monitor.py: the event capture
      code path discards character content immediately after classifying it
      into a coarse bucket. See the PRIVACY NOTE at the top of that file.
    - Everything runs 100% locally on your machine. There are NO network
      calls anywhere in this application -- no telemetry, no analytics, no
      cloud sync. You can verify this yourself: grep the codebase for
      "socket", "requests", "urllib", "http" -- you won't find any outbound
      network usage.
    - Generated wallpaper images are just abstract art derived from a
      numeric mood score; they contain no trace of anything you typed.

MoodWall is a mood-aware ambient display, not a keylogger, and it is
deliberately built so it CANNOT function as one.
==============================================================================

WHAT THIS FILE DOES
--------------------
Wires the four modules together:
    typing_monitor    -> frustration score from keystroke rhythm
    mood_classifier   -> frustration score -> stable mood (with hysteresis)
    wallpaper_generator -> mood -> generative abstract PNG
    wallpaper_setter  -> PNG -> actual Windows desktop wallpaper

Runs the typing monitor's listener in the background (started once) and,
every EVALUATION_INTERVAL_SECONDS, evaluates the current mood and updates
the wallpaper only if the mood actually changed.
"""

import sys
import time
import traceback

import config
from typing_monitor import TypingMonitor
from mood_classifier import MoodClassifier
from wallpaper_generator import generate_wallpaper
from wallpaper_setter import set_wallpaper


def _log(message):
    timestamp = time.strftime(config.LOG_TIMESTAMP_FORMAT)
    print(f"[{timestamp}] {message}")


def main():
    _log("MoodWall starting...")
    _log(f"DEMO_MODE = {config.DEMO_MODE}")
    _log(f"Evaluation interval: {config.EVALUATION_INTERVAL_SECONDS}s | "
         f"Rolling window: {config.ROLLING_WINDOW_SECONDS}s | "
         f"Hysteresis: {config.MOOD_HYSTERESIS_SECONDS}s")
    _log("Privacy: no keystroke content is ever logged or stored. "
         "Timing/key-type metadata only. No network calls. All local.")

    monitor = TypingMonitor()
    classifier = MoodClassifier()

    try:
        monitor.start()
    except Exception as e:
        _log(f"ERROR: could not start keyboard listener: {e}")
        _log("On Windows, global keyboard hooks may require running your "
             "terminal as Administrator. Try again from an elevated prompt.")
        sys.exit(1)

    _log("Keyboard rhythm monitor started (background thread).")

    current_mood = None  # force an initial wallpaper on first evaluation

    try:
        while True:
            time.sleep(config.EVALUATION_INTERVAL_SECONDS)

            score, metrics = monitor.compute_frustration_score()
            mood = classifier.classify(score, metrics)

            _log(
                f"frustration_score={score:5.1f}  mood={mood:<11} "
                f"keystrokes={metrics['keystrokes']:<3} "
                f"backspace_ratio={metrics['backspace_ratio']:.2f} "
                f"speed_kpm={metrics['speed_kpm']:.1f} "
                f"speed_variance={metrics['speed_variance']:.2f} "
                f"pause_bursts={metrics['pause_burst_events']} "
                f"mash_events={metrics['mash_events']}"
            )

            if mood != current_mood:
                _log(f"Mood changed: {current_mood} -> {mood}. "
                     f"Regenerating wallpaper...")
                try:
                    image_path = generate_wallpaper(mood)
                    set_wallpaper(image_path)
                    _log(f"Wallpaper updated -> {image_path}")
                    current_mood = mood
                except Exception:
                    _log("ERROR while generating/setting wallpaper:")
                    traceback.print_exc()

    except KeyboardInterrupt:
        _log("Stopping MoodWall (Ctrl+C received)...")
    finally:
        monitor.stop()
        _log("MoodWall stopped.")


if __name__ == "__main__":
    main()
