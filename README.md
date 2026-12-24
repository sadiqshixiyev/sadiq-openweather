# sadiq-openweather

Текущая погода по названию города или координатам для Python 3.10 и новее. Библиотека возвращает температуру, ощущаемую температуру, влажность, скорость ветра и описание погоды на русском языке.

[Исходный код на GitHub](https://github.com/sadiqshixiyev/sadiq-openweather) · [Примеры пакетов и устройство проекта](https://github.com/sadiqshixiyev/sadiq-openweather/blob/main/docs/research.md) · [Сообщить об ошибке](https://github.com/sadiqshixiyev/sadiq-openweather/issues)

## Установка из TestPyPI

Выполните в виртуальном окружении. Первая команда устанавливает зависимость из основного индекса, вторая получает только сам пакет из TestPyPI.

```bash
python -m pip install "requests>=2.32.4,<3"
python -m pip install --index-url https://test.pypi.org/simple/ --no-deps sadiq-openweather==0.1.0
```

## Первый запрос

Получите [ключ OpenWeather](https://home.openweathermap.org/api_keys). В PowerShell следующая команда запрашивает ключ без вывода символов и задаёт переменную для текущего сеанса.

```powershell
$env:OPENWEATHER_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'OpenWeather API key' -AsSecureString)).Password
python -m sadiq_openweather --city "Санкт-Петербург,RU"
```

В Bash можно использовать `read -rs OPENWEATHER_API_KEY`, затем `export OPENWEATHER_API_KEY`. После установки доступна также команда `sadiq-weather`.

```bash
sadiq-weather --city "Казань,RU"
sadiq-weather --coords 55.8 49.1 --json
```

Пример вывода на демонстрационных данных

```text
Казань — облачно, 6.5 °C
Ощущается как 4 °C
Влажность 70 %, ветер 3.2 м/с
```

## Использование в Python

```python
from sadiq_openweather import OpenWeather, WeatherError

try:
    client = OpenWeather(timeout=10)
    city = client.by_city("Казань,RU")
    print(city.city, city.temperature_c, city.description)
    point = client.by_coords(59.94, 30.31)
    print(point.humidity_pct, point.wind_mps, point.feels_like_c)
except (ValueError, WeatherError) as error:
    print(error)
```

Метод `by_city` берёт первый результат [Geocoding API](https://openweathermap.org/api/geocoding-api). Для одноимённых городов укажите двухбуквенный код страны через запятую или передайте точные координаты в `by_coords`. Поиск по городу выполняет два запроса, поиск по координатам — один.

Оба метода возвращают неизменяемый объект `Weather` по данным [OpenWeather Current Weather](https://openweathermap.org/api/current). Температуры указаны в °C, влажность в процентах, скорость ветра в м/с. Ошибки ввода вызывают `ValueError`, ошибки сети и сервиса — `WeatherError`. Команда `--help` работает без ключа.

## Разработка

Из корня репозитория в виртуальном окружении выполните

```bash
python -m pip install -e ".[dev]"
python -m coverage run -m unittest discover -s tests -v
python -m coverage report
python -m ruff check src tests
python -m ruff format --check src tests
python -m build
python -m twine check --strict dist/*
```

Тесты подменяют HTTP-вызовы, поэтому не расходуют лимит запросов. В GitHub Actions настроены проверки на Python 3.10–3.14 и на Linux, Windows и macOS.

Код распространяется по [лицензии MIT](https://github.com/sadiqshixiyev/sadiq-openweather/blob/main/LICENSE). Источник погодных данных — [OpenWeather](https://openweathermap.org/).
