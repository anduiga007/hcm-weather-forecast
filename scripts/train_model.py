from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.training.train import train_model


def main() -> None:
    print("Training CNN-BiLSTM-Attention model...")
    result = train_model()
    print("Training complete.")
    print("Metrics:", result["metrics"])


if __name__ == "__main__":
    main()
