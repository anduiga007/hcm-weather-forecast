from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset

from src.config import load_config, resolve_path
from src.data.preprocess import (
    CYCLICAL_COLUMNS,
    build_sequences,
    load_processed_data,
    time_series_split,
)
from src.models.attention_cnn_bilstm import build_cnn_bilstm_attention_model
from src.utils.metrics import evaluate_forecasts


def _to_loader(x: np.ndarray, y: np.ndarray, batch_size: int, shuffle: bool) -> DataLoader:
    dataset = TensorDataset(
        torch.from_numpy(x),
        torch.from_numpy(y),
    )
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle)


def train_model(device: str | None = None) -> dict:
    config = load_config()
    data_cfg = config["data"]
    model_cfg = config["model"]

    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"

    frame = load_processed_data()
    feature_columns = data_cfg["features"] + CYCLICAL_COLUMNS
    target_columns = data_cfg["targets"]

    x, y = build_sequences(
        frame=frame,
        lookback=model_cfg["lookback_hours"],
        horizon=model_cfg["forecast_horizon"],
        feature_columns=feature_columns,
        target_columns=target_columns,
        stride=model_cfg.get("sequence_stride", 1),
    )
    print(f"Built {len(x):,} training sequences", flush=True)

    x_train, x_val, x_test, y_train, y_val, y_test = time_series_split(
        x,
        y,
        train_ratio=model_cfg["train_ratio"],
        val_ratio=model_cfg["val_ratio"],
    )

    train_loader = _to_loader(x_train, y_train, model_cfg["batch_size"], shuffle=True)
    val_loader = _to_loader(x_val, y_val, model_cfg["batch_size"], shuffle=False)

    model, optimizer, loss_fn = build_cnn_bilstm_attention_model(
        lookback=model_cfg["lookback_hours"],
        n_features=len(feature_columns),
        horizon=model_cfg["forecast_horizon"],
        n_targets=len(target_columns),
        learning_rate=model_cfg["learning_rate"],
    )
    model.to(device)

    best_val_loss = float("inf")
    patience_counter = 0
    best_state = None
    history = {"loss": [], "val_loss": []}

    for _epoch in range(model_cfg["epochs"]):
        model.train()
        epoch_losses: list[float] = []
        for batch_x, batch_y in train_loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)

            optimizer.zero_grad()
            predictions = model(batch_x)
            loss = loss_fn(predictions, batch_y)
            loss.backward()
            optimizer.step()
            epoch_losses.append(float(loss.item()))

        model.eval()
        val_losses: list[float] = []
        with torch.no_grad():
            for batch_x, batch_y in val_loader:
                batch_x = batch_x.to(device)
                batch_y = batch_y.to(device)
                predictions = model(batch_x)
                val_losses.append(float(loss_fn(predictions, batch_y).item()))

        train_loss = float(np.mean(epoch_losses))
        val_loss = float(np.mean(val_losses))
        history["loss"].append(train_loss)
        history["val_loss"].append(val_loss)
        print(
            f"Epoch {_epoch + 1}: train_loss={train_loss:.5f}, val_loss={val_loss:.5f}",
            flush=True,
        )

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            patience_counter = 0
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        else:
            patience_counter += 1
            if patience_counter >= model_cfg["patience"]:
                break

    if best_state is not None:
        model.load_state_dict(best_state)

    model.eval()
    with torch.no_grad():
        predictions = model(torch.from_numpy(x_test).to(device)).cpu().numpy()

    metrics = evaluate_forecasts(y_test.reshape(-1), predictions.reshape(-1))

    model_path = resolve_path(model_cfg["model_path"])
    metrics_path = model_path.with_suffix(".metrics.json")
    model_path.parent.mkdir(parents=True, exist_ok=True)

    torch.save(
        {
            "state_dict": model.state_dict(),
            "feature_columns": feature_columns,
            "target_columns": target_columns,
            "model_config": {
                "lookback_hours": model_cfg["lookback_hours"],
                "forecast_horizon": model_cfg["forecast_horizon"],
                "n_features": len(feature_columns),
                "n_targets": len(target_columns),
            },
        },
        model_path,
    )

    payload = {
        "metrics": metrics,
        "history": history,
        "feature_columns": feature_columns,
        "target_columns": target_columns,
        "device": device,
    }
    metrics_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
