"""Panel gráfico de la telemetría: un panel por métrica, con sus propias líneas de umbral."""

import matplotlib

matplotlib.use("Agg")  # sin ventana: guarda el PNG y listo
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from .alerts import prepare  # noqa: E402
from .rules import THRESHOLDS  # noqa: E402

_ORDER = ("BATERIA", "CPU", "TEMP", "LATENCIA", "LOSS", "SENAL")


def save_dashboard(df: pd.DataFrame, path: str) -> None:
    df = prepare(df)
    by_key = {t.key: t for t in THRESHOLDS}
    fig, axes = plt.subplots(len(_ORDER), 1, figsize=(10, 12), sharex=True)

    for ax, key in zip(axes, _ORDER):
        th = by_key[key]
        ax.plot(df["timestamp"], df[th.column], color="#1f77b4")
        ax.axhline(th.warn, linestyle="--", linewidth=1, color="orange")
        ax.axhline(th.crit, linestyle="--", linewidth=1, color="red")
        ax.set_title(f"{th.label} ({th.unit})", fontsize=10, loc="left")

    fig.suptitle("Telemetría simulada · naranja: precaución, rojo: crítico")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
