"""Консольная команда sadiq-weather."""

import argparse
import sys
from dataclasses import asdict
from json import dumps

from .client import OpenWeather, WeatherError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Текущая погода по данным OpenWeather")
    location = parser.add_mutually_exclusive_group(required=True)
    location.add_argument("--city", help='название города, например "Казань,RU"')
    location.add_argument("--coords", nargs=2, type=float, metavar=("LAT", "LON"))
    parser.add_argument("--json", action="store_true", help="вывести результат в формате JSON")
    args = parser.parse_args(argv)
    try:
        client = OpenWeather()
        if args.city is not None:
            result = client.by_city(args.city)
        else:
            result = client.by_coords(*args.coords)
    except (ValueError, WeatherError) as error:
        print(error, file=sys.stderr)
        return 1

    if args.json:
        print(dumps(asdict(result), ensure_ascii=False))
    else:
        print(f"{result.city} — {result.description}, {result.temperature_c:g} °C")
        print(f"Ощущается как {result.feels_like_c:g} °C")
        print(f"Влажность {result.humidity_pct} %, ветер {result.wind_mps:g} м/с")
    return 0
