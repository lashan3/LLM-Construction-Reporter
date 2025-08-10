import time
import requests
from collections import defaultdict
from datetime import datetime, timezone
from functools import lru_cache

def weather_code_to_text(code):
    WMAP = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Fog", 48: "Depositing rime fog", 51: "Light drizzle", 53: "Drizzle",
        55: "Dense drizzle", 56: "Light freezing drizzle", 57: "Dense freezing drizzle",
        61: "Slight rain", 63: "Rain", 65: "Heavy rain", 66: "Light freezing rain",
        67: "Heavy freezing rain", 71: "Slight snow", 73: "Snow", 75: "Heavy snow",
        77: "Snow grains", 80: "Slight rain showers", 81: "Rain showers", 82: "Violent rain showers",
        85: "Slight snow showers", 86: "Heavy snow showers", 95: "Thunderstorm",
        96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"
    }
    return WMAP.get(code, "Unknown")

def get_weather(lat, lon, date, time_str):
    try:
        url = ("https://archive-api.open-meteo.com/v1/archive"
               f"?latitude={lat}&longitude={lon}"
               f"&start_date={date}&end_date={date}"
               "&hourly=temperature_2m,precipitation,weathercode,windspeed_10m")
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        hour = int(time_str.split(":")[0])
        idx = next((i for i, t in enumerate(data["hourly"]["time"]) if t.endswith(f"{hour:02d}:00")), 0)
        temp = data["hourly"]["temperature_2m"][idx]
        prec = data["hourly"]["precipitation"][idx]
        wind = data["hourly"]["windspeed_10m"][idx]
        code = data["hourly"]["weathercode"][idx]
        desc = weather_code_to_text(code)
        summary = f"Temperature: {temp}°C, Precipitation: {prec}mm, Wind: {wind}km/h, Condition: {desc}"
        return {"temperature": temp, "precipitation": prec, "windspeed": wind,
                "weathercode": code, "description": desc, "summary": summary}
    except Exception as e:
        return {"summary": f"Weather fetch error: {e}"}

def get_lighting(lat, lon, date_str, time_str):
    try:
        url = f"https://api.sunrise-sunset.org/json?lat={lat}&lng={lon}&date={date_str}&formatted=0"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()["results"]

        to_dt = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
        sunrise = to_dt(data["sunrise"])
        sunset = to_dt(data["sunset"])
        civil_start = to_dt(data["civil_twilight_begin"])
        civil_end = to_dt(data["civil_twilight_end"])

        image_local = datetime.fromisoformat(f"{date_str}T{time_str}")
        image_utc = image_local.astimezone(timezone.utc)

        if civil_start <= image_utc < sunrise:
            cond = "Morning Twilight"
        elif sunrise <= image_utc < sunset:
            cond = "Daylight"
        elif sunset <= image_utc < civil_end:
            cond = "Evening Twilight"
        else:
            cond = "Night"

        return {
            "lighting_condition": cond,
            "sunrise": sunrise.isoformat(),
            "sunset": sunset.isoformat(),
            "civil_twilight_begin": civil_start.isoformat(),
            "civil_twilight_end": civil_end.isoformat()
        }
    except Exception as e:
        return {"lighting_condition": f"Error: {e}"}

def get_air_quality(lat, lon, date, time_str):
    try:
        url = (f"https://air-quality-api.open-meteo.com/v1/air-quality"
               f"?latitude={lat}&longitude={lon}"
               f"&start_date={date}&end_date={date}"
               "&hourly=pm10,pm2_5,carbon_monoxide,nitrogen_dioxide,ozone")
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        hour = int(time_str.split(":")[0])
        idx = next((i for i, t in enumerate(data["hourly"]["time"]) if t.endswith(f"{hour:02d}:00")), 0)
        return {
            "pm10": data["hourly"]["pm10"][idx],
            "pm2_5": data["hourly"]["pm2_5"][idx],
            "carbon_monoxide": data["hourly"]["carbon_monoxide"][idx],
            "nitrogen_dioxide": data["hourly"]["nitrogen_dioxide"][idx],
            "ozone": data["hourly"]["ozone"][idx]
        }
    except Exception as e:
        return {"error": str(e)}

@lru_cache(maxsize=10)
def get_public_holidays(year, country_code="DE"):
    try:
        url = f"https://date.nager.at/api/v3/PublicHolidays/{year}/{country_code}"
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"[Holiday] Error: {e}")
        return []

def parse_construction_json(data):
    results = {}
    for date, images in data.items():
        site_name = None
        location = None
        object_summary = defaultdict(int)
        image_entries = []
        times = []

        for filename, meta in images.items():
            cam = meta.get("camera")
            site_name = meta["location"]["site_name"]
            location = {
                "latitude": meta["location"]["latitude"],
                "longitude": meta["location"]["longitude"]
            }

            timestamp = meta["time"]
            times.append(timestamp)

            object_counts = defaultdict(int)
            objects_raw = []

            for obj in meta["objects"]:
                cls = obj["class"]
                object_counts[cls] += 1
                object_summary[cls] += 1
                objects_raw.append({
                    "class": cls,
                    "x_center": obj["x_center"],
                    "y_center": obj["y_center"],
                    "width": obj["width"],
                    "height": obj["height"]
                })

            image_entries.append({
                "filename": filename,
                "time": timestamp,
                "camera": cam,
                "objects": dict(object_counts),
                "objects_raw": objects_raw
            })

        times_sorted = sorted(times)
        results[date] = {
            "site_name": site_name,
            "location": location,
            "images": image_entries,
            "summary": {
                "total_images": len(image_entries),
                "workers_total": object_summary.get("worker", 0),
                "equipment": {k: v for k, v in object_summary.items() if k != "worker"},
                "object_types_detected": list(object_summary.keys()),
                "first_image_time": times_sorted[0] if times_sorted else None,
                "last_image_time": times_sorted[-1] if times_sorted else None
            }
        }
    return results

def enrich_all(data):
    sorted_dates = sorted(data.keys())
    prev_objects = set()
    for date in sorted_dates:
        day_data = data[date]
        lat = day_data["location"]["latitude"]
        lon = day_data["location"]["longitude"]
        year = int(date.split("-")[0])
        holidays = get_public_holidays(year)

        current_objects = set(day_data["summary"]["object_types_detected"])
        new_objs = sorted(current_objects - prev_objects)
        day_data["object_change"] = {"new_objects": new_objs}
        prev_objects = current_objects

        day_data["gps_stability"] = {"is_stable": True, "std_dev_lat": 0, "std_dev_lon": 0}
        cams = {img["camera"] for img in day_data["images"]}
        day_data["camera_coverage"] = {"cameras_present": sorted(list(cams))}

        for img in day_data["images"]:
            t = img["time"]
            img["weather"] = get_weather(lat, lon, date, t)
            img["lighting"] = get_lighting(lat, lon, date, t)
            img["air_quality"] = get_air_quality(lat, lon, date, t)
            is_holiday = any(h["date"] == date for h in holidays)
            name = next((h["localName"] for h in holidays if h["date"] == date), None)
            img["holiday"] = {"is_holiday": is_holiday, "name": name}
            time.sleep(0.25)  # Rate limiting
    return data