import os
import json
from chatbot import ask_llm

INTERMEDIATE_JSON_PATH = "output/intermediate_data.json"
REPORT_FOLDER = "output/reports"
os.makedirs(REPORT_FOLDER, exist_ok=True)

def load_data():
    with open(INTERMEDIATE_JSON_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def versioned_filename(date):
    base_path = os.path.join(REPORT_FOLDER, f"{date}.txt")
    if not os.path.exists(base_path):
        return base_path
    v = 2
    while True:
        versioned_path = os.path.join(REPORT_FOLDER, f"{date}_v{v}.txt")
        if not os.path.exists(versioned_path):
            return versioned_path
        v += 1

def format_prompt(date, site_data, hallucinate):
    instructions = """
You are an expert construction site analyst.
Use the structured data below to generate a professional daily construction report.
The report must follow the STANDARDIZED TEMPLATE provided below.
"""
    hallucination_policy = (
        "You are allowed to make educated guesses to fill missing information, using reasoning from the provided data."
        if hallucinate else
        "Do NOT hallucinate. Only deduce from the data provided. If something is unclear or unavailable, leave it out."
    )

    report_template = """
# 🏗️ Standardized Daily Construction Report Template

## 1. Header & Site Information
- Date: {date}
- Site Name: {site_name}
- Location: {location[latitude]}, {location[longitude]}
- Cameras Active: {camera_coverage[cameras_present]}
- GPS Stability: {gps_stability[is_stable]}, Std Dev Lat: {gps_stability[std_dev_lat]}, Lon: {gps_stability[std_dev_lon]}

## 2. Work Shift Timeline & Photo Coverage
- Number of Images: {summary[total_images]}
- First Photo Time: {summary[first_image_time]}
- Last Photo Time: {summary[last_image_time]}
- Time Span Covered: [LLM should compute this]
- Photo Intervals: [LLM may infer or summarize]

## 3. Site Activity Summary
- Personnel Observed: {summary[workers_total]} workers
- Equipment and Materials Observed: {summary[equipment]}
- Types of Activities Identified: {summary[object_types_detected]}

## 4. Environmental Conditions
- Weather: {images[0][weather][summary]}
- Temperature: {images[0][weather][temperature]} °C
- Precipitation: {images[0][weather][precipitation]} mm
- Wind: {images[0][weather][windspeed]} km/h
- Lighting: {images[0][lighting][lighting_condition]} (Sunrise: {images[0][lighting][sunrise]}, Sunset: {images[0][lighting][sunset]})
- Air Quality: PM10: {images[0][air_quality][pm10]}, PM2.5: {images[0][air_quality][pm2_5]}, CO: {images[0][air_quality][carbon_monoxide]}, NO2: {images[0][air_quality][nitrogen_dioxide]}, O3: {images[0][air_quality][ozone]}
- Holiday: {images[0][holiday][is_holiday]} ({images[0][holiday][name]})

## 5. Daily Trends and Change Detection
- New Objects: {object_change[new_objects]}
- Comparison to Previous Day: [LLM should comment]
- Camera Coverage Issues: [LLM may flag gaps or mention none]
- Notes on GPS: [LLM may comment on stability]

## 6. Analysis & Observations (Narrative)
[LLM to summarize site activity, weather impact, safety, logistics, changes, etc.]

## 7. Appendix: Image Log
[For each image: filename, time, objects, weather, air quality, etc. — LLM should list or summarize.]

## 8. Automated Alerts & QA
[LLM to flag any anomalies like missing image, odd air data, gps instability, etc.]
    """
    return f"""
{instructions}

{hallucination_policy}

JSON Data:
{json.dumps(site_data, indent=2)}

{report_template}
    """

def generate_report_for_date(data, date, allow_hallucination=False):
    site_data = data[date]
    prompt = format_prompt(date, site_data, allow_hallucination)
    print(f"\n📝 Generating report for {date}...")
    report_text = ask_llm(prompt)
    file_path = versioned_filename(date)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(report_text)
    print(f"✅ Report saved to {file_path}")

def generate_all_reports(data, allow_hallucination=False):
    for date in sorted(data.keys()):
        generate_report_for_date(data, date, allow_hallucination)