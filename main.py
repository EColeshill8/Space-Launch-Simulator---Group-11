from datetime import timedelta
from spaceWeatherAPI import fetch_kp_forecast, fetch_27day_outlook, evaluate_days
from CanaveralPadBusyAPI import get_pad_block_windows
from ISSPassAPI import ISSPassAPI
from weatherAPI import get_weather_go_days
from dotenv import load_dotenv
import os

LAUNCH_OFFSET_MINUTES = 10


# Space weather check function
def is_space_weather_go(date_str, weather_results):
    for day in weather_results:
        if day["date"] == date_str:
            if day["status"] == "NO-GO":
                return False
            else:
                return True   # GO or UNKNOWN = allow
    return True  # No data = allow


# Pad availability check function
def is_pad_available(launch_time, blocked_windows):
    for start, end in blocked_windows:
        if start <= launch_time <= end:
            return False
    return True


def calculate_launch_windows(api_key):
    # Fetch ALL data
    print("Fetching space weather...")
    forecast_3day = fetch_kp_forecast()
    outlook_27day = fetch_27day_outlook()
    space_weather_results = evaluate_days(forecast_3day, outlook_27day)

    print("Fetching Earth weather...")
    earth_weather = get_weather_go_days()

    print("Fetching pad schedule...")
    blocked_windows = get_pad_block_windows()

    print("Fetching ISS passes...")
    iss_api = ISSPassAPI(api_key)
    passes = iss_api.get_candidate_passes()

    valid_launches = []

    for p in passes:
        pass_start = p["start_time_utc"]

        # Compute launch time
        launch_time = pass_start - timedelta(minutes=LAUNCH_OFFSET_MINUTES)
        date_str = launch_time.date().isoformat()

        # Consider space weather
        if not is_space_weather_go(date_str, space_weather_results):
            continue

        # Consider Earth weather
        if date_str in earth_weather:
            if earth_weather[date_str] == "NO-GO":
                continue

        # Consider pad availability
        if not is_pad_available(launch_time, blocked_windows):
            continue

        # Valid window
        valid_launches.append({
            "launch_time_utc": launch_time,
            "iss_pass_time_utc": pass_start,
            "elevation": p["max_elevation"]
        })

    return valid_launches


#Print function for launch windows
def print_launch_windows(windows):
    if not windows:
        print("\nNo valid launch windows found.")
        return

    print("\nVALID ISS RESUPPLY LAUNCH WINDOWS\n")
    for w in windows:
        print(f"Launch Time : {w['launch_time_utc']} UTC")
        print(f"ISS Pass    : {w['iss_pass_time_utc']} UTC")
        print(f"Elevation   : {w['elevation']}°")
        print("-" * 40)


if __name__ == "__main__":
    # Space weather api key from .env file
    load_dotenv()
    API_KEY = os.getenv("N2YO_API_KEY")

    windows = calculate_launch_windows(API_KEY)
    print_launch_windows(windows)