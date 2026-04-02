import json
import random
import re
import time
from datetime import datetime

import requests

HTTPBIN_URL = "https://httpbin.org/post"
GPS_FILE = "gps_log.txt"


def read_gps_lines():
    with open(GPS_FILE, "r", encoding="utf-8") as f:
        text = f.read().strip()
    return [line.strip() for line in text.splitlines() if line.strip()]


def parse_gps_line(line: str) -> dict:
    pattern = (
        r"(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}),\s*"
        r"Lat:\s*(?P<lat>-?\d+(\.\d+)?),\s*"
        r"Lon:\s*(?P<lon>-?\d+(\.\d+)?),\s*"
        r"Speed:\s*(?P<speed>\d+(\.\d+)?)\s*km/h,\s*"
        r"Course:\s*(?P<course>\d+(\.\d+)?)"
    )

    match = re.match(pattern, line)
    if not match:
        raise ValueError(f"Невірний формат рядка: {line}")

    return {
        "timestamp": match.group("timestamp"),
        "lat": float(match.group("lat")),
        "lon": float(match.group("lon")),
        "speed": float(match.group("speed")),
        "course": float(match.group("course")),
    }


def load_base_data():
    return [parse_gps_line(line) for line in read_gps_lines()]


def generate_live_point(base_point: dict) -> dict:
    lat = round(base_point["lat"] + random.uniform(-0.0015, 0.0015), 6)
    lon = round(base_point["lon"] + random.uniform(-0.0015, 0.0015), 6)
    speed = round(max(0, base_point["speed"] + random.uniform(-3, 3)), 2)
    course = round((base_point["course"] + random.uniform(-10, 10)) % 360, 2)

    return {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "lat": lat,
        "lon": lon,
        "speed": speed,
        "course": course,
    }


def send_as_json(point: dict) -> dict:
    response = requests.post(HTTPBIN_URL, json=point, timeout=15)
    return response.json()


def send_as_form(point: dict) -> dict:
    response = requests.post(
        HTTPBIN_URL,
        data={
            "timestamp": point["timestamp"],
            "lat": point["lat"],
            "lon": point["lon"],
            "speed": point["speed"],
            "course": point["course"],
        },
        timeout=15,
    )
    return response.json()


def send_as_file() -> dict:
    with open(GPS_FILE, "rb") as f:
        response = requests.post(
            HTTPBIN_URL,
            files={"file": (GPS_FILE, f, "text/plain")},
            timeout=15,
        )
    return response.json()


def validate(point: dict) -> dict:
    json_result = send_as_json(point)
    form_result = send_as_form(point)
    file_result = send_as_file()

    expected_form = {
        "timestamp": point["timestamp"],
        "lat": str(point["lat"]),
        "lon": str(point["lon"]),
        "speed": str(point["speed"]),
        "course": str(point["course"]),
    }

    return {
        "json_ok": json_result.get("json") == point,
        "form_ok": form_result.get("form") == expected_form,
        "file_ok": "file" in file_result.get("files", {}),
        "responses": {
            "json": json_result,
            "form": form_result,
            "file": file_result,
        },
    }


def print_dashboard(point: dict, validation: dict):
    print("\n" + "=" * 70)
    print("LAB3_RADIO | ЖИВА ТЕЛЕМЕТРІЯ")
    print("=" * 70)
    print(f"Час:       {point['timestamp']}")
    print(f"Широта:    {point['lat']}")
    print(f"Довгота:   {point['lon']}")
    print(f"Швидкість: {point['speed']} km/h")
    print(f"Курс:      {point['course']}°")
    print("-" * 70)
    print(f"JSON  : {'OK' if validation['json_ok'] else 'FAIL'}")
    print(f"FORM  : {'OK' if validation['form_ok'] else 'FAIL'}")
    print(f"FILE  : {'OK' if validation['file_ok'] else 'FAIL'}")
    print("=" * 70)


def main():
    print("Запуск lab3_radio...")
    print("Натисни Ctrl+C для зупинки.\n")

    base_data = load_base_data()
    base_point = base_data[-1]

    while True:
        try:
            point = generate_live_point(base_point)
            validation = validate(point)
            print_dashboard(point, validation)
            time.sleep(2)
        except KeyboardInterrupt:
            print("\nЗупинено користувачем.")
            break
        except Exception as e:
            print(f"\nПомилка: {e}")
            time.sleep(2)


if __name__ == "__main__":
    main()
