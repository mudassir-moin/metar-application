# AeroMETAR — Live Aviation Weather Dashboard

A FastAPI web application that fetches real-time METAR (Meteorological Aerodrome Report) data for every airport in any US state and renders it as a clean, human-readable dashboard — no pilot jargon required.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111%2B-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## What It Does

Raw METAR strings look like this:

```
METAR KDFW 251553Z 15009KT 10SM FEW026 SCT055 28/21 A3000 RMK AO2 SLP151
```

AeroMETAR turns that into this:

| Field | Decoded |
|---|---|
| Station | KDFW — Dallas-Fort Worth International |
| Wind | SE at 9 kt (10 mph) |
| Visibility | 10+ miles |
| Sky | Few at 2,600 ft, Scattered at 5,500 ft |
| Temp / Dew Point | 82.4°F (28°C) / 69.8°F (21°C) |
| Altimeter | 30.00 inHg |
| Flight Category | ✅ VFR |

Enter a state code, get every reporting airport in that state — decoded, colour-coded, and readable by anyone.

---

## Features

- **Live data** — pulls from the [NOAA Aviation Weather Center](https://aviationweather.gov) API on every request, no caching
- **Full state coverage** — bounding-box queries cover all 50 US states
- **Flight category colour coding** — green (VFR), blue (MVFR), red (IFR), magenta (LIFR) for instant situational awareness
- **Category filter** — one-click filtering to show only airports in a specific flight category
- **State reference panel** — all 50 state codes listed on-screen; click any to load it instantly
- **Raw METAR toggle** — each card exposes the original METAR string for pilots who want it
- **Fully responsive** — works on desktop, tablet, and mobile

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | [FastAPI](https://fastapi.tiangolo.com/) + [Uvicorn](https://www.uvicorn.org/) |
| HTTP Client | [HTTPX](https://www.python-httpx.org/) (async) |
| Templating | [Jinja2](https://jinja.palletsprojects.com/) |
| Data Source | [NOAA Aviation Weather Center API](https://aviationweather.gov/api/data/) |
| Frontend | Vanilla HTML/CSS/JS (no frameworks) |

---

## Getting Started

**Prerequisites:** Python 3.10+

```bash
# 1. Clone the repo
git clone https://github.com/mudassirmoin/metar-application.git
cd metar-application

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Open [http://localhost:8000](http://localhost:8000) in your browser, type a state code (e.g. `TX`), and hit **Get Weather**.

---

## Project Structure

```
metar-application/
├── main.py            # FastAPI app — routes, METAR parsing, bounding-box queries
├── requirements.txt   # Pinned dependencies
├── templates/
│   └── index.html     # Single-page dashboard (embedded CSS + JS)
└── .gitignore
```

---

## A Note on How This Was Built

This project was **vibe coded** — meaning I used Claude (an AI assistant) as an accelerated implementation tool throughout the build. I want to be upfront about that rather than obscure it.

That said, the work was mine: I defined the product concept, scoped the feature set, and made every meaningful decision about what to build and how it should behave. I designed the architecture, implemented features, debugged integrations, and iterated on the product independently. The AI helped me move faster — the same way a senior engineer uses Stack Overflow, documentation, or a capable IDE. The thinking, direction, and ownership were entirely my own.

I believe being transparent about AI-assisted development is the right thing to do, and I'd rather say so clearly than let anyone assume otherwise.

---

## Data Source

Weather data is sourced from the **NOAA Aviation Weather Center** public API at `https://aviationweather.gov/api/data/metar`. No API key is required. Data updates approximately every hour as airports issue new METAR reports.

---

## License

MIT — do whatever you want with it.
