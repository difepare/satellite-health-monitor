"""Uso:
    python -m satellite_health simulate --seed 42 --out data/telemetry_hour.csv
    python -m satellite_health report --csv data/telemetry_hour.csv
    python -m satellite_health dashboard --csv data/telemetry_hour.csv --out docs/dashboard.png
"""

import argparse

import pandas as pd

from .plot import save_dashboard
from .report import build_report
from .simulator import simulate


def main() -> None:
    parser = argparse.ArgumentParser(prog="satellite_health")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("simulate", help="genera telemetría simulada reproducible")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out", default="data/telemetry_hour.csv")

    p = sub.add_parser("report", help="informe de misión en texto")
    p.add_argument("--csv", default="data/telemetry_hour.csv")

    p = sub.add_parser("dashboard", help="gráfico con umbrales (PNG)")
    p.add_argument("--csv", default="data/telemetry_hour.csv")
    p.add_argument("--out", default="docs/dashboard.png")

    args = parser.parse_args()

    if args.cmd == "simulate":
        df = simulate(args.seed)
        df.to_csv(args.out, index=False)
        print(f"OK -> {args.out} ({len(df)} filas, semilla {args.seed})")
    elif args.cmd == "report":
        print(build_report(pd.read_csv(args.csv)))
    else:
        save_dashboard(pd.read_csv(args.csv), args.out)
        print(f"OK -> {args.out}")


if __name__ == "__main__":
    main()
