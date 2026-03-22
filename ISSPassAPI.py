import requests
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
        days: int = 10,
        min_visibility: int = 20, # Minimum visibility duration in seconds
        min_elevation: float = 50.0, # Minimum elevation in degrees above horizon
        lat: float = CAPE_LAT,
        lon: float = CAPE_LON,
        alt: float = CAPE_ALT,
    ):
        
        # Return all ISS passes above the acceptable elevation threshold.
        
        url = (
            f"{self.base_url}/visualpasses/"
            f"{ISS_NORAD_ID}/{lat}/{lon}/{alt}/{days}/{min_visibility}/"
            f"&apiKey={self.api_key}"
        )

        response = requests.get(url, timeout=20)
        response.raise_for_status()
        data = response.json()

        if "error" in data:
            raise ValueError(f"N2YO API error: {data['error']}")

        passes = data.get("passes", [])

        filtered = []
        for p in passes:
            if p["maxEl"] >= min_elevation:
                filtered.append({
                    "start_time_utc": datetime.fromtimestamp(p["startUTC"], UTC),
                    "max_time_utc": datetime.fromtimestamp(p["maxUTC"], UTC),
                    "end_time_utc": datetime.fromtimestamp(p["endUTC"], UTC),
                    "max_elevation": p["maxEl"],
                    "duration_seconds": p["duration"]
                })

        return filtered