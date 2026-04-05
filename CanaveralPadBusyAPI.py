# This module calls the pad schedule for the next 60 at pad SLC-40 at Cape Canaveral
# And returns no go dates to launch a resupply mission to the ISS using a 
# SpaceX Dragon on a Falcon 9 rocket.

# kennedyPad.py

import requests
from datetime import datetime, timezone, timedelta

PAD_NAME = "Space Launch Complex 40"
PAD_BUFFER_DAYS = 2

# Return date block the pad is busy!
def get_pad_block_windows(days_ahead=60):
    now = datetime.now(timezone.utc)
    end = now + timedelta(days=days_ahead)

    url = "https://ll.thespacedevs.com/2.2.0/launch/"

    # Set location and timewindow parameters for api call
    params = {
        "window_start__gte": now.isoformat(),
        "window_start__lte": end.isoformat(),
        "location__name": "Cape Canaveral",
        "limit": 50
    }

    # Call api
    response = requests.get(url, params=params)
    response.raise_for_status()
    data = response.json()

    blocked_windows = []

    # Parse data for SLC-40 pad
    for launch in data["results"]:
        pad = launch["pad"]["name"]

        if pad == PAD_NAME:
            launch_time = datetime.fromisoformat(
                launch["window_start"].replace("Z", "+00:00")
            )

            start_block = launch_time - timedelta(days=PAD_BUFFER_DAYS)
            end_block = launch_time + timedelta(days=PAD_BUFFER_DAYS)

            blocked_windows.append((start_block, end_block))

    # Sort by start time
    blocked_windows.sort(key=lambda x: x[0])

    # Merge together overlapping windows
    merged_windows = merge_windows(blocked_windows)

    return merged_windows

# Function to merge overlapping blocked off times
def merge_windows(windows):
    if not windows:
        return []

    # Sort by start time
    windows.sort(key=lambda x: x[0])

    merged = [windows[0]]

    for current_start, current_end in windows[1:]:
        last_start, last_end = merged[-1]

        # If overlapping or touching
        if current_start <= last_end + timedelta(days=1):   # If only one day gap, treat it as being blocked too
            merged[-1] = (last_start, max(last_end, current_end))
        else:
            merged.append((current_start, current_end))

    return merged