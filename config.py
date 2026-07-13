"""
MoodWall - config.py
--------------------
Central place for every tunable constant in the app. Nothing in the
logic modules should hardcode a number that a user might reasonably
want to tweak — it should live here instead.
"""

# ---------------------------------------------------------------------------
# DEMO MODE
# ---------------------------------------------------------------------------
# When True, all timing windows are compressed so you can see the app react
# in seconds instead of minutes -- good for testing and for recording a demo
# video. Set to False for realistic day-to-day use.
DEMO_MODE = True

# ---------------------------------------------------------------------------
# TYPING MONITOR WINDOWS
# ---------------------------------------------------------------------------
# How often (seconds) main.py wakes up, scores the recent typing window,
# and (maybe) regenerates the wallpaper.
EVALUATION_INTERVAL_SECONDS = 6 if DEMO_MODE else 45

# The rolling window of keystroke history used to compute the frustration
# score. Should generally be >= EVALUATION_INTERVAL_SECONDS so there's
# always enough data to score.
ROLLING_WINDOW_SECONDS = 15 if DEMO_MODE else 90

# A pause longer than this (seconds) followed by a rapid burst of keys
# counts as a "pause-then-burst" event.
PAUSE_THRESHOLD_SECONDS = 2.0

# A burst is BURST_KEY_COUNT keys arriving within BURST_WINDOW_SECONDS
# right after a qualifying pause.
BURST_WINDOW_SECONDS = 1.5
BURST_KEY_COUNT = 4

# "Key mashing": the same physical key pressed this many times within
# this many seconds counts as one mashing event.
MASH_KEY_COUNT = 3
MASH_WINDOW_SECONDS = 1.0

# ---------------------------------------------------------------------------
# FRUSTRATION SCORE WEIGHTS
# ---------------------------------------------------------------------------
# The frustration score (0-100) is a weighted sum of four normalized
# sub-signals, each independently scaled to roughly 0-100 before weighting.
# Tweak these to change how much each behavior matters. They don't need to
# sum to 1.0 -- the final score is clamped to [0, 100] regardless -- but
# keeping them summing to ~1.0 makes the output easier to reason about.
WEIGHT_BACKSPACE_RATIO = 0.35   # heavy backspacing -> frustration
WEIGHT_SPEED_VARIANCE = 0.20    # erratic speed -> frustration
WEIGHT_PAUSE_BURST = 0.20       # think-then-slam-keys pattern -> frustration
WEIGHT_KEY_MASHING = 0.25       # same key hammered repeatedly -> frustration

# ---------------------------------------------------------------------------
# MOOD CLASSIFICATION THRESHOLDS
# ---------------------------------------------------------------------------
# Frustration score cut points. Below CALM_MAX -> Calm, etc.
# Speed (keystrokes/minute) is also factored in by the classifier to
# distinguish "Focused" (fast + steady + low frustration) from
# "Neutral" (moderate, unremarkable typing).
CALM_MAX = 20
NEUTRAL_MAX = 45
FOCUSED_MIN_SPEED_KPM = 180     # keystrokes/minute considered "fast, in the zone"
FOCUSED_MAX_FRUSTRATION = 40    # focused mood requires frustration below this

# ---------------------------------------------------------------------------
# HYSTERESIS
# ---------------------------------------------------------------------------
# Minimum time (seconds) a new mood must be continuously requested before
# the app actually switches to it. Prevents flickering between moods every
# evaluation cycle. Shortened automatically in demo mode.
MOOD_HYSTERESIS_SECONDS = 8 if DEMO_MODE else 20

# ---------------------------------------------------------------------------
# WALLPAPER
# ---------------------------------------------------------------------------
WALLPAPER_WIDTH = 1920
WALLPAPER_HEIGHT = 1080

# Wallpapers are written here. %TEMP% is resolved at runtime via
# tempfile.gettempdir() so this works for any user account.
WALLPAPER_SUBFOLDER = "moodwall"

# ---------------------------------------------------------------------------
# LOGGING
# ---------------------------------------------------------------------------
LOG_TIMESTAMP_FORMAT = "%H:%M:%S"
