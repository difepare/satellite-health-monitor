"""Única fuente de verdad de umbrales y reglas.

Antes estos números estaban copiados en cinco scripts; cambiar uno obligaba a tocar todos.
"""

from dataclasses import dataclass

SAMPLE_MINUTES = 1  # un registro por minuto
TREND_WINDOW = 5  # minutos hacia atrás para las tendencias
POWER_HIGH_W = 60.0  # consumo considerado alto (riesgo energético)


@dataclass(frozen=True)
class Threshold:
    key: str  # prefijo del tipo de alerta, p. ej. "BATERIA"
    column: str  # columna del CSV
    label: str  # nombre legible
    unit: str
    warn: float
    crit: float
    low_is_bad: bool  # True: valores bajos son malos (batería, señal)
    crit_severity: int  # severidad de la alerta crítica (la de precaución es siempre 1)


THRESHOLDS: tuple[Threshold, ...] = (
    Threshold("BATERIA", "battery_percent", "Batería", "%", 50, 25, True, 4),
    Threshold("CPU", "cpu_usage_percent", "CPU", "%", 60, 80, False, 3),
    Threshold("TEMP", "internal_temp_c", "Temperatura interna", "°C", 45, 55, False, 4),
    Threshold("LATENCIA", "link_latency_ms", "Latencia", "ms", 120, 200, False, 3),
    Threshold("LOSS", "packet_loss_percent", "Pérdida de paquetes", "%", 1, 5, False, 3),
    Threshold("SENAL", "link_signal_quality_db", "Señal", "dB", -70, -85, True, 3),
)
BY_KEY = {t.key: t for t in THRESHOLDS}


@dataclass(frozen=True)
class TrendRule:
    kind: str
    column: str
    delta: float  # negativo: caída >= |delta|; positivo: subida >= delta
    label: str


TREND_RULES: tuple[TrendRule, ...] = (
    TrendRule("DRENAJE_BATERIA", "battery_percent", -3.0, "Batería"),
    TrendRule("CALENTAMIENTO", "internal_temp_c", 3.0, "Temperatura interna"),
    TrendRule("ENLACE_EMPEORANDO", "link_latency_ms", 30.0, "Latencia"),
)
TREND_SEVERITY = 2

# Severidad de las alertas compuestas.
COMPOSITE_SEVERITY = {
    "ENLACE_DEGRADADO": 3,
    "ESTRES_TERMICO": 4,
    "RIESGO_ENERGETICO": 4,
    "DOBLE_PELIGRO": 5,
}

# Acción recomendada por tipo de alerta. Si varias coinciden en la severidad máxima,
# gana la primera de esta lista.
ACTION_ORDER: tuple[tuple[str, tuple[str, ...], str], ...] = (
    (
        "MODO_SEGURO",
        ("DOBLE_PELIGRO",),
        "Reducir a funciones vitales. Estabilizar térmica y enlace antes de recuperar carga.",
    ),
    (
        "REDUCIR_CPU_Y_ENFRIAR",
        ("ESTRES_TERMICO", "TEMP_CRITICO", "CPU_CRITICO"),
        "Bajar procesos no esenciales y priorizar la disipación térmica.",
    ),
    (
        "CORTAR_NO_ESENCIALES",
        ("RIESGO_ENERGETICO", "BATERIA_CRITICO"),
        "Apagar sensores secundarios y preservar energía para comunicación.",
    ),
    (
        "BAJAR_TASA_Y_PRIORIZAR_TELEMETRIA",
        ("ENLACE_DEGRADADO", "LATENCIA_CRITICO", "LOSS_CRITICO", "SENAL_CRITICO"),
        "Reducir ancho de banda, reintentar enlace y enviar solo datos críticos.",
    ),
)
