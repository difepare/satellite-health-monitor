from pathlib import Path

import pandas as pd

from satellite_health.alerts import all_alerts
from satellite_health.engine import max_severity, recommend
from satellite_health.report import build_report
from satellite_health.simulator import COLUMNS, LIMITS, simulate

from .helpers import make_df

DATA = Path(__file__).resolve().parent.parent / "data" / "telemetry_hour.csv"


def rec_for(rows):
    return recommend(all_alerts(make_df(rows)))


class TestRecommend:
    def test_sin_alertas(self):
        r = rec_for([{}, {}])
        assert r.action == "MONITOREO_NORMAL" and r.severity == 0

    def test_solo_precauciones(self):
        assert rec_for([{"cpu_usage_percent": 65}]).action == "MONITOREO_NORMAL"

    def test_tendencia_sola_pide_vigilancia(self):
        rows = [{"internal_temp_c": 25 + 1.0 * i} for i in range(7)]  # sube 5 °C en 5 min, sin cruzar 45
        assert rec_for(rows).action == "VIGILANCIA_ACTIVA"

    def test_perdida_critica_recomienda_bajar_tasa(self):
        r = rec_for([{"packet_loss_percent": 7}])
        assert r.action == "BAJAR_TASA_Y_PRIORIZAR_TELEMETRIA" and r.severity == 3

    def test_bateria_critica_recomienda_cortar_no_esenciales(self):
        assert rec_for([{"battery_percent": 20}]).action == "CORTAR_NO_ESENCIALES"

    def test_temperatura_critica_recomienda_enfriar(self):
        assert rec_for([{"internal_temp_c": 60}]).action == "REDUCIR_CPU_Y_ENFRIAR"

    def test_doble_peligro_gana_a_todo(self):
        row = {
            "cpu_usage_percent": 70,
            "internal_temp_c": 50,
            "link_signal_quality_db": -75,
            "link_latency_ms": 150,
            "packet_loss_percent": 2,
        }
        r = rec_for([row])
        assert r.action == "MODO_SEGURO" and r.severity == 5

    def test_max_severity_lista_vacia(self):
        assert max_severity([]) == 0


class TestSimulator:
    def test_misma_semilla_mismos_datos(self):
        pd.testing.assert_frame_equal(simulate(7), simulate(7))

    def test_semillas_distintas_difieren(self):
        assert not simulate(1).equals(simulate(2))

    def test_forma_y_columnas(self):
        df = simulate(3)
        assert list(df.columns) == COLUMNS and len(df) == 60

    def test_respeta_los_limites_fisicos(self):
        df = simulate(11)
        cols = {
            "cpu": "cpu_usage_percent",
            "power": "power_consumption_watts",
            "temp_int": "internal_temp_c",
            "temp_panel": "panel_temp_c",
            "signal": "link_signal_quality_db",
            "latency": "link_latency_ms",
            "loss": "packet_loss_percent",
            "battery": "battery_percent",
        }
        for name, col in cols.items():
            lo, hi = LIMITS[name]
            assert df[col].between(lo, hi).all(), col

    def test_el_escenario_dispara_una_recomendacion_seria(self):
        # Para varias semillas, la hora simulada debe provocar al menos una alerta de enlace.
        for seed in range(5):
            assert max_severity(all_alerts(simulate(seed))) >= 3


class TestRegresionSobreElCsvReal:
    """Congela lo que el CSV de ejemplo debe producir con las reglas actuales."""

    def test_detecta_la_perdida_critica_que_el_motor_antiguo_ignoraba(self):
        df = pd.read_csv(DATA)
        assert df["packet_loss_percent"].max() > 5
        assert "LOSS_CRITICO" in {a.kind for a in all_alerts(df)}

    def test_recomendacion_y_severidad(self):
        r = recommend(all_alerts(pd.read_csv(DATA)))
        assert r.severity == 3
        assert r.action == "BAJAR_TASA_Y_PRIORIZAR_TELEMETRIA"

    def test_el_informe_se_genera_y_avisa_que_es_simulado(self):
        text = build_report(pd.read_csv(DATA))
        assert "SIMULADA" in text and "RECOMENDACIÓN" in text
