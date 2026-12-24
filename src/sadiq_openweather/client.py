"""Получение текущей погоды через OpenWeather и Geocoding API."""

import os
from dataclasses import dataclass
from math import isfinite
from typing import Any

import requests


class WeatherError(Exception):
    """Ошибка получения данных от OpenWeather."""


@dataclass(frozen=True, slots=True)
class Weather:
    """Текущая погода в метрических единицах."""

    city: str
    description: str
    temperature_c: float
    feels_like_c: float
    humidity_pct: int
    wind_mps: float


class OpenWeather:
    """Клиент с ключом из аргумента или переменной OPENWEATHER_API_KEY."""

    def __init__(self, api_key: str | None = None, *, timeout: float = 10.0):
        self._key = (api_key or os.getenv("OPENWEATHER_API_KEY", "")).strip()
        if not self._key:
            raise ValueError("Укажите ключ в OPENWEATHER_API_KEY или аргументе api_key.")
        if not isfinite(timeout) or timeout <= 0:
            raise ValueError("Тайм-аут должен быть положительным конечным числом.")
        self._timeout = timeout

    def _get(self, path: str, **params: str | float) -> Any:
        try:
            response = requests.get(
                f"https://api.openweathermap.org/{path}",
                params={**params, "appid": self._key},
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.Timeout:
            raise WeatherError("OpenWeather не ответил вовремя.") from None
        except requests.RequestException:
            # Текст исключения requests может содержать URL с ключом.
            raise WeatherError("Ошибка соединения с OpenWeather.") from None

        if response.status_code != 200:
            reason = {
                401: "Проверьте ключ OpenWeather и его активацию.",
                404: "Данные для этого места не найдены.",
                429: "Превышен лимит запросов OpenWeather.",
            }.get(response.status_code, "Ошибка сервиса OpenWeather.")
            raise WeatherError(f"HTTP {response.status_code}. {reason}")
        try:
            return response.json()
        except ValueError:
            raise WeatherError("OpenWeather вернул некорректный JSON.") from None

    def by_city(self, city: str) -> Weather:
        """Найти город по названию, например «Казань,RU», и получить погоду."""
        if not city.strip():
            raise ValueError("Введите название города.")
        places = self._get("geo/1.0/direct", q=city.strip(), limit=1)
        if places == []:
            raise WeatherError("Город не найден. Уточните название или код страны.")
        try:
            lat, lon = float(places[0]["lat"]), float(places[0]["lon"])
            return self.by_coords(lat, lon)
        except (KeyError, TypeError, ValueError, OverflowError):
            raise WeatherError("OpenWeather вернул неверные координаты.") from None

    def by_coords(self, lat: float, lon: float) -> Weather:
        """Запросить текущую погоду по широте и долготе в градусах."""
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Широта должна быть от −90 до 90, долгота от −180 до 180.")
        data = self._get("data/2.5/weather", lat=lat, lon=lon, units="metric", lang="ru")
        try:
            main = data["main"]
            return Weather(
                city=data["name"] or f"{lat}, {lon}",
                description=data["weather"][0]["description"],
                temperature_c=float(main["temp"]),
                feels_like_c=float(main["feels_like"]),
                humidity_pct=int(main["humidity"]),
                wind_mps=float(data["wind"]["speed"]),
            )
        except (KeyError, IndexError, TypeError, ValueError, OverflowError):
            raise WeatherError("В ответе OpenWeather неверные данные о погоде.") from None
