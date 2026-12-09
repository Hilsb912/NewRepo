import json
import sys
from datetime import datetime
from typing import Any
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
FORECAST_DAYS = 8

WEATHER_DESCRIPTIONS = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}

WET_WEATHER_CODES = {
    51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99
}
SNOW_WEATHER_CODES = {71, 73, 75, 77, 85, 86}


def fetch_json(url: str) -> dict[str, Any]:
    with urlopen(url, timeout=15) as response:
        payload = json.load(response)
    if not isinstance(payload, dict):
        raise ValueError("The weather service returned an unexpected response.")
    return payload


def find_location(city: str) -> dict[str, Any]:
    query = urlencode({"name": city, "count": 1, "language": "en", "format": "json"})
    response = fetch_json(f"{GEOCODING_URL}?{query}")
    results = response.get("results")
    if not isinstance(results, list) or not results:
        raise ValueError(f"No matching location found for {city!r}.")

    location = results[0]
    if not isinstance(location, dict):
        raise ValueError("The geocoding service returned an invalid location.")
    if not isinstance(location.get("latitude"), (int, float)):
        raise ValueError("The geocoding service did not return valid coordinates.")
    if not isinstance(location.get("longitude"), (int, float)):
        raise ValueError("The geocoding service did not return valid coordinates.")
    return location


def fetch_forecast(location: dict[str, Any]) -> dict[str, Any]:
    query = urlencode(
        {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "daily": (
                "weather_code,temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max,wind_speed_10m_max"
            ),
            "forecast_days": FORECAST_DAYS,
            "timezone": "auto",
        }
    )
    return fetch_json(f"{FORECAST_URL}?{query}")


def suggest_clothing(
    temperature_min: float,
    temperature_max: float,
    precipitation_probability: float,
    wind_speed: float,
    weather_code: int,
) -> list[str]:
    suggestions = []
    if temperature_min < 0:
        suggestions.append("🧥 Insulated coat, warm layers, 🧢 hat, and 🧤 gloves")
    elif temperature_min < 8:
        suggestions.append("🧥 Warm coat and a sweater or other layers")
    elif temperature_min < 15:
        suggestions.append("🧥 Light jacket or cardigan over a layer")
    elif temperature_max >= 26:
        suggestions.append("👕 Light, breathable clothing")
    elif temperature_max >= 20:
        suggestions.append("👕 Comfortable light clothing")
    else:
        suggestions.append("👕 Long sleeves or a light layer")

    if weather_code in SNOW_WEATHER_CODES:
        suggestions.append("🥾 Waterproof boots and warm socks")
    elif precipitation_probability >= 40 or weather_code in WET_WEATHER_CODES:
        suggestions.append("🧥 Waterproof jacket and 🌂 an umbrella")
    if wind_speed >= 35:
        suggestions.append("🧥 A wind-resistant outer layer")

    return suggestions


def print_forecast(location: dict[str, Any], forecast: dict[str, Any]) -> None:
    daily = forecast.get("daily")
    required_fields = (
        "time",
        "weather_code",
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_probability_max",
        "wind_speed_10m_max",
    )
    if not isinstance(daily, dict) or any(
        not isinstance(daily.get(field), list) for field in required_fields
    ):
        raise ValueError("The forecast service returned incomplete daily data.")

    forecast_length = len(daily["time"])
    if forecast_length != FORECAST_DAYS or any(
        len(daily[field]) != forecast_length for field in required_fields
    ):
        raise ValueError("The forecast service did not return eight complete days.")

    area = location.get("admin1")
    place = location["name"]
    if area:
        place = f"{place}, {area}"
    if location.get("country"):
        place = f"{place}, {location['country']}"

    print(f"\nWeather and clothing suggestions for {place}")
    for index in range(forecast_length):
        date = datetime.strptime(daily["time"][index], "%Y-%m-%d")
        weather_code = daily["weather_code"][index]
        temperature_max = daily["temperature_2m_max"][index]
        temperature_min = daily["temperature_2m_min"][index]
        precipitation = daily["precipitation_probability_max"][index]
        wind_speed = daily["wind_speed_10m_max"][index]

        print(
            f"\n{date.strftime('%A, %B %d')}: "
            f"{WEATHER_DESCRIPTIONS.get(weather_code, 'Unknown conditions')}"
        )
        print(
            f"  High {temperature_max:.0f}°C / low {temperature_min:.0f}°C; "
            f"precipitation chance {precipitation}%; "
            f"max wind {wind_speed:.0f} km/h"
        )
        for suggestion in suggest_clothing(
            temperature_min,
            temperature_max,
            precipitation,
            wind_speed,
            weather_code,
        ):
            print(f"  Wear: {suggestion}")


def main() -> None:
    city = input("Enter a city or town: ").strip()
    if not city:
        print("Please enter a location.", file=sys.stderr)
        raise SystemExit(1)

    try:
        location = find_location(city)
        forecast = fetch_forecast(location)
        print_forecast(location, forecast)
    except (URLError, TimeoutError, ValueError) as error:
        print(f"Could not retrieve the forecast: {error}", file=sys.stderr)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
