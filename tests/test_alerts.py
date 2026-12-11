import pandas as pd

from satellite_health.alerts import (
    all_alerts,
    composite_alerts,
    episodes,
    prepare,
    threshold_alerts,
    threshold_level,
    trend_alerts,
)
from satellite_health.rules import BY_KEY

from .helpers import make_df


def kinds(alerts):
    return {a.kind for a in alerts}


class TestThresholdLevel:
    def test_valores_altos_son_malos(self):
        th = BY_KEY["CPU"]  # warn 60, crit 80
        assert threshold_level(60, th) is None  # límite estricto
        assert threshold_level(61, th) == "warn"
        assert threshold_level(80, th) == "warn"
        assert threshold_level(81, th) == "crit"

    def test_valores_bajos_son_malos(self):
        th = BY_KEY["BATERIA"]  # warn 50, crit 25
        assert threshold_level(50, th) is None
        assert threshold_level(49, th) == "warn"
        assert threshold_level(25, th) == "warn"
        assert threshold_level(24, th) == "crit"

    def test_senal_negativa(self):
        th = BY_KEY["SENAL"]  # warn -70, crit -85
        assert threshold_level(-60, th) is None
        assert threshold_level(-75, th) == "warn"
        assert threshold_level(-90, th) == "crit"


class TestThresholdAlerts:
    def test_estado_normal_sin_alertas(self):
        assert threshold_alerts(prepare(make_df([{}, {}]))) == []

    def test_una_alerta_por_metrica_con_el_nivel_mas_alto(self):
        a = threshold_alerts(prepare(make_df([{"cpu_usage_percent": 95}])))
        assert [x.kind for x in a] == ["CPU_CRITICO"]

    def test_critico_unico_no_se_pierde(self):
        # El motor antiguo solo miraba el rango de precaución (1 < loss <= 5):
        # una pérdida de 7 % no producía ninguna alerta de umbral.
        a = threshold_alerts(prepare(make_df([{"packet_loss_percent": 7.0}])))
        assert [x.kind for x in a] == ["LOSS_CRITICO"]
        assert a[0].severity == 3

    def test_bateria_critica_tiene_severidad_4(self):
        a = threshold_alerts(prepare(make_df([{"battery_percent": 20}])))
        assert a[0].kind == "BATERIA_CRITICO" and a[0].severity == 4


class TestTrendAlerts:
    def test_drenaje_de_bateria(self):
        rows = [{"battery_percent": 90 - 1.0 * i} for i in range(7)]  # -5 en 5 min
        assert "DRENAJE_BATERIA" in kinds(trend_alerts(prepare(make_df(rows))))

    def test_calentamiento(self):
        rows = [{"internal_temp_c": 25 + 1.0 * i} for i in range(7)]  # +5 en 5 min
        assert "CALENTAMIENTO" in kinds(trend_alerts(prepare(make_df(rows))))

    def test_cambio_lento_no_alerta(self):
        rows = [{"battery_percent": 90 - 0.1 * i} for i in range(10)]
        assert trend_alerts(prepare(make_df(rows))) == []

    def test_menos_registros_que_la_ventana(self):
        assert trend_alerts(prepare(make_df([{}, {}, {}]))) == []


class TestCompositeAlerts:
    link = {"link_signal_quality_db": -75, "link_latency_ms": 150, "packet_loss_percent": 2}
    stress = {"cpu_usage_percent": 70, "internal_temp_c": 50}

    def test_enlace_degradado_requiere_las_tres_condiciones(self):
        assert "ENLACE_DEGRADADO" in kinds(composite_alerts(prepare(make_df([self.link]))))
        parcial = {"link_signal_quality_db": -75, "link_latency_ms": 150}
        assert composite_alerts(prepare(make_df([parcial]))) == []

    def test_estres_termico(self):
        assert kinds(composite_alerts(prepare(make_df([self.stress])))) == {"ESTRES_TERMICO"}

    def test_riesgo_energetico(self):
        row = {"battery_percent": 40, "power_consumption_watts": 70}
        assert kinds(composite_alerts(prepare(make_df([row])))) == {"RIESGO_ENERGETICO"}

    def test_doble_peligro_solo_si_ocurren_a_la_vez(self):
        juntos = kinds(composite_alerts(prepare(make_df([{**self.link, **self.stress}]))))
        assert "DOBLE_PELIGRO" in juntos
        separados = kinds(composite_alerts(prepare(make_df([self.link, self.stress]))))
        assert "DOBLE_PELIGRO" not in separados


class TestEpisodes:
    def test_alertas_consecutivas_son_un_episodio(self):
        rows = [{} for _ in range(3)] + [{"packet_loss_percent": 7}] * 4 + [{}] * 3
        eps = episodes(all_alerts(make_df(rows)))
        loss = [e for e in eps if e.kind == "LOSS_CRITICO"]
        assert len(loss) == 1 and loss[0].samples == 4

    def test_un_hueco_separa_episodios(self):
        rows = [{"packet_loss_percent": 7}] * 2 + [{}] * 3 + [{"packet_loss_percent": 7}] * 2
        eps = [e for e in episodes(all_alerts(make_df(rows))) if e.kind == "LOSS_CRITICO"]
        assert len(eps) == 2
        assert eps[0].end < eps[1].start

    def test_ordena_por_severidad(self):
        rows = [{"packet_loss_percent": 7}, {"cpu_usage_percent": 65}]
        eps = episodes(all_alerts(make_df(rows)))
        assert [e.severity for e in eps] == sorted((e.severity for e in eps), reverse=True)
        assert isinstance(eps[0].start, pd.Timestamp)
