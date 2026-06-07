import os
import requests
from dotenv import load_dotenv
from pathlib import Path
from config.city_mapping import CITY_MAP
env_path = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(env_path, override=True)

API_KEY = os.getenv("WEATHER_API_KEY")

def get_weather(city):
    city = CITY_MAP.get(city, city)

    url = (
        f"https://api.openweathermap.org/data/2.5/weather"
        f"?q={city}&appid={API_KEY}&units=metric"
    )

    response = requests.get(url)
    data = response.json()

    if "name" not in data:
      return {
        "error": data.get("message", "Weather unavailable")
      }

    return {
    "city": data["name"],
    "temperature": data["main"]["temp"],
    "condition": data["weather"][0]["main"],
    "description": data["weather"][0]["description"]
    }    