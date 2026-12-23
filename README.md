# ISS Resupply Launch Planner

The ISS Resupply Launch Planner is a Python school project that estimates
which upcoming days could support a simulated rocket resupply mission to the
International Space Station.

The program does not schedule a real launch or control a rocket. It combines
publicly available ISS, weather, space-weather, and launch-pad data to present
pretend launch opportunities around Cape Canaveral, Florida.

## What it does

- Finds ISS passes above Cape Canaveral using the N2YO satellite API.
- Checks local weather conditions using Visual Crossing.
- Checks NOAA forecast data for geomagnetic activity.
- Checks upcoming launches at Cape Canaveral to avoid a busy launch pad.
- Accounts for a two-day buffer around scheduled pad activity.
- Schedules the simulated launch 10 minutes before a candidate ISS pass.
- Scores each possible launch window and identifies the strongest option.
- Displays a day-by-day GO, NO-GO, or rejected launch calendar.
- Allows the user to inspect individual dates and reasons.

## Requirements

- Python 3.11 or newer
- Internet access
- A free N2YO API key
- A free Visual Crossing API key

## Setup

1. Clone the repository:

```bash
git clone https://github.com/EColeshill8/Space-Launch-Simulator---Group-11.git
cd Space-Launch-Simulator---Group-11
```

2. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install the required packages:

```bash
python -m pip install -r requirements.txt
```

3. Create a `.env` file in the project root:

```powershell
Copy-Item .env.example .env
```

Add the API keys to `.env`:

```env
N2YO_API_KEY=your_n2yo_key
VC_API_KEY=your_visual_crossing_key
```

Never commit `.env` or paste real keys into source code.

## Run the application

```bash
python main.py
```

Enter the number of days to analyze when prompted. The application accepts up
to 60 days and displays:

- A launch calendar
- The best estimated launch window
- ISS pass elevation
- Launch score
- Reasons an option is GO or NO-GO
- The option to inspect a specific date

## Run with Docker

Build the image:

```bash
docker build -t iss-resupply-planner .
```

Run it with the local environment file:

```bash
docker run --rm -it --env-file .env iss-resupply-planner
```

## API services used

| Purpose | Service |
| --- | --- |
| ISS pass times and elevations | [N2YO](https://www.n2yo.com/) |
| Earth weather at Cape Canaveral | [Visual Crossing](https://www.visualcrossing.com/weather-api) |
| Geomagnetic activity | [NOAA Space Weather Prediction Center](https://www.swpc.noaa.gov/) |
| Launch pad schedule | [The Space Devs](https://thespacedevs.com/) |

## Project structure

```text
main.py                 Main console application and launch scoring
ISSPassAPI.py           N2YO ISS pass API integration
weatherAPI.py           Visual Crossing weather integration
spaceWeatherAPI.py      NOAA space-weather forecast integration
CanaveralPadBusyAPI.py  Cape Canaveral pad schedule integration
tests/                  Unit tests
```

## Running tests

```bash
python -m pip install pytest
python -m pytest -q
```
