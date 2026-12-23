import requests
import os
from datetime import datetime, UTC

ISS_NORAD_ID = 25544

# Cape Canaveral launch area
CAPE_LAT = 28.3922
CAPE_LON = -80.6077
CAPE_ALT = 0


class ISSPassAPI:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.n2yo.com/rest/v1/satellite"

    def get_candidate_passes(
        self,
        days: int = 60,
        min_elevation: float = 30,
        lat: float = CAPE_LAT,
        lon: float = CAPE_LON,
        alt: float = CAPE_ALT,
    ):
        url = (
            f"{self.base_url}/radiopasses/"
            f"{ISS_NORAD_ID}/{lat}/{lon}/{alt}/{days}/{int(min_elevation)}"
            f"?apiKey={self.api_key}"
        )

        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise ValueError(f"N2YO API error: {data['error']}")

        passes = data.get("passes", [])

        filtered = []
        for p in passes:
            start_utc = p["startUTC"]
            end_utc = p["endUTC"]
            max_utc = p.get("maxUTC", start_utc)
            max_el = p["maxEl"]

            filtered.append({
                "start_time_utc": datetime.fromtimestamp(start_utc, UTC),
                "max_time_utc": datetime.fromtimestamp(max_utc, UTC),
                "end_time_utc": datetime.fromtimestamp(end_utc, UTC),
                "max_elevation": max_el,
                "duration_seconds": end_utc - start_utc
            })

        return filtered

"""
if __name__ == "__main__":
    API_KEY = os.getenv("N2YO_API_KEY")
    if not API_KEY:
        raise ValueError("N2YO_API_KEY was not loaded from the environment")

    service = ISSPassAPI(API_KEY)

    candidate_passes = service.get_candidate_passes(
        days=60,
        min_elevation=30
    )

    if not candidate_passes:
        print("No candidate passes found.")
    else:
        for p in candidate_passes:
            start = p["start_time_utc"].strftime("%Y-%m-%d %H:%M:%S")
            end = p["end_time_utc"].strftime("%Y-%m-%d %H:%M:%S")
            elevation = p["max_elevation"]
            duration = p["duration_seconds"]

            print(
                f"Pass from {start} to {end} | "
                f"max elevation: {elevation:.2f} | "
                f"duration: {duration}s"
            )

            """