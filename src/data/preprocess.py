from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from src.config import load_config, resolve_path

CYCLICAL_COLUMNS = [
    "hour_sin",
    "hour_cos",
    "day_sin",
    "day_cos",
]


def add_cyclical_features(frame: pd.DataFrame) -> pd.DataFrame:
    enriched = frame.copy()
    enriched["hour"] = enriched["datetime"].dt.hour
    enriched["day_of_year"] = enriched["datetime"].dt.dayofyear

    enriched["hour_sin"] = np.sin(2 * np.pi * enriched["hour"] / 24)
    enriched["hour_cos"] = np.cos(2 * np.pi * enriched["hour"] / 24)
    enriched["day_sin"] = np.sin(2 * np.pi * enriched["day_of_year"] / 365.25)
    enriched["day_cos"] = np.cos(2 * np.pi * enriched["day_of_year"] / 365.25)
    return enriched


def preprocess_weather_data(
    input_path: Path | None = None,
    output_path: Path | None = None,
    scaler_path: Path | None = None,
) -> tuple[pd.DataFrame, MinMaxScaler]:
    config = load_config()
    data_cfg = config["data"]

    source = input_path or resolve_path(data_cfg["raw_path"])
    destination = output_path or resolve_path(data_cfg["processed_path"])
    scaler_destination = scaler_path or resolve_path(data_cfg["scaler_path"])

    frame = pd.read_csv(source, parse_dates=["datetime"])
    frame = frame.sort_values("datetime").reset_index(drop=True)
    frame[data_cfg["features"]] = frame[data_cfg["features"]].interpolate(method="linear")
    frame[data_cfg["features"]] = frame[data_cfg["features"]].ffill().bfill()
    frame = add_cyclical_features(frame)

    model_columns = data_cfg["features"] + CYCLICAL_COLUMNS
    scaler = MinMaxScaler()
    frame[model_columns] = scaler.fit_transform(frame[model_columns])

    destination.parent.mkdir(parents=True, exist_ok=True)
    scaler_destination.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(destination, index=False)
    joblib.dump({"scaler": scaler, "columns": model_columns}, scaler_destination)
    return frame, scaler


def load_processed_data(path: Path | None = None) -> pd.DataFrame:
    config = load_config()
    processed_path = path or resolve_path(config["data"]["processed_path"])
    return pd.read_csv(processed_path, parse_dates=["datetime"])


def build_sequences(
    frame: pd.DataFrame,
    lookback: int,
    horizon: int,
    feature_columns: list[str],
    target_columns: list[str],
    stride: int = 1,
) -> tuple[np.ndarray, np.ndarray]:
    values = frame[feature_columns].to_numpy(dtype=np.float32)
    targets = frame[target_columns].to_numpy(dtype=np.float32)

    x_windows = np.lib.stride_tricks.sliding_window_view(values, lookback, axis=0)
    y_windows = np.lib.stride_tricks.sliding_window_view(targets, horizon, axis=0)

    sample_count = len(values) - lookback - horizon + 1
    x = x_windows[:sample_count].swapaxes(1, 2).copy()
    y = y_windows[lookback : lookback + sample_count].swapaxes(1, 2).copy()

    if stride > 1:
        x = x[::stride]
        y = y[::stride]

    return x.astype(np.float32), y.astype(np.float32)


def time_series_split(
    x: np.ndarray,
    y: np.ndarray,
    train_ratio: float,
    val_ratio: float,
) -> tuple[np.ndarray, ...]:
    total = len(x)
    train_end = int(total * train_ratio)
    val_end = train_end + int(total * val_ratio)

    x_train, y_train = x[:train_end], y[:train_end]
    x_val, y_val = x[train_end:val_end], y[train_end:val_end]
    x_test, y_test = x[val_end:], y[val_end:]
    return x_train, x_val, x_test, y_train, y_val, y_test
