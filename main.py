import os
import json
from dotenv import load_dotenv
from extractor import parse_construction_json, enrich_all
from reporter import generate_report_for_date, generate_all_reports

load_dotenv()

def run_extraction():
    print("\n📦 Parsing and enriching construction data...")
    with open("data/construction_data.json") as f:
        raw_data = json.load(f)

    parsed = parse_construction_json(raw_data)
    enriched = enrich_all(parsed)

    os.makedirs("output", exist_ok=True)
    with open("output/intermediate_data.json", "w", encoding="utf-8") as f:
        json.dump(enriched, f, indent=2)

    print("✅ Extraction and enrichment complete.")
    return enriched

def run_reporting(data):
    print("\n📅 Available Dates:")
    for i, date in enumerate(data.keys()):
        print(f"{i + 1}. {date}")

    print("\n🔍 Report Options:")
    print("1. Generate report for a single date")
    print("2. Generate reports for ALL dates")

    choice = input("Enter choice (1/2): ").strip()
    hallucinate = input("\n🤖 If data is missing, should the AI attempt an educated guess? (yes/no): ").lower().startswith("y")

    if choice == "1":
        date_choice = input("Enter the exact date (YYYY-MM-DD): ").strip()
        if date_choice not in data:
            print("❌ Date not found.")
            return
        generate_report_for_date(data, date_choice, allow_hallucination=hallucinate)
    elif choice == "2":
        generate_all_reports(data, allow_hallucination=hallucinate)
    else:
        print("❌ Invalid option.")

def main():
    print("🚧 LLM Construction Reporter")
    print("------------------------------")
    data = run_extraction()
    run_reporting(data)

if __name__ == "__main__":
    main()