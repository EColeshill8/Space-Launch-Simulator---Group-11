#!/usr/bin/python
"""
NOAA Space Weather - Launch Viability Report
=============================================
Combines the NOAA 3-day Kp forecast (high confidence) with the 27-day
outlook (low confidence) to give a rough month-long picture.

A day is marked NO-GO if any Kp value reaches >= 4 (moderate storm).

Data sources (no API key required):
  3-day forecast : https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json
  27-day outlook : https://services.swpc.noaa.gov/text/27-day-outlook.txt
"""

import requests
from datetime import datetime, timezone, timedelta
from collections import defaultdict


# --- Configuration ---
KP_THRESHOLD   = 4   # Kp >= this = NO-GO
PLANNING_DAYS  = 30  # Days to include in report
FORECAST_DAYS  = 3   # Days covered by the high-confidence 3-day forecast

# --- NOAA endpoints ---
KP_FORECAST_URL = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json"
KP_CURRENT_URL  = "https://services.swpc.noaa.gov/json/planetary_k_index_1m.json"
OUTLOOK_27D_URL = "https://services.swpc.noaa.gov/text/27-day-outlook.txt"


def fetch_kp_forecast():
    """
    Fetch the precise 3-day Kp forecast from NOAA.
    Returns dict of {date_str: max_kp}.
    """
    response = requests.get(KP_FORECAST_URL, timeout=10)
    response.raise_for_status()
    raw = response.json()

    today = datetime.now(timezone.utc).date()
    daily_kp = defaultdict(list)
    for entry in raw:
        try:
            time_tag = entry['time_tag'].replace('T', ' ').replace('Z', '').strip()
            dt = datetime.strptime(time_tag, '%Y-%m-%d %H:%M:%S')
            if dt.date() < today:          # skip historical observed data
                continue
            date_str = dt.strftime('%Y-%m-%d')
            kp_value = float(entry['kp'])
            daily_kp[date_str].append(kp_value)
        except (ValueError, KeyError):
            continue

    return {date: max(values) for date, values in daily_kp.items()}


def fetch_27day_outlook():
    """
    Fetch and parse the 27-day outlook text file from NOAA.
    Returns dict of {date_str: kp_index} where kp_index is the
    forecast largest daily Kp value (whole number, low confidence).
    """
    response = requests.get(OUTLOOK_27D_URL, timeout=10)
    response.raise_for_status()
    lines = response.text.splitlines()

    outlook = {}
    for line in lines:
        if line.startswith('#') or line.startswith(':') or not line.strip():
            continue
        parts = line.split()
        if len(parts) >= 6:
            try:
                date_str_raw = f"{parts[0]} {parts[1]} {parts[2]}"
                dt = datetime.strptime(date_str_raw, '%Y %b %d')
                date_str = dt.strftime('%Y-%m-%d')
                kp_value = float(parts[5])
                outlook[date_str] = kp_value
            except (ValueError, IndexError):
                continue

    return outlook


def fetch_current_kp():
    """Fetch the most recent observed Kp value."""
    response = requests.get(KP_CURRENT_URL, timeout=10)
    response.raise_for_status()
    data = response.json()
    if data:
        kp = data[-1].get('kp_index')
        return float(kp) if kp is not None else 0.0
    return None


def evaluate_days(forecast_3day, outlook_27day):
    """
    Build a day-by-day launch viability assessment for the planning window.
    3-day forecast takes priority; 27-day fills in the rest.

    Returns a list of dicts with keys:
        date, kp_max, confidence, status, reason
    """
    today = datetime.now(timezone.utc).date()
    results = []

    for i in range(PLANNING_DAYS):
        day = today + timedelta(days=i)
        date_str = str(day)

        kp = None
        confidence = None

        if date_str in forecast_3day:
            kp = forecast_3day[date_str]
            confidence = 'HIGH'
        elif date_str in outlook_27day:
            kp = outlook_27day[date_str]
            confidence = 'LOW'

        if kp is not None:
            if kp >= KP_THRESHOLD:
                status = 'NO-GO'
                reason = f'Kp = {kp:.0f} (>= {KP_THRESHOLD}, geomagnetic storm risk)'
            else:
                status = 'GO'
                reason = f'Kp = {kp:.0f} (below threshold)'
        else:
            status = 'UNKNOWN'
            confidence = 'N/A'
            reason = 'No forecast data available for this date'

        results.append({
            'date': date_str,
            'kp_max': kp,
            'confidence': confidence,
            'status': status,
            'reason': reason,
        })

    return results


