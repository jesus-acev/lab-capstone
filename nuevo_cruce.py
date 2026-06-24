#!/home/jesus/Documentos/2026/capstone/lab/.venv/bin/python
from __future__ import annotations

import csv
import re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import sys

import cv2
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

sys.path.insert(0, str(Path(__file__).resolve().parent / ".venv" / "lib" / "python3.12" / "site-packages"))

from python_calamine import load_workbook

VIDEO_DIR = Path("video/mayo")
PASAJEROS_XLSX = Path("data/Número total de pasajeros cargados por vehículos_2026-05-04_2026-05-05.xlsx")
OUT_CSV = Path("nuevo_cruce.csv")

TIME_RE = re.compile(r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})")
COORD_RE_A = re.compile(r"(\d+(?:\.\d+)?[NS])\s+(\d+(?:\.\d+)?[EW])")
COORD_RE_B = re.compile(r"(\d+(?:\.\d+)?[EW])\s+(\d+(?:\.\d+)?[NS])")
VIDEO_START_RE = re.compile(r"-(\d{6})-(\d{6})-\d{6}-")


def crop_top(frame: np.ndarray) -> np.ndarray:
    h, w = frame.shape[:2]
    return frame[0 : int(h * 0.12), 0:w]


def crop_bottom(frame: np.ndarray) -> np.ndarray:
    h, w = frame.shape[:2]
    return frame[int(h * 0.88) : h, 0:w]


def boost_text(img: np.ndarray) -> np.ndarray:
    pil = Image.fromarray(img)
    pil = pil.resize((pil.width * 2, pil.height * 2))
    return np.array(pil)


def ocr_text(ocr: RapidOCR, img: np.ndarray) -> str:
    result, _ = ocr(img)
    if not result:
        return ""
    parts = []
    for item in result:
        if len(item) >= 2 and item[1]:
            parts.append(item[1])
    text = " ".join(parts)
    return normalize_ocr_text(text)


def normalize_ocr_text(text: str) -> str:
    text = re.sub(r"(\d+)\.\s+(\d+)", r"\1.\2", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_overlay(text: str) -> tuple[str, str]:
    time_match = TIME_RE.search(text)
    coord_match = COORD_RE_A.search(text) or COORD_RE_B.search(text)

    timestamp = time_match.group(1) if time_match else ""
    coord = ""
    if coord_match:
        coord = f"{coord_match.group(1)} {coord_match.group(2)}"
    return timestamp, coord


def normalize_coord(text: str) -> str:
    text = re.sub(r"(\d+)\.\s+(\d+)([NSEW])", r"\1.\2\3", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def parse_video_times(path: Path) -> tuple[datetime, datetime]:
    match = VIDEO_START_RE.search(path.name)
    if not match:
        raise ValueError(f"No pude leer la fecha/hora desde el nombre: {path.name}")
    date_str = match.group(1)
    start_str = match.group(2)
    stamp = date_str + start_str
    start_dt = datetime.strptime(stamp, "%y%m%d%H%M%S")
    end_dt = start_dt + timedelta(minutes=15)
    return start_dt, end_dt


def get_video_duration(path: Path) -> float:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return 0.0
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
    cap.release()
    if fps > 0:
        return frame_count / fps
    return 0.0


def extract_frame(path: Path, seek_seconds: float) -> np.ndarray:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return np.array([])
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_number = int(seek_seconds * fps) if fps > 0 else 0
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)
    ret, frame = cap.read()
    cap.release()
    if ret:
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return np.array([])


def best_reading(ocr: RapidOCR, frame: np.ndarray) -> tuple[str, str]:
    full_text = ocr_text(ocr, boost_text(frame))
    timestamp, coord = parse_overlay(full_text)

    if not coord:
        top_text = ocr_text(ocr, boost_text(crop_top(frame)))
        bottom_text = ocr_text(ocr, boost_text(crop_bottom(frame)))
        fallback_text = f"{top_text} {bottom_text}".strip()
        if not timestamp:
            timestamp, coord = parse_overlay(fallback_text)
        else:
            _, coord = parse_overlay(fallback_text)

    if coord:
        coord = normalize_coord(coord)

    return timestamp, coord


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


def previous_10_minute(dt: datetime) -> str:
    minute = (dt.minute // 10) * 10
    if dt.minute % 10 == 0 and dt.second == 0:
        minute = (minute - 10) % 60
    return f"{minute:02d}"


def main() -> int:
    passengers = load_passengers()
    video_paths = sorted(VIDEO_DIR.glob("*.mp4"), key=lambda p: parse_video_times(p)[0])

    ocr = RapidOCR()
    out_rows = []
    last_coord = ""

    for i, video_path in enumerate(video_paths):
        print(f"Procesando {i+1}/{len(video_paths)}: {video_path.name}")
        try:
            duration = get_video_duration(video_path)
            start_dt, end_dt = parse_video_times(video_path)
            moment_dt = start_dt + timedelta(seconds=duration / 2 if duration > 0 else 0)
            frame = extract_frame(video_path, duration / 2 if duration > 0 else 0)
            if frame.size == 0:
                continue
            timestamp, coord = best_reading(ocr, frame)
        except Exception:
            continue

        if not coord:
            continue

        if timestamp:
            try:
                moment_dt = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                pass

        coord_key = coord.replace(" ", "")
        if coord_key == last_coord:
            continue

        hh = f"{moment_dt.hour:02d}"
        mm = previous_10_minute(moment_dt)
        total = passengers.get(hh, {}).get(mm, 0)

        out_rows.append({
            "momento": moment_dt.strftime("%Y-%m-%d %H:%M:%S"),
            "dia": moment_dt.strftime("%Y-%m-%d"),
            "hora": moment_dt.strftime("%H:%M:%S"),
            "coordenada": coord,
            "bloque_pasajeros": f"{hh}:{mm}",
            "total_pasajeros": int(total),
        })
        last_coord = coord_key

    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["momento", "dia", "hora", "coordenada", "bloque_pasajeros", "total_pasajeros"])
        writer.writeheader()
        writer.writerows(out_rows)

    print(f"CSV: {OUT_CSV}")
    print(f"Filas: {len(out_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())