from __future__ import annotations

import numpy as np
import pandas as pd
import torch

from src.config import load_config, resolve_path
from src.data.preprocess import CYCLICAL_COLUMNS, add_cyclical_features
from src.models.attention_cnn_bilstm import CNNBiLSTMAttention


def load_artifacts(device: str | None = None) -> tuple[CNNBiLSTMAttention, dict, dict]:
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    config = load_config()
    model_path = resolve_path(config["model"]["model_path"])
    scaler_path = resolve_path(config["data"]["scaler_path"])

    checkpoint = torch.load(model_path, map_location=device, weights_only=False)
    model_cfg = checkpoint["model_config"]
    model = CNNBiLSTMAttention(
        n_features=model_cfg["n_features"],
        horizon=model_cfg["forecast_horizon"],
        n_targets=model_cfg["n_targets"],
    )
    model.load_state_dict(checkpoint["state_dict"])
    model.to(device)
    model.eval()

    import joblib

    scaler_bundle = joblib.load(scaler_path)
    return model, scaler_bundle, config


def prepare_inference_window(
    recent_data: pd.DataFrame,
    scaler_bundle: dict,
    lookback: int,
) -> np.ndarray:
    frame = add_cyclical_features(recent_data.copy())
    columns = scaler_bundle["columns"]
    scaler = scaler_bundle["scaler"]

    frame[columns] = scaler.transform(frame[columns])
    window = frame[columns].tail(lookback).to_numpy(dtype=np.float32)
    return np.expand_dims(window, axis=0)


def inverse_transform_targets(
    predictions: np.ndarray,
    scaler_bundle: dict,
    target_columns: list[str],
) -> np.ndarray:
    scaler = scaler_bundle["scaler"]
    columns = scaler_bundle["columns"]
    restored = np.zeros((predictions.shape[0], len(columns)), dtype=np.float32)

    for step in range(predictions.shape[0]):
        for target_index, target_name in enumerate(target_columns):
            column_index = columns.index(target_name)
            restored[step, column_index] = predictions[step, target_index]

    inverse = scaler.inverse_transform(restored)
    target_indices = [columns.index(name) for name in target_columns]
    return inverse[:, target_indices]


def run_forecast(recent_data: pd.DataFrame, device: str | None = None) -> pd.DataFrame:
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    model, scaler_bundle, config = load_artifacts(device=device)
    lookback = config["model"]["lookback_hours"]
    horizon = config["model"]["forecast_horizon"]
    target_columns = config["data"]["targets"]

    window = prepare_inference_window(recent_data, scaler_bundle, lookback)
    window = np.array(window, copy=True)
    with torch.no_grad():
        raw_predictions = (
            model(torch.from_numpy(window).to(device)).cpu().numpy()[0]
        )
    restored = inverse_transform_targets(raw_predictions, scaler_bundle, target_columns)

    start_time = recent_data["datetime"].iloc[-1] + pd.Timedelta(hours=1)
    timestamps = pd.date_range(start=start_time, periods=horizon, freq="h")

    return pd.DataFrame(
        {
            "datetime": timestamps,
            "temperature_2m": restored[:, 0],
            "precipitation": np.maximum(restored[:, 1], 0.0),
        }
    )
