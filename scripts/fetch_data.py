from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data.fetch import fetch_historical_weather


def main() -> None:
    print("Fetching historical weather data for Ho Chi Minh City...")
    frame = fetch_historical_weather()
    print(f"Saved {len(frame):,} hourly records to data/raw/hcm_hourly.csv")


if __name__ == "__main__":
    main()
