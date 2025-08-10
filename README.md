# LLM Construction Reporter

Turn daily construction site images + metadata into enriched JSON and generate narrative reports with GPT-4o.

## Features
- JSON parsing of objects/images per day
- Enrichment: weather, lighting, air quality, holidays
- Change detection: new object classes, camera coverage
- Report generation with GPT-4o (hallucination toggle)
- Saves reports per date with versioning

## Project Structure
```
project/
├── main.py
├── extractor.py
├── reporter.py
├── chatbot.py
├── data/
│   └── construction_data.json
├── output/
│   ├── intermediate_data.json
│   └── reports/
├── .env.example
├── .gitignore
└── requirements.txt
```

## Setup
1. Python 3.10+
2. Create and activate a virtual env
   - macOS/Linux: `python -m venv .venv && source .venv/bin/activate`
   - Windows (PowerShell): `python -m venv .venv; .\.venv\Scripts\Activate.ps1`
3. Install deps: `pip install -r requirements.txt`
4. Copy env: `cp .env.example .env` (or copy manually)
5. Put your API key in `.env` as `TUM_CHATBOT_API_KEY`
6. Add your input JSON at `data/construction_data.json`

## Run
```
python main.py
```

## Security
- Never commit `.env`; the key is loaded at runtime via `python-dotenv`.

## License
MIT
