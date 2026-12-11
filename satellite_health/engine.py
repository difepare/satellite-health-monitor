"""Prioridad y recomendación a partir de las alertas."""

from dataclasses import dataclass

from .alerts import Alert
from .rules import ACTION_ORDER


@dataclass(frozen=True)
class Recommendation:
    action: str
    detail: str
    severity: int
    kinds: tuple[str, ...]  # tipos de alerta con la severidad máxima


def max_severity(alerts: list[Alert]) -> int:
    return max((a.severity for a in alerts), default=0)


def recommend(alerts: list[Alert]) -> Recommendation:
    sev = max_severity(alerts)
    kinds = tuple(sorted({a.kind for a in alerts if a.severity == sev}))

    for action, triggers, detail in ACTION_ORDER:
        if any(k in triggers for k in kinds):
            return Recommendation(action, detail, sev, kinds)

    if sev >= 2:
        return Recommendation(
            "VIGILANCIA_ACTIVA",
            "No hay nada crítico aún, pero hay deterioro. Aumentar monitoreo y preparar mitigación.",
            sev,
            kinds,
        )
    return Recommendation(
        "MONITOREO_NORMAL", "Solo precauciones o nada. Continuar la operación estándar.", sev, kinds
    )
