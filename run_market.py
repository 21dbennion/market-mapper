"""Command-line runner: python run_market.py "Thrift and resale (Utah County)" outdir"""
import os
import sys

from analysis import build_map, build_workbook, metrics
from finder import find
from markets import MARKETS


def load_key():
    key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if key:
        return key.strip()
    here = os.path.dirname(os.path.abspath(__file__))
    for name in ("places_key.txt", "places_key.txt.txt"):
        p = os.path.join(here, name)
        if os.path.exists(p):
            return open(p, encoding="utf-8").read().strip()
    sys.exit("No key: set GOOGLE_PLACES_API_KEY or put it in places_key.txt next to this script.")


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else list(MARKETS)[0]
    out = sys.argv[2] if len(sys.argv) > 2 else "."
    os.makedirs(out, exist_ok=True)
    df = find(load_key(), MARKETS[name])
    slug = name.split(" (")[0].lower().replace(" ", "-")
    df.to_csv(os.path.join(out, f"{slug}-raw.csv"), index=False)
    build_workbook(df, name, os.path.join(out, f"{slug}-market-map.xlsx"))
    build_map(df, name, os.path.join(out, f"{slug}-map.html"))
    print(metrics(df))
