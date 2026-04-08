from dotenv import load_dotenv
import os
import urllib.request
import json
from datetime import date, timedelta

def get_weather_go_days():
    load_dotenv()
    API_KEY = os.getenv("VC_API_KEY")

    if not API_KEY:
        raise ValueError("VC_API_KEY was not loaded from .env")

    LAT = 28.3922
    LON = -80.6077

    MAX_WIND = 30
    MAX_GUST = 40
    MAX_PRECIP = 1.0
    MIN_VIS = 5
    MAX_CLOUD = 90

    BAD_CONDITIONS = ["rain", "storm", "thunder", "snow"]

    today = date.today()
    end_date = today + timedelta(days=59)

    url = f"https://weather.visualcrossing.com/VisualCrossingWebServices/rest/services/timeline/{LAT},{LON}/{today}/{end_date}?key={API_KEY}&unitGroup=metric&include=days&contentType=json"

    with urllib.request.urlopen(url) as response:
        data = json.load(response)

    weather_results = {}
    go_days = {}

    for day in data["days"]:
        date_str = day["datetime"]
        wind = day["windspeed"]
        gust = day["windgust"]
        precip = day["precip"]
        visibility = day["visibility"]
        cloud = day["cloudcover"]
        condition = (day.get("conditions") or "").lower()

        if (
            wind > MAX_WIND or
            gust > MAX_GUST or
            precip > MAX_PRECIP or
            visibility < MIN_VIS or
            cloud > MAX_CLOUD or
            any(bad in condition for bad in BAD_CONDITIONS)
        ):
            weather_results[date_str] = "NO-GO"
        else:
            weather_results[date_str] = "GO"
            go_days[date_str] = "GO"

    return weather_results