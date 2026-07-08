from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data.preprocess import preprocess_weather_data


def main() -> None:
    print("Preprocessing weather data...")
    frame, _ = preprocess_weather_data()
    print(f"Processed {len(frame):,} records -> data/processed/hcm_processed.csv")


if __name__ == "__main__":
    main()
