"""
MoodWall - mood_classifier.py
------------------------------
Turns a frustration score (+ a couple of raw metrics) into one of four
moods: Calm, Focused, Frustrated, Neutral.

Includes hysteresis: a newly-requested mood must be the "winner" for at
least `hysteresis_seconds` of continuous evaluations before the classifier
actually reports the switch. This stops the wallpaper flickering back and
forth if the frustration score bounces around a threshold.
"""

import time

import config

CALM = "Calm"
FOCUSED = "Focused"
FRUSTRATED = "Frustrated"
NEUTRAL = "Neutral"


def _raw_mood_for_score(score, speed_kpm):
    """Pure function: given the instantaneous score/speed, what mood would
    we want *right now*, before hysteresis smoothing is applied?"""
    if score >= config.NEUTRAL_MAX:
        return FRUSTRATED
    if score <= config.CALM_MAX:
        return CALM
    if speed_kpm >= config.FOCUSED_MIN_SPEED_KPM and score <= config.FOCUSED_MAX_FRUSTRATION:
        return FOCUSED
    return NEUTRAL


class MoodClassifier:
    def __init__(self, hysteresis_seconds=None):
        # Allow override for demo mode / testing without touching config.py.
        self.hysteresis_seconds = (
            hysteresis_seconds
            if hysteresis_seconds is not None
            else config.MOOD_HYSTERESIS_SECONDS
        )
        self.current_mood = NEUTRAL
        self._candidate_mood = None
        self._candidate_since = None

    def classify(self, score, metrics):
        """
        Feed in the latest frustration score + metrics dict (from
        TypingMonitor.compute_frustration_score). Returns the current
        (hysteresis-smoothed) mood string.
        """
        raw_mood = _raw_mood_for_score(score, metrics.get("speed_kpm", 0.0))
        now = time.monotonic()

        if raw_mood == self.current_mood:
            # Already settled on this mood -- no candidate needed.
            self._candidate_mood = None
            self._candidate_since = None
            return self.current_mood

        if raw_mood != self._candidate_mood:
            # A new/different candidate mood just started being requested.
            self._candidate_mood = raw_mood
            self._candidate_since = now
            return self.current_mood

        # Same candidate mood as last time -- check how long it's persisted.
        persisted_for = now - self._candidate_since
        if persisted_for >= self.hysteresis_seconds:
            self.current_mood = raw_mood
            self._candidate_mood = None
            self._candidate_since = None

        return self.current_mood
