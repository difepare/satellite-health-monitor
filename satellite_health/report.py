"""Informe de misión en texto, construido sobre las mismas reglas que el resto."""

import pandas as pd

from .alerts import all_alerts, episodes, prepare, threshold_level
from .engine import recommend
from .rules import THRESHOLDS

_LEVEL_TEXT = {None: "NORMAL", "warn": "PRECAUCION", "crit": "CRITICO"}


def status_now(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """(métrica, valor con unidad, estado) del último registro."""
    last = prepare(df).iloc[-1]
    return [
        (th.label, f"{last[th.column]:g} {th.unit}", _LEVEL_TEXT[threshold_level(last[th.column], th)])
        for th in THRESHOLDS
    ]


def build_report(df: pd.DataFrame) -> str:
    df = prepare(df)
    alerts = all_alerts(df)
    eps = episodes(alerts)
    rec = recommend(alerts)

    lines = [
        "===== INFORME DE MISIÓN (TELEMETRÍA SIMULADA) =====",
        f"Inicio: {df['timestamp'].iloc[0]}   Fin: {df['timestamp'].iloc[-1]}   Registros: {len(df)}",
        "",
        "--- ESTADO FINAL ---",
    ]
    for name, value, state in status_now(df):
        lines.append(f"{name:<22}{value:>12}  {state}")

    lines += ["", "--- EPISODIOS (alertas consecutivas del mismo tipo = 1 episodio) ---"]
    if not eps:
        lines.append("Ninguno")
    for e in eps:
        lines.append(
            f"sev={e.severity} | {e.kind:<20} | {e.start:%H:%M}–{e.end:%H:%M} | {e.samples} registros"
        )

    lines += [
        "",
        "--- RECOMENDACIÓN ---",
        f"Severidad máxima: {rec.severity}/5 ({', '.join(rec.kinds) or 'sin alertas'})",
        f"Acción: {rec.action}",
        rec.detail,
        "",
        "Nota: la recomendación usa la severidad máxima de TODA la hora; no es el estado actual.",
    ]
    return "\n".join(lines)
