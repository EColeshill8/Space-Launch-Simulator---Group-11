from datetime import timedelta, datetime
from spaceWeatherAPI import fetch_kp_forecast, fetch_27day_outlook, evaluate_days
from CanaveralPadBusyAPI import get_pad_block_windows
from ISSPassAPI import ISSPassAPI
from weatherAPI import get_weather_go_days
from dotenv import load_dotenv
from colorama import Fore, init
import os

init(autoreset=True)

LAUNCH_OFFSET_MINUTES = 10


# --- HELPERS ---
def is_pad_available(launch_time, blocked_windows):
    for start, end in blocked_windows:
        if start <= launch_time <= end:
            return False
    return True


def build_space_weather_dict(results):
    return {d["date"]: d for d in results}


# --- WHY GOOD ---
def explain_good(w, space_weather, earth_weather):
    reasons = []
    date_str = w["launch_time_utc"].date().isoformat()

    sw = space_weather.get(date_str)
    if sw:
        if sw["kp_max"] is not None and sw["kp_max"] <= 2:
            reasons.append("Low solar activity")
        elif sw["kp_max"] is not None:
            reasons.append(f"Kp={sw['kp_max']} (acceptable)")

        if sw["confidence"] == "HIGH":
            reasons.append("High forecast confidence")
    else:
        reasons.append("No solar data")

    if date_str in earth_weather:
        if earth_weather[date_str] == "GO":
            reasons.append("Clear weather")
    else:
        reasons.append("Weather unknown")

    if w["elevation"] >= 60:
        reasons.append("Excellent ISS alignment")
    elif w["elevation"] >= 40:
        reasons.append("Good ISS alignment")

    return ", ".join(reasons)


# --- SCORING ---
def score_launch(w, space_weather, earth_weather):
    score = 100
    date_str = w["launch_time_utc"].date().isoformat()

    sw = space_weather.get(date_str)
    if sw:
        if sw["confidence"] == "LOW":
            score -= 10
        if sw["kp_max"] and sw["kp_max"] >= 3:
            score -= 15

    if date_str in earth_weather and earth_weather[date_str] == "NO-GO":
        score -= 50

    score += w["elevation"] * 0.2

    score = max(0, min(100, score))

    return round(score, 1)


# --- FILTER RANGE ---
def filter_by_days(valid_windows, days):
    today = datetime.utcnow().date()
    end = today + timedelta(days=days)

    return [
        w for w in valid_windows
        if today <= w["launch_time_utc"].date() <= end
    ]


# --- MAIN CALCULATION ---
def calculate_launch_windows(api_key):
    print("Fetching data...\n")

    forecast = fetch_kp_forecast()
    outlook = fetch_27day_outlook()
    space_weather_raw = evaluate_days(forecast, outlook)
    space_weather = build_space_weather_dict(space_weather_raw)

    earth_weather = get_weather_go_days()
    blocked_windows = get_pad_block_windows()

    iss_api = ISSPassAPI(api_key)
    passes = iss_api.get_candidate_passes()

    valid = []
    rejected = {}

    for p in passes:
        launch_time = p["start_time_utc"] - timedelta(minutes=LAUNCH_OFFSET_MINUTES)
        date_str = launch_time.date().isoformat()

        reasons = []

        sw = space_weather.get(date_str)
        if sw and sw["status"] == "NO-GO":
            reasons.append("Space weather")

        if date_str in earth_weather and earth_weather[date_str] == "NO-GO":
            reasons.append("Bad weather")

        if not is_pad_available(launch_time, blocked_windows):
            reasons.append("Pad busy")

        if reasons:
            rejected.setdefault(date_str, set()).update(reasons)
            continue

        entry = {
            "launch_time_utc": launch_time,
            "iss_pass_time_utc": p["start_time_utc"],
            "elevation": p["max_elevation"]
        }

        entry["score"] = score_launch(entry, space_weather, earth_weather)
        entry["why_good"] = explain_good(entry, space_weather, earth_weather)

        valid.append(entry)

    return valid, rejected, passes, space_weather, earth_weather, blocked_windows


