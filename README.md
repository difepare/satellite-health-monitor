# satellite-health-monitor

![tests](https://github.com/difepare/satellite-health-monitor/actions/workflows/tests.yml/badge.svg)

Motor de alertas para telemetría de un satélite, sobre **datos simulados**. Lee un CSV con una muestra por minuto, detecta problemas con tres tipos de reglas (umbrales, tendencias y combinaciones) y recomienda una acción.

> Los datos no son de ningún satélite real. Son una hora sintética con cuatro fases (normal, carga de trabajo, enlace degradado, doble estrés y recuperación) para ejercitar y probar las reglas. Los umbrales son ilustrativos, no de una misión real.

![Panel de telemetría con umbrales](docs/dashboard.png)

## Qué hace

| Tipo de regla | Ejemplo | Severidad |
|---|---|---|
| Umbral de precaución | CPU > 60 %, latencia > 120 ms | 1 |
| Tendencia (ventana de 5 min) | batería cae ≥ 3 puntos, temperatura sube ≥ 3 °C | 2 |
| Umbral crítico | pérdida de paquetes > 5 %, señal < −85 dB | 3 (4 en batería y temperatura) |
| Compuesta | enlace degradado (señal + latencia + pérdida) | 3 |
| Compuesta | estrés térmico (CPU + temperatura), riesgo energético (batería + consumo) | 4 |
| Compuesta | doble peligro: estrés térmico y enlace degradado a la vez | 5 |

El motor de recomendación toma la severidad máxima y devuelve una acción: `MODO_SEGURO`, `REDUCIR_CPU_Y_ENFRIAR`, `CORTAR_NO_ESENCIALES`, `BAJAR_TASA_Y_PRIORIZAR_TELEMETRIA`, `VIGILANCIA_ACTIVA` o `MONITOREO_NORMAL`.

## Uso

```bash
python -m venv venv
venv\Scripts\activate            # Windows (en Linux/Mac: source venv/bin/activate)
pip install -r requirements-dev.txt

python -m satellite_health simulate --seed 42 --out data/telemetry_hour.csv
python -m satellite_health report --csv data/telemetry_hour.csv
python -m satellite_health dashboard --csv data/telemetry_hour.csv --out docs/dashboard.png
python -m pytest
```

## Ejemplo de salida (`data/telemetry_hour.csv`)

```
--- EPISODIOS (alertas consecutivas del mismo tipo = 1 episodio) ---
sev=3 | ENLACE_DEGRADADO     | 12:36–12:49 | 14 registros
sev=3 | LOSS_CRITICO         | 12:38–12:51 | 14 registros
sev=2 | DRENAJE_BATERIA      | 12:19–12:27 | 9 registros
...
--- RECOMENDACIÓN ---
Severidad máxima: 3/5 (ENLACE_DEGRADADO, LOSS_CRITICO)
Acción: BAJAR_TASA_Y_PRIORIZAR_TELEMETRIA
```

## Estructura

```
satellite_health/
  rules.py       umbrales, reglas de tendencia, severidades y acciones (única fuente de verdad)
  alerts.py      detección de alertas y agrupación en episodios (funciones puras)
  engine.py      severidad máxima y recomendación
  simulator.py   generador de telemetría simulada, reproducible con semilla
  report.py      informe de texto
  plot.py        panel gráfico con umbrales
tests/           34 pruebas con pytest
data/            CSV de ejemplo (simulado)
```

## Qué cambió respecto a la primera versión (y por qué)

La primera versión eran ocho scripts independientes. Al revisarla aparecieron problemas reales que este rediseño corrige:

- **Umbrales copiados en cinco scripts.** Cambiar uno exigía tocar todos y era fácil que se desincronizaran. Ahora viven en `rules.py`.
- **El motor de prioridad ignoraba los valores críticos.** Solo miraba los rangos de precaución (por ejemplo, pérdida entre 1 y 5 %), así que una pérdida de 7,15 % no generaba ninguna alerta de umbral. Ahora los críticos generan alerta propia y recomendación, y hay una prueba que lo verifica sobre el CSV de ejemplo.
- **Los conteos engañaban.** Las ventanas de tendencia se solapan: una subida de 7 minutos contaba como 7 alertas. Ahora se agrupan en episodios.
- **Datos no reproducibles y sin límites físicos.** Dos generadores distintos, sin semilla, uno sin límites. Ahora hay un generador con semilla y límites plausibles.
- **Sin pruebas.** Ahora hay 34, incluida una de regresión con el CSV de ejemplo. Verifiqué que fallan cuando se rompe una regla a propósito.
- **Gráfico confuso.** CPU y temperatura compartían eje y la pérdida de paquetes quedaba invisible junto a la latencia. Ahora hay un panel por métrica.

## Limitaciones

- Datos simulados de una sola hora; las reglas no se han validado con telemetría real.
- Umbrales fijos: una misión real los define por subsistema y fase de la misión.
- La recomendación usa la severidad máxima de toda la ventana, no el estado actual (el informe lo avisa).
- Las reglas compuestas usan los umbrales de precaución, por lo que son sensibles; el riesgo energético usa un consumo "alto" fijo de 60 W.
- Sin detección de datos faltantes, sensores congelados ni saltos de reloj.

## Siguientes pasos posibles

- Alertas con histéresis (para no oscilar cerca del umbral).
- Detección de sensores congelados y registros faltantes.
- Leer telemetría en continuo en lugar de un CSV de una hora.
