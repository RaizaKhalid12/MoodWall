<<<<<<< HEAD
# MoodWall

MoodWall is a Windows desktop app that watches the **rhythm** of your typing —
not the content — and quietly changes your desktop wallpaper to reflect
whether you seem calm, focused, frustrated, or just typing normally.

It never sees what you type. It only sees *how* you type: how fast, how
erratic, how much you're hitting backspace, whether you paused and then
slammed out a burst of keys, whether you're mashing the same key. From that
rhythm it derives a "frustration score" (0–100), maps it to a mood, and
generates a fresh piece of abstract generative art for your desktop.

## What it does

1. **Listens** to keystroke *timing* globally in the background (`pynput`).
2. **Scores** a rolling window of that timing data for four behaviors:
   backspace ratio, typing-speed variance, pause-then-burst typing, and
   key-mashing.
3. **Classifies** the score into a mood — `Calm`, `Focused`, `Frustrated`,
   or `Neutral` — with hysteresis so it doesn't flicker between moods.
4. **Generates** a new 1920×1080 abstract wallpaper matching that mood
   (Pillow), with a little randomness so it's never the exact same image
   twice.
5. **Sets** it as your actual Windows desktop wallpaper via the Win32
   `SystemParametersInfoW` API.

| Mood | Look |
|---|---|
| Calm | Soft, slow gradients in cool blues/greens with drifting soft blobs |
| Focused | Minimal, muted, low-contrast geometric grid and shapes |
| Frustrated | Sharp jagged shards, warm/red tones, high contrast |
| Neutral | Gentle diagonal banded pattern, muted neutral tones |

## Requirements

- Windows 10 or 11
- Python 3.9+
- Packages in `requirements.txt`

## Install

```powershell
pip install -r requirements.txt
```

## Run

```powershell
python main.py
```

**Important:** global keyboard listening on Windows sometimes requires
elevated permissions, especially if you're typing into apps running as
Administrator (Windows won't let a non-elevated hook see keys sent to an
elevated window). If you see a permissions error or the frustration score
never moves, **re-run your terminal "as Administrator"** and try again.

By default the app runs in `DEMO_MODE` (see `config.py`), which shortens
all the timing windows so you can see it react in ~10–20 seconds instead of
minutes — handy for testing or recording a demo. Set `DEMO_MODE = False`
in `config.py` for realistic day-to-day use (30–60s evaluation cycle,
20s hysteresis).

While running, the console prints a live line every evaluation cycle:

```
[14:32:07] frustration_score= 62.4  mood=Frustrated keystrokes=41 backspace_ratio=0.29 speed_kpm=210.5 speed_variance=1.12 pause_bursts=1 mash_events=2
```

Press `Ctrl+C` to stop.

## Files

| File | Purpose |
|---|---|
| `config.py` | All tunable constants in one place: demo mode, window durations, hysteresis, scoring weights, mood thresholds |
| `typing_monitor.py` | Global keyboard listener + frustration score computation (timing/metadata only) |
| `mood_classifier.py` | Frustration score → mood, with hysteresis to prevent flicker |
| `wallpaper_generator.py` | Mood → generated 1920×1080 PNG via Pillow |
| `wallpaper_setter.py` | PNG → actual Windows desktop wallpaper via `ctypes` + `SystemParametersInfoW` |
| `main.py` | Wires it all together; background monitor thread + periodic evaluation loop |

## Privacy, explained simply

MoodWall is built so it **cannot** function as a keylogger, not just
promised not to be one:

- The keyboard listener classifies every keystroke the instant it arrives
  into one of three coarse buckets — `backspace`, `char`, or `other` — and
  then **immediately discards the actual character**. The character value
  is never stored past that one line of code.
- The only things kept in memory (and only for a short rolling window,
  a few seconds to ~2 minutes depending on `config.py`) are: a timestamp,
  the coarse type tag, and — solely for detecting "same key pressed
  repeatedly fast" — an opaque per-key identifier that's never logged,
  displayed, or written to disk.
- Nothing is written to disk except the generated wallpaper images
  themselves, which are just abstract art — they contain no trace of
  anything you typed.
- **There are no network calls anywhere in this app.** No telemetry, no
  analytics, no cloud sync, nothing phones home. Everything runs entirely
  on your own machine.

You can verify all of this yourself — the whole thing is ~500 lines of
plain, readable Python across the files listed above, and `typing_monitor.py`
has a detailed comment block at the top explaining exactly what is and
isn't retained.

## Tuning it

Nearly everything you'd want to adjust lives at the top of `config.py`:
evaluation interval, rolling window length, pause/burst/mash thresholds,
the four frustration-score weights, mood score cutoffs, and the hysteresis
duration. Nothing requires touching the actual logic in the other modules.
=======
# MoodWall
>>>>>>> b52e1f0a984f378c1b94ca37c9317c4ba1bc4b13