def print_report(results, current_kp):
    """Print the plain text launch viability report."""
    now = datetime.now(timezone.utc)
    today = now.date()

    go_days      = [r for r in results if r['status'] == 'GO']
    nogo_days    = [r for r in results if r['status'] == 'NO-GO']
    unknown_days = [r for r in results if r['status'] == 'UNKNOWN']
    high_conf    = [r for r in results if r['confidence'] == 'HIGH']
    low_conf     = [r for r in results if r['confidence'] == 'LOW']

    print('=' * 65)
    print('  SPACE WEATHER LAUNCH VIABILITY REPORT')
    print(f'  Generated : {now.strftime("%Y-%m-%d %H:%M UTC")}')
    print(f'  Source    : NOAA Space Weather Prediction Center')
    print(f'  No-go     : Kp >= {KP_THRESHOLD} (moderate geomagnetic storm)')
    print('=' * 65)

    if current_kp is not None:
        flag = ' *** ACTIVE STORM ***' if current_kp >= KP_THRESHOLD else ' (nominal)'
        print(f'\n  Current Kp index: {current_kp:.1f}{flag}')

    print(f'\n  Planning window : {today} to {today + timedelta(days=PLANNING_DAYS - 1)}')
    print(f'  High confidence : Days 1-{len(high_conf)} (3-day NOAA forecast)')
    print(f'  Low confidence  : Days {len(high_conf)+1}-{len(high_conf)+len(low_conf)} (27-day solar rotation outlook)')

    print(f'\n  Summary:')
    print(f'    GO      : {len(go_days)} day(s)')
    print(f'    NO-GO   : {len(nogo_days)} day(s)')
    print(f'    UNKNOWN : {len(unknown_days)} day(s)')

    if nogo_days:
        print(f'\n  NO-GO dates:')
        print(f'  {"Date":<13} {"Conf":<7} {"Notes"}')
        print(f'  {"-"*13} {"-"*7} {"-"*32}')
        for r in nogo_days:
            day = datetime.strptime(r['date'], '%Y-%m-%d').date()
            weekend = ' (Sat)' if day.weekday() == 5 else ' (Sun)' if day.weekday() == 6 else ''
            print(f'  {r["date"]:<13} {r["confidence"]:<7} {r["reason"]}{weekend}')
    else:
        print(f'\n  No NO-GO days forecast in the planning window.')

    print()
    print('  CONFIDENCE NOTES:')
    print('  HIGH = 3-day NOAA forecast. Reliable.')
    print('  LOW  = 27-day solar rotation outlook. Based on the idea that')
    print('         active solar regions repeat every ~27 days as the Sun')
    print('         rotates. Treat as a rough guide only, not a firm forecast.')
    print('  Re-run this script daily to keep the forecast window current.')
    print('=' * 65)


def main():
    print('Fetching NOAA space weather data...\n')

    try:
        forecast_3day = fetch_kp_forecast()
        print(f'  3-day forecast  : {len(forecast_3day)} day(s) retrieved')
    except Exception as e:
        print(f'ERROR fetching 3-day forecast: {e}')
        forecast_3day = {}

    try:
        outlook_27day = fetch_27day_outlook()
        print(f'  27-day outlook  : {len(outlook_27day)} day(s) retrieved')
    except Exception as e:
        print(f'ERROR fetching 27-day outlook: {e}')
        outlook_27day = {}

    try:
        current_kp = fetch_current_kp()
        print(f'  Current Kp      : {current_kp}')
    except Exception as e:
        print(f'WARNING fetching current Kp: {e}')
        current_kp = None

    print()
    results = evaluate_days(forecast_3day, outlook_27day)
    print_report(results, current_kp)


if __name__ == '__main__':
    main()