from __future__ import annotations

import torch
import torch.nn as nn


class AttentionLayer(nn.Module):
    def __init__(self, hidden_size: int):
        super().__init__()
        self.score = nn.Linear(hidden_size, 1, bias=False)

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        weights = torch.softmax(self.score(inputs), dim=1)
        return torch.sum(inputs * weights, dim=1)


class CNNBiLSTMAttention(nn.Module):
    def __init__(
        self,
        n_features: int,
        horizon: int,
        n_targets: int,
        conv_filters: int = 64,
        lstm_hidden: int = 64,
        dropout: float = 0.2,
    ):
        super().__init__()
        self.horizon = horizon
        self.n_targets = n_targets

        self.conv = nn.Sequential(
            nn.Conv1d(n_features, conv_filters, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.Conv1d(conv_filters, conv_filters // 2, kernel_size=3, padding=1),
            nn.ReLU(),
        )
        self.lstm = nn.LSTM(
            input_size=conv_filters // 2,
            hidden_size=lstm_hidden,
            batch_first=True,
            bidirectional=True,
        )
        self.dropout = nn.Dropout(dropout)
        self.attention = AttentionLayer(hidden_size=lstm_hidden * 2)
        self.head = nn.Sequential(
            nn.Linear(lstm_hidden * 2, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, horizon * n_targets),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x.transpose(1, 2)
        x = self.conv(x)
        x = x.transpose(1, 2)
        x, _ = self.lstm(x)
        x = self.dropout(x)
        x = self.attention(x)
        x = self.head(x)
        return x.view(-1, self.horizon, self.n_targets)


def build_cnn_bilstm_attention_model(
    lookback: int,
    n_features: int,
    horizon: int,
    n_targets: int,
    learning_rate: float = 0.001,
) -> tuple[CNNBiLSTMAttention, torch.optim.Optimizer, nn.Module]:
    del lookback
    model = CNNBiLSTMAttention(n_features=n_features, horizon=horizon, n_targets=n_targets)
    optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
    loss_fn = nn.MSELoss()
    return model, optimizer, loss_fn
