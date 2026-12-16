"""Find businesses in a market with Google Places API (New) Text Search."""
import re
import time

import pandas as pd
import requests

URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = ["places.id", "places.displayName", "places.formattedAddress", "places.location",
          "places.websiteUri", "places.userRatingCount", "places.rating", "places.primaryType",
          "places.types", "places.businessStatus", "nextPageToken"]


def search(api_key, query, session=requests, log=print):
    headers = {"Content-Type": "application/json", "X-Goog-Api-Key": api_key,
               "X-Goog-FieldMask": ",".join(FIELDS)}
    body = {"textQuery": query, "pageSize": 20}
    out = []
    for _page in range(3):  # Google returns at most 60 results (3 pages) per query
        r = session.post(URL, json=body, headers=headers, timeout=30)
        if r.status_code != 200:
            log(f"! {query}: HTTP {r.status_code} {r.text[:150]}")
            break
        d = r.json()
        got = d.get("places", [])
        out.extend(got)
        tok = d.get("nextPageToken")
        if not tok or not got:
            break
        body["pageToken"] = tok
        time.sleep(2)
    return out


def brand_of(name, brands, areas):
    low = name.lower()
    for b in brands:
        if b.lower() in low:
            return b
    # Strip a trailing city name and separators, e.g. "Kid to Kid Orem" -> "Kid to Kid"
    cities = [a.split(",")[0] for a in areas]
    clean = re.sub(r"\s*[-|–]\s*.*$", "", name)
    for c in cities:
        clean = re.sub(rf"\s+(of\s+)?{re.escape(c)}\s*$", "", clean, flags=re.I)
    return clean.strip() or name


def classify(row, market):
    name = row["name"].lower()
    types = set(row["types"].split(";"))
    if any(w in name for w in market["exclude_words"]):
        return "N"
    if types & set(market["include_types"]) or row["primary_type"] in market["include_types"]:
        return "Y"
    if any(w in name for w in market["include_words"]):
        return "Y"
    return "?"


def find(api_key, market, session=requests, log=print):
    b = market["bounds"]
    seen = {}
    for term in market["terms"]:
        for area in market["areas"]:
            q = f"{term} in {area}"
            places = search(api_key, q, session, log)
            log(f"{q}: {len(places)} results")
            for p in places:
                pid = p.get("id")
                if not pid:
                    continue
                if pid in seen:
                    seen[pid]["found_by"].add(term)
                    continue
                loc = p.get("location") or {}
                seen[pid] = {
                    "place_id": pid,
                    "name": (p.get("displayName") or {}).get("text", ""),
                    "address": p.get("formattedAddress", ""),
                    "lat": loc.get("latitude"), "lng": loc.get("longitude"),
                    "website": p.get("websiteUri", ""),
                    "review_count": p.get("userRatingCount", 0) or 0,
                    "rating": p.get("rating"),
                    "primary_type": p.get("primaryType", ""),
                    "types": ";".join(p.get("types", [])),
                    "status": p.get("businessStatus", ""),
                    "found_by": {term},
                }
    rows = []
    for s in seen.values():
        s["found_by"] = ";".join(sorted(s["found_by"]))
        lat, lng = s["lat"], s["lng"]
        inb = lat is not None and b["south"] <= lat <= b["north"] and b["west"] <= lng <= b["east"]
        if s["status"] == "CLOSED_PERMANENTLY":
            s["drop_reason"] = "permanently closed"
        elif not inb:
            s["drop_reason"] = "outside area"
        else:
            s["drop_reason"] = ""
        rows.append(s)
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["in_market"] = df.apply(lambda r: classify(r, market) if not r["drop_reason"] else "", axis=1)
    df["brand"] = df["name"].apply(lambda n: brand_of(n, market["brands"], market["areas"]))
    return df.sort_values("review_count", ascending=False).reset_index(drop=True)
