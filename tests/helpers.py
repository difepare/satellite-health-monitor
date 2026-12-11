import pandas as pd

BASE = {
    "battery_percent": 90.0,
    "power_consumption_watts": 40.0,
    "internal_temp_c": 25.0,
    "panel_temp_c": 20.0,
    "link_signal_quality_db": -55.0,
    "link_latency_ms": 50.0,
    "packet_loss_percent": 0.5,
    "cpu_usage_percent": 30.0,
}


def make_df(rows: list[dict]) -> pd.DataFrame:
    """Un DataFrame minuto a minuto; cada fila sobrescribe solo lo que se indique."""
    data = []
    for i, over in enumerate(rows):
        data.append({"timestamp": f"2026-08-06T12:{i:02d}:00", **BASE, **over})
    return pd.DataFrame(data)
