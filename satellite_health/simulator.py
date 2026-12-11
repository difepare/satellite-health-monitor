"""Generador de telemetría SIMULADA de una hora, reproducible con semilla.

No son datos reales de ningún satélite: sirven para ejercitar y probar las reglas.
"""

import random
from datetime import datetime, timedelta

import pandas as pd

COLUMNS = [
    "timestamp",
    "battery_percent",
    "power_consumption_watts",
    "internal_temp_c",
    "panel_temp_c",
    "link_signal_quality_db",
    "link_latency_ms",
    "packet_loss_percent",
    "cpu_usage_percent",
]

START = datetime(2026, 8, 6, 12, 0, 0)

# Límites físicos plausibles: evitan valores imposibles (batería > 100 %, pérdida < 0 %...).
LIMITS = {
    "cpu": (0, 100),
    "power": (10, 120),
    "temp_int": (-10, 90),
    "temp_panel": (-30, 100),
    "signal": (-100, -40),
    "latency": (10, 300),
    "loss": (0, 20),
    "battery": (0, 100),
}


def _clamp(name: str, value: float) -> float:
    lo, hi = LIMITS[name]
    return min(hi, max(lo, value))


def simulate(seed: int = 42, minutes: int = 60) -> pd.DataFrame:
    """Tramos: normal (0-15), carga (16-25), enlace degradado (26-35),
    doble estrés (36-45), recuperación (46+)."""
    rng = random.Random(seed)
    u = rng.uniform

    s = {
        "battery": 92.0,
        "power": 35.0,
        "temp_int": 28.0,
        "temp_panel": 25.0,
        "signal": -55.0,
        "latency": 45.0,
        "loss": 0.2,
        "cpu": 25.0,
    }
    rows = []
    for minute in range(minutes):
        if 16 <= minute <= 25:  # carga de trabajo
            s["cpu"] += u(1.5, 3.0)
            s["power"] += u(1.0, 2.5)
            s["temp_int"] += u(0.4, 1.0)
            s["battery"] -= u(0.6, 1.0)
        elif 26 <= minute <= 35:  # degradación de enlace
            s["signal"] -= u(0.8, 1.6)
            s["latency"] += u(4, 10)
            s["loss"] += u(0.2, 0.6)
            s["battery"] -= u(0.2, 0.4)
        elif 36 <= minute <= 45:  # doble estrés
            s["cpu"] += u(0.5, 1.2)
            s["temp_int"] += u(0.3, 0.8)
            s["signal"] -= u(0.3, 0.8)
            s["latency"] += u(2, 6)
            s["loss"] += u(0.1, 0.4)
            s["battery"] -= u(0.5, 0.9)
        elif minute >= 46:  # recuperación
            s["cpu"] -= u(1.5, 3.0)
            s["power"] -= u(1.0, 2.0)
            s["temp_int"] -= u(0.4, 0.9)
            s["signal"] += u(0.8, 1.5)
            s["latency"] -= u(4, 9)
            s["loss"] -= u(0.2, 0.5)
            s["battery"] -= u(0.05, 0.15)
        else:  # normal
            s["cpu"] += u(-1.0, 1.0)
            s["power"] += u(-1.0, 1.0)
            s["temp_int"] += u(-0.3, 0.3)
            s["temp_panel"] += u(-0.5, 0.8)
            s["signal"] += u(-0.4, 0.4)
            s["latency"] += u(-2, 2)
            s["loss"] += u(-0.1, 0.1)
            s["battery"] -= u(0.05, 0.12)

        for name in s:
            s[name] = _clamp(name, s[name])

        rows.append(
            [
                (START + timedelta(minutes=minute)).isoformat(timespec="seconds"),
                round(s["battery"], 2),
                round(s["power"], 2),
                round(s["temp_int"], 2),
                round(s["temp_panel"], 2),
                round(s["signal"], 2),
                round(s["latency"], 2),
                round(s["loss"], 2),
                round(s["cpu"], 2),
            ]
        )
    return pd.DataFrame(rows, columns=COLUMNS)
