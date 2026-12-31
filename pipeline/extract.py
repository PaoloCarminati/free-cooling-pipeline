"""Step 1 - Extract: download hourly temperatures and save them unchanged (bronze layer)."""
import json
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from pipeline.settings import BRONZE

API_URL = "https://archive-api.open-meteo.com/v1/archive"
PAUSE_SECONDS = 3  # respect the limits of the free service
ATTEMPTS = 4


def download(city, year):
    """Ask the API for one city and one year. Try again if the service is busy."""
    parameters = {
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "start_date": f"{year}-01-01",
        "end_date": f"{year}-12-31",
        "hourly": "temperature_2m",
        "models": "era5",     # one single source for all years, so that they are comparable
        "timezone": "GMT",    # no daylight saving time: every day has 24 hours
    }
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urlopen(f"{API_URL}?{urlencode(parameters)}", timeout=60) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError) as error:
            temporary = not isinstance(error, HTTPError) or error.code == 429 or error.code >= 500
            if not temporary or attempt == ATTEMPTS:
                raise
            time.sleep(20 * attempt)


def extract(config):
    """Download only the files that are not there yet."""
    BRONZE.mkdir(parents=True, exist_ok=True)
    downloaded = 0
    for city in config["cities"]:
        for year in config["years"]:
            path = BRONZE / f"{city['name']}_{year}.json"
            if path.exists():
                continue
            content = download(city, year)
            # Write to a temporary file first: an interrupted download never looks complete
            temporary_path = path.with_suffix(".tmp")
            temporary_path.write_text(json.dumps(content), encoding="utf-8")
            temporary_path.replace(path)
            downloaded += 1
            time.sleep(PAUSE_SECONDS)
    return downloaded
