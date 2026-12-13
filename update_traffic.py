import json
import os
import urllib.request
from datetime import datetime, timezone

API_KEY = os.environ.get("TOMTOM_API_KEY", "")

CORRIDORS = {
    "main": {"name": "Main St (South)", "lat": 42.9315, "lon": -72.2781, "free_flow": 25},
    "west": {"name": "West St", "lat": 42.9336, "lon": -72.2810, "free_flow": 25},
    "court": {"name": "Court St", "lat": 42.9355, "lon": -72.2795, "free_flow": 25},
    "washington": {"name": "Washington St", "lat": 42.9358, "lon": -72.2778, "free_flow": 25},
    "roxbury": {"name": "Roxbury St", "lat": 42.9336, "lon": -72.2755, "free_flow": 25},
}

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "KeeneTrafficSim/1.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_weather():
    url = (
        "https://api." + "open-meteo.com" + "/v1/forecast?"
        "latitude=42.9337&longitude=-72.2781"
        "&current=temperature_2m,precipitation,wind_speed_10m"
        "&temperature_unit=fahrenheit&wind_speed_unit=mph"
    )
    try:
        data = fetch_json(url)["current"]
        return {
            "temp_f": round(data["temperature_2m"]),
            "precip_in": data["precipitation"],
            "wind_mph": round(data["wind_speed_10m"]),
        }
    except Exception:
        return {"temp_f": 40, "precip_in": 0.0, "wind_mph": 5}

def get_traffic():
    results = {}
    for key, info in CORRIDORS.items():
        current_speed = info["free_flow"]
        free_flow = info["free_flow"]
        if API_KEY:
            url = (
                "https://api." + "tomtom.com" + "/traffic/services/4/flowSegmentData/relative0/10/json"
                f"?point={info['lat']},{info['lon']}&unit=MPH&key={API_KEY}"
            )
            try:
                flow = fetch_json(url)["flowSegmentData"]
                current_speed = flow.get("currentSpeed", free_flow)
                free_flow = flow.get("freeFlowSpeed", free_flow)
            except Exception:
                pass
        congestion = max(0.0, min(1.0, 1.0 - (current_speed / max(1, free_flow))))
        results[key] = {
            "name": info["name"],
            "speed_mph": current_speed,
            "free_flow_mph": free_flow,
            "congestion": round(congestion, 2),
        }
    return results

if __name__ == "__main__":
    payload = {
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "construction_active": False,
        "weather": get_weather(),
        "corridors": get_traffic(),
    }
    with open("live_status.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
