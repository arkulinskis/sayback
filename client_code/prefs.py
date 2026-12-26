"""How this person likes to drive with a lesson. Kept in the browser (state.store), set while parked, used by the
player (theme/assets/sb-player.js), Components/TripSetup, the library and the lesson page.

    sb.trip   minutes in this trip, 0 = the whole lesson        sb.speed  0.75 to 1.3
    sb.think  seconds added to (or taken from) each silence     sb.pass   two people in the car
    sb.wheel  what the car's next / previous buttons do: "phrase", "ten" or "lesson"
"""
from . import state

TRIP_MIN, TRIP_MAX = 5, 90
THINKS = (-2, 0, 2, 4, 6)
SPEEDS = (0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.3)
WHEELS = ("phrase", "ten", "lesson")
CARRY: dict = {"minutes": 0.0}      # what's left of a trip when a lesson ends in the middle of it


def _num(key, default):
    try:
        return float(state.store_get(key, default) or 0)
    except (TypeError, ValueError):
        return float(default)


def trip():
    v = int(_num("sb.trip", 0))
    return max(TRIP_MIN, min(TRIP_MAX, v)) if v > 0 else 0


def think():
    v = int(_num("sb.think", 0))
    return v if v in THINKS else 0


def speed():
    v = round(_num("sb.speed", 1), 2)
    return v if v in SPEEDS else 1.0


def passenger():
    return bool(state.store_get("sb.pass", False))


def wheel():
    v = state.store_get("sb.wheel", "phrase")
    return v if v in WHEELS else "phrase"


def save(key, value):
    state.store_set("sb." + key, value)


def next_speed(step):
    v = speed()
    i = SPEEDS.index(v) + step
    return SPEEDS[max(0, min(len(SPEEDS) - 1, i))]
