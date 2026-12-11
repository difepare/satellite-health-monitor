"""Detección de alertas: umbrales, tendencias y compuestas. Funciones puras sobre un DataFrame."""

from dataclasses import dataclass

import pandas as pd

from .rules import (
    BY_KEY,
    COMPOSITE_SEVERITY,
    POWER_HIGH_W,
    THRESHOLDS,
    TREND_RULES,
    TREND_SEVERITY,
    TREND_WINDOW,
    Threshold,
)


@dataclass(frozen=True)
class Alert:
    timestamp: pd.Timestamp
    kind: str
    severity: int  # 1 (precaución) a 5 (doble peligro)
    source: str  # "umbral" | "tendencia" | "compuesta"
    message: str


@dataclass(frozen=True)
class Episode:
    kind: str
    severity: int
    start: pd.Timestamp
    end: pd.Timestamp
    samples: int


def threshold_level(value: float, th: Threshold) -> str | None:
    """'crit', 'warn' o None. Los límites son estrictos, igual que en los scripts originales."""
    if th.low_is_bad:
        if value < th.crit:
            return "crit"
        if value < th.warn:
            return "warn"
    else:
        if value > th.crit:
            return "crit"
        if value > th.warn:
            return "warn"
    return None


def threshold_alerts(df: pd.DataFrame) -> list[Alert]:
    """Una alerta por métrica y registro, con el nivel más alto que corresponda."""
    out: list[Alert] = []
    for _, row in df.iterrows():
        for th in THRESHOLDS:
            value = row[th.column]
            level = threshold_level(value, th)
            if level is None:
                continue
            crit = level == "crit"
            out.append(
                Alert(
                    timestamp=row["timestamp"],
                    kind=f"{th.key}_{'CRITICO' if crit else 'PRECAUCION'}",
                    severity=th.crit_severity if crit else 1,
                    source="umbral",
                    message=f"{th.label}: {value:g} {th.unit}",
                )
            )
    return out


def trend_alerts(df: pd.DataFrame, window: int = TREND_WINDOW) -> list[Alert]:
    out: list[Alert] = []
    for i in range(window, len(df)):
        now, prev = df.iloc[i], df.iloc[i - window]
        for rule in TREND_RULES:
            delta = now[rule.column] - prev[rule.column]
            hit = delta <= rule.delta if rule.delta < 0 else delta >= rule.delta
            if hit:
                out.append(
                    Alert(
                        timestamp=now["timestamp"],
                        kind=rule.kind,
                        severity=TREND_SEVERITY,
                        source="tendencia",
                        message=f"{rule.label}: {delta:+.2f} en {window} min",
                    )
                )
    return out


def composite_flags(row: pd.Series) -> dict[str, bool]:
    """Los tres síndromes compuestos de un registro (usa los umbrales de precaución)."""
    b, c, t = BY_KEY["BATERIA"], BY_KEY["CPU"], BY_KEY["TEMP"]
    s, lat, loss = BY_KEY["SENAL"], BY_KEY["LATENCIA"], BY_KEY["LOSS"]
    return {
        "ESTRES_TERMICO": row[c.column] > c.warn and row[t.column] > t.warn,
        "ENLACE_DEGRADADO": (
            row[s.column] < s.warn and row[lat.column] > lat.warn and row[loss.column] > loss.warn
        ),
        "RIESGO_ENERGETICO": row[b.column] < b.warn and row["power_consumption_watts"] > POWER_HIGH_W,
    }


_COMPOSITE_TEXT = {
    "ESTRES_TERMICO": "CPU alta + temperatura alta",
    "ENLACE_DEGRADADO": "Señal débil + latencia alta + pérdida",
    "RIESGO_ENERGETICO": "Batería media/baja + consumo alto",
    "DOBLE_PELIGRO": "Estrés térmico y enlace degradado a la vez",
}


def composite_alerts(df: pd.DataFrame) -> list[Alert]:
    out: list[Alert] = []
    for _, row in df.iterrows():
        flags = composite_flags(row)
        kinds = [k for k, v in flags.items() if v]
        if flags["ESTRES_TERMICO"] and flags["ENLACE_DEGRADADO"]:
            kinds.append("DOBLE_PELIGRO")
        for kind in kinds:
            out.append(
                Alert(
                    timestamp=row["timestamp"],
                    kind=kind,
                    severity=COMPOSITE_SEVERITY[kind],
                    source="compuesta",
                    message=_COMPOSITE_TEXT[kind],
                )
            )
    return out


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"])
    return out.sort_values("timestamp").reset_index(drop=True)


def all_alerts(df: pd.DataFrame) -> list[Alert]:
    df = prepare(df)
    alerts = threshold_alerts(df) + trend_alerts(df) + composite_alerts(df)
    return sorted(alerts, key=lambda a: (-a.severity, a.timestamp, a.kind))


def episodes(alerts: list[Alert], max_gap: pd.Timedelta = pd.Timedelta(seconds=90)) -> list[Episode]:
    """Agrupa alertas consecutivas del mismo tipo en un solo episodio.

    Sin esto, una tendencia que dura 10 minutos cuenta como 10 alertas
    (las ventanas de 5 minutos se solapan) y los conteos engañan.
    """
    by_kind: dict[str, list[Alert]] = {}
    for a in alerts:
        by_kind.setdefault(a.kind, []).append(a)

    out: list[Episode] = []
    for kind, items in by_kind.items():
        items.sort(key=lambda a: a.timestamp)
        start = prev = items[0].timestamp
        sev, n = items[0].severity, 1
        for a in items[1:]:
            if a.timestamp - prev <= max_gap:
                n += 1
            else:
                out.append(Episode(kind, sev, start, prev, n))
                start, sev, n = a.timestamp, a.severity, 1
            prev = a.timestamp
        out.append(Episode(kind, sev, start, prev, n))
    return sorted(out, key=lambda e: (-e.severity, e.start))
