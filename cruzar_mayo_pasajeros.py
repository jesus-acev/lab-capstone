#!/home/jesus/Documentos/2026/capstone/lab/.venv/bin/python
from __future__ import annotations

import csv
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / ".venv" / "lib" / "python3.12" / "site-packages"))

from python_calamine import load_workbook


MAYO_CSV = Path("mayo.csv")
PASAJEROS_XLSX = Path("data/Número total de pasajeros cargados por vehículos_2026-05-04_2026-05-05.xlsx")
OUT_CSV = Path("mayo_cruce_pasajeros.csv")


def parse_mayo() -> list[dict[str, str]]:
    rows = []
    with MAYO_CSV.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)
    return rows


def load_passengers() -> dict[str, dict[str, int]]:
    wb = load_workbook(str(PASAJEROS_XLSX))
    sh = wb.get_sheet_by_name("Date")
    data: dict[str, dict[str, int]] = defaultdict(dict)
    for idx, row in enumerate(sh.iter_rows()):
        if idx == 0:
            continue
        hour_min, total = row[0], row[1]
        if not hour_min:
            continue
        hh, mm = hour_min.split(":")
        data[hh][mm] = int(round(float(total or 0)))
    return data


def nearest_10_minute(dt: datetime) -> str:
    minute = (dt.minute // 10) * 10
    return f"{minute:02d}"


def previous_10_minute(dt: datetime) -> str:
    minute = (dt.minute // 10) * 10
    if dt.minute % 10 == 0 and dt.second == 0:
        minute = (minute - 10) % 60
    return f"{minute:02d}"


def main() -> int:
    mayo = parse_mayo()
    passengers = load_passengers()

    out_rows = []
    for row in mayo:
        dt = datetime.strptime(row["momento"], "%Y-%m-%d %H:%M:%S")
        hh = f"{dt.hour:02d}"
        mm = previous_10_minute(dt)
        total = passengers.get(hh, {}).get(mm, 0)
        out_rows.append({
            "momento": row["momento"],
            "dia": row["dia"],
            "hora": row["hora"],
            "coordenada": row["coordenada"],
            "bloque_pasajeros": f"{hh}:{mm}",
            "total_pasajeros": int(total),
        })

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["momento", "dia", "hora", "coordenada", "bloque_pasajeros", "total_pasajeros"])
        writer.writeheader()
        writer.writerows(out_rows)

    print(f"CSV: {OUT_CSV}")
    print(f"Filas: {len(out_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
