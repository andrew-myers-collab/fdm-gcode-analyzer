"""Two time models. Both treat every move as starting and stopping at rest."""
import math


def feed_only_time(dist, feed):
    """Seconds at constant speed. dist in mm, feed in mm/min."""
    return dist / (feed / 60.0)


def accel_time(dist, feed, accel):
    """Seconds with constant acceleration (trapezoid or triangle profile)."""
    v = feed / 60.0
    if dist >= v * v / accel:
        return dist / v + v / accel
    return 2.0 * math.sqrt(dist / accel)