# --- CALENDAR ---
def print_calendar(valid_windows, rejected, days):
    print("\nLAUNCH CALENDAR\n")

    today = datetime.utcnow().date()

    best_per_day = {}
    for w in valid_windows:
        d = w["launch_time_utc"].date().isoformat()
        if d not in best_per_day or w["score"] > best_per_day[d]["score"]:
            best_per_day[d] = w

    for i in range(days):
        d = today + timedelta(days=i)
        ds = d.isoformat()

        if ds in best_per_day:
            score = best_per_day[ds]["score"]
            print(Fore.GREEN + f"{ds}  ✔  (Score: {score})")
        else:
            reason = ", ".join(rejected.get(ds, ["No ISS Passes"]))
            print(Fore.RED + f"{ds}  ✖  ({reason})")


# --- BEST WINDOW ---
def print_best_window(valid_windows):
    if not valid_windows:
        print(Fore.RED + "\nNo valid launch windows.")
        return

    best = max(valid_windows, key=lambda x: x["score"])

    print(Fore.GREEN + "\nBEST LAUNCH WINDOW\n")
    print(f"Launch Time : {best['launch_time_utc']} UTC")
    print(f"ISS Pass    : {best['iss_pass_time_utc']} UTC")
    print(f"Elevation   : {best['elevation']}°")
    print(f"Score       : {best['score']}")
    print(f"Why Good    : {best['why_good']}")


# --- INSPECT ---
def inspect_day(valid_windows, rejected, all_passes, space_weather, earth_weather, blocked_windows):
    valid_by_date = {}

    for w in valid_windows:
        d = w["launch_time_utc"].date().isoformat()
        valid_by_date.setdefault(d, []).append(w)

    while True:
        user = input("\nEnter a date (YYYY-MM-DD) to inspect or 'q' to quit: ")

        if user.lower() == 'q':
            break

        # Validate date format
        try:
            user_date = datetime.fromisoformat(user).date()
            user = user_date.isoformat()  # normalize input
        except ValueError:
            print(Fore.YELLOW + "Invalid date format. Please use YYYY-MM-DD.")
            continue

        if user.lower() == 'q':
            break

        print(f"\nANALYSIS FOR {user}\n")

        found = False

        # VALID
        if user in valid_by_date:
            print(Fore.GREEN + "VALID OPTIONS\n")
            for w in valid_by_date[user]:
                print(f"Launch Time : {w['launch_time_utc']} UTC")
                print(f"ISS Pass    : {w['iss_pass_time_utc']} UTC")
                print(f"Elevation   : {w['elevation']}°")
                print(f"Score       : {w['score']}")
                print(f"Why Good    : {w['why_good']}")
                print("-" * 40)
            found = True

        # REJECTED
        print(Fore.RED + "\nREJECTED OPTIONS\n")

        valid_times = {
            w["launch_time_utc"] for w in valid_windows
        }

        for p in all_passes:
            launch_time = p["start_time_utc"] - timedelta(minutes=LAUNCH_OFFSET_MINUTES)
            date_str = launch_time.date().isoformat()

            if date_str != user:
                continue

            # Skip anything already marked as valid
            if launch_time in valid_times:
                continue

            found = True
            reasons = []

            sw = space_weather.get(date_str)
            if sw and sw["status"] == "NO-GO":
                reasons.append("Space weather")

            if date_str in earth_weather and earth_weather[date_str] == "NO-GO":
                reasons.append("Bad weather")

            if not is_pad_available(launch_time, blocked_windows):
                reasons.append("Pad busy")

            score = 50 - len(reasons) * 15 + p["max_elevation"] * 0.1
            score = max(0, min(100, score))

            print(f"Launch Time : {launch_time} UTC")
            print(f"ISS Pass    : {p['start_time_utc']} UTC")
            print(f"Elevation   : {p['max_elevation']}°")
            print(f"Score       : {round(score,1)}")
            print(f"Why Not     : {', '.join(reasons) if reasons else 'No ISS Passes'}")
            print("-" * 40)

        if not found:
            print("No ISS passes on this date.")


# --- UI ---
def run_ui():
    print("=== ISS RESUPPLY LAUNCH PLANNER ===\n")

    try:
        days = int(input("Enter number of days to analyze (max 60): "))
    except:
        days = 30

    days = min(days, 60)

    load_dotenv()
    api_key = os.getenv("N2YO_API_KEY")

    valid, rejected, all_passes, space_weather, earth_weather, blocked_windows = calculate_launch_windows(api_key)

    valid = filter_by_days(valid, days)

    print_calendar(valid, rejected, days)
    print_best_window(valid)

    inspect_day(valid, rejected, all_passes, space_weather, earth_weather, blocked_windows)


# --- ENTRY ---
if __name__ == "__main__":
    run_ui()