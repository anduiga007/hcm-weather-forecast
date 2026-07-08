from __future__ import annotations

from pathlib import Path

import pandas as pd
import requests

from src.config import load_config, resolve_path

OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def _get_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False
    return session


def fetch_historical_weather(
    start_date: str | None = None,
    end_date: str | None = None,
    output_path: Path | None = None,
) -> pd.DataFrame:
    config = load_config()
    location = config["location"]
    data_cfg = config["data"]

    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "start_date": start_date or data_cfg["start_date"],
        "end_date": end_date or data_cfg["end_date"],
        "hourly": ",".join(data_cfg["features"]),
        "timezone": "Asia/Ho_Chi_Minh",
    }

    response = _get_session().get(OPEN_METEO_ARCHIVE_URL, params=params, timeout=120)
    response.raise_for_status()
    payload = response.json()

    hourly = payload["hourly"]
    frame = pd.DataFrame(
        {
            "datetime": pd.to_datetime(hourly["time"]),
            **{feature: hourly[feature] for feature in data_cfg["features"]},
        }
    )

    destination = output_path or resolve_path(data_cfg["raw_path"])
    destination.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(destination, index=False)
    return frame


def fetch_recent_weather(hours: int = 72) -> pd.DataFrame:
    config = load_config()
    location = config["location"]
    data_cfg = config["data"]

    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "hourly": ",".join(data_cfg["features"]) + ",uv_index",
        "past_hours": hours,
        "forecast_hours": 0,
        "timezone": "Asia/Ho_Chi_Minh",
    }

    response = _get_session().get(OPEN_METEO_FORECAST_URL, params=params, timeout=60)
    response.raise_for_status()
    payload = response.json()

    hourly = payload["hourly"]
    return pd.DataFrame(
        {
            "datetime": pd.to_datetime(hourly["time"]),
            "uv_index": hourly["uv_index"],
            **{feature: hourly[feature] for feature in data_cfg["features"]},
        }
    )

def fetch_current_aqi() -> float:
    config = load_config()
    lat = config["location"]["latitude"]
    lon = config["location"]["longitude"]
    url = "https://air-quality-api.open-meteo.com/v1/air-quality"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "european_aqi",
        "timezone": "Asia/Ho_Chi_Minh"
    }
    try:
        resp = _get_session().get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()["current"]["european_aqi"]
    except Exception:
        return 0.0
