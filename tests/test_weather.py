import io
import json
import os
import runpy
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import Mock, patch

import requests

from sadiq_openweather import OpenWeather, Weather, WeatherError
from sadiq_openweather.cli import main

PLACE = {"lat": 55.8, "lon": 49.1}
DATA = {
    "name": "Казань",
    "main": {"temp": 6.5, "feels_like": 4, "humidity": 70},
    "weather": [{"description": "облачно"}],
    "wind": {"speed": 3.2},
}


def response(data):
    result = Mock(status_code=200)
    result.json.return_value = data
    return result


class WeatherTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"OPENWEATHER_API_KEY": "example"})
        env.start()
        self.addCleanup(env.stop)
        network = patch("sadiq_openweather.client.requests.get")
        self.get = network.start()
        self.addCleanup(network.stop)
        self.client = OpenWeather(timeout=3)

    def test_city_uses_geocoding_and_metric_units(self):
        self.get.side_effect = [response([PLACE]), response(DATA)]
        result = self.client.by_city(" Казань,RU ")
        self.assertEqual(result, Weather("Казань", "облачно", 6.5, 4, 70, 3.2))
        geocode, current = self.get.call_args_list
        self.assertEqual(geocode.args[0], "https://api.openweathermap.org/geo/1.0/direct")
        self.assertEqual(
            geocode.kwargs["params"], {"appid": "example", "limit": 1, "q": "Казань,RU"}
        )
        self.assertEqual(current.args[0], "https://api.openweathermap.org/data/2.5/weather")
        expected = {**PLACE, "appid": "example", "units": "metric", "lang": "ru"}
        self.assertEqual(current.kwargs["params"], expected)
        self.assertEqual(current.kwargs["timeout"], 3)
        self.assertFalse(current.kwargs["allow_redirects"])

    def test_coordinate_boundaries_and_empty_name(self):
        self.get.return_value = response({**DATA, "name": ""})
        result = OpenWeather("custom").by_coords(-90, 180)
        self.assertEqual(result.city, "-90, 180")
        self.assertEqual(self.get.call_args.kwargs["params"]["appid"], "custom")

    def test_invalid_input_never_calls_api(self):
        for timeout in (0, -1, float("inf")):
            with self.assertRaises(ValueError):
                OpenWeather(timeout=timeout)
        for coords in ((91, 0), (0, -181), (float("nan"), 0)):
            with self.assertRaises(ValueError):
                self.client.by_coords(*coords)
        with self.assertRaises(ValueError):
            self.client.by_city(" ")
        self.get.assert_not_called()

    def test_invalid_geocoding(self):
        for places in ([], [{}], [{"lat": 91, "lon": 0}], None):
            with self.subTest(places=places), self.assertRaises(WeatherError):
                self.get.return_value = response(places)
                self.client.by_city("город")

    def test_http_errors_do_not_expose_key(self):
        for status in (401, 404, 429, 503):
            self.get.return_value = Mock(status_code=status)
            with self.assertRaisesRegex(WeatherError, str(status)) as caught:
                self.client.by_coords(1, 2)
            self.assertNotIn("example", str(caught.exception))

    def test_network_errors_do_not_expose_key(self):
        for error in (requests.Timeout, requests.ConnectionError):
            self.get.side_effect = error("https://example.test/?appid=example")
            with self.assertRaises(WeatherError) as caught:
                self.client.by_coords(1, 2)
            self.assertNotIn("example", str(caught.exception))

    def test_invalid_weather(self):
        self.get.return_value = response(None)
        self.get.return_value.json.side_effect = ValueError()
        with self.assertRaisesRegex(WeatherError, "JSON"):
            self.client.by_coords(1, 2)
        for data in ({}, {**DATA, "weather": []}, {**DATA, "wind": None}):
            self.get.return_value = response(data)
            with self.assertRaises(WeatherError):
                self.client.by_coords(1, 2)

    def test_cli_city(self):
        self.get.side_effect = [response([PLACE]), response(DATA)]
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["--city", "Казань"]), 0)
        self.assertIn("Казань — облачно, 6.5 °C", output.getvalue())

    def test_cli_coords_json(self):
        self.get.return_value = response(DATA)
        argv = ["sadiq-weather", "--coords", "55.8", "49.1", "--json"]
        with patch.object(sys, "argv", argv), redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as caught:
                runpy.run_module("sadiq_openweather", run_name="__main__")
        self.assertEqual(caught.exception.code, 0)
        self.assertEqual(json.loads(output.getvalue())["temperature_c"], 6.5)
        self.get.assert_called_once()

    def test_cli_missing_key(self):
        os.environ.pop("OPENWEATHER_API_KEY")
        with redirect_stderr(io.StringIO()) as error:
            self.assertEqual(main(["--city", "Казань"]), 1)
        self.assertIn("OPENWEATHER_API_KEY", error.getvalue())
        self.get.assert_not_called()
