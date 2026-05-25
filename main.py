import json
import logging
import os
from datetime import datetime, timezone

import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="AeroMETAR")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_jinja_env = Environment(
    loader=FileSystemLoader(os.path.join(BASE_DIR, "templates")),
    autoescape=select_autoescape(["html"]),
)


def render(template_name: str, **ctx) -> HTMLResponse:
    tmpl = _jinja_env.get_template(template_name)
    return HTMLResponse(tmpl.render(**ctx))

STATES: dict[str, str] = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas",
    "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
    "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York",
    "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
    "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah",
    "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming",
}

AWC_API = "https://aviationweather.gov/api/data/metar"

# Bounding boxes: (minLat, minLon, maxLat, maxLon)
STATE_BBOX: dict[str, tuple[float, float, float, float]] = {
    "AL": (30.14, -88.47, 35.01, -84.89),
    "AK": (54.50, -168.00, 71.36, -130.00),
    "AZ": (31.33, -114.82, 37.00, -109.04),
    "AR": (33.00, -94.62, 36.50, -89.64),
    "CA": (32.53, -124.41, 42.01, -114.13),
    "CO": (36.99, -109.06, 41.01, -102.04),
    "CT": (40.97, -73.73, 42.05, -71.79),
    "DE": (38.45, -75.79, 39.84, -75.05),
    "FL": (24.52, -87.63, 31.01, -79.97),
    "GA": (30.36, -85.61, 35.01, -80.84),
    "HI": (18.91, -160.24, 22.24, -154.81),
    "ID": (41.99, -117.24, 49.01, -111.04),
    "IL": (36.97, -91.51, 42.51, -87.49),
    "IN": (37.77, -88.10, 41.76, -84.78),
    "IA": (40.37, -96.64, 43.50, -90.14),
    "KS": (36.99, -102.05, 40.01, -94.59),
    "KY": (36.50, -89.57, 39.15, -81.96),
    "LA": (28.92, -94.04, 33.02, -89.52),
    "ME": (43.06, -71.08, 47.46, -66.95),
    "MD": (37.88, -79.49, 39.72, -74.98),
    "MA": (41.24, -73.53, 42.89, -69.93),
    "MI": (41.70, -90.42, 48.30, -82.42),
    "MN": (43.50, -97.24, 49.38, -89.49),
    "MS": (30.17, -91.66, 35.01, -88.10),
    "MO": (35.99, -95.77, 40.61, -89.10),
    "MT": (44.36, -116.05, 49.01, -104.04),
    "NE": (39.99, -104.05, 43.01, -95.31),
    "NV": (35.00, -120.01, 42.01, -114.04),
    "NH": (42.70, -72.56, 45.31, -70.62),
    "NJ": (38.92, -75.56, 41.36, -73.90),
    "NM": (31.33, -109.05, 37.01, -103.00),
    "NY": (40.50, -79.76, 45.01, -71.86),
    "NC": (33.84, -84.32, 36.59, -75.46),
    "ND": (45.94, -104.05, 49.01, -96.56),
    "OH": (38.40, -84.82, 41.98, -80.52),
    "OK": (33.62, -103.00, 37.01, -94.43),
    "OR": (41.99, -124.55, 46.24, -116.46),
    "PA": (39.72, -80.52, 42.27, -74.69),
    "RI": (41.14, -71.91, 42.02, -71.12),
    "SC": (32.00, -83.36, 35.22, -78.55),
    "SD": (42.48, -104.06, 45.95, -96.44),
    "TN": (34.98, -90.31, 36.68, -81.65),
    "TX": (25.84, -106.65, 36.50, -93.51),
    "UT": (36.99, -114.05, 42.01, -109.04),
    "VT": (42.73, -73.44, 45.02, -71.50),
    "VA": (36.54, -83.68, 39.46, -75.24),
    "WA": (45.54, -124.73, 48.99, -116.92),
    "WV": (37.20, -82.64, 40.64, -77.72),
    "WI": (42.49, -92.89, 47.08, -86.25),
    "WY": (40.99, -111.06, 45.01, -104.05),
}

COMPASS_DIRS = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
]

WX_CODES: dict[str, str] = {
    "RA": "Rain", "-RA": "Light Rain", "+RA": "Heavy Rain",
    "SN": "Snow", "-SN": "Light Snow", "+SN": "Heavy Snow",
    "DZ": "Drizzle", "-DZ": "Light Drizzle", "+DZ": "Heavy Drizzle",
    "FG": "Fog", "BR": "Mist", "HZ": "Haze", "FU": "Smoke",
    "TS": "Thunderstorm", "TSRA": "Thunderstorm with Rain",
    "-TSRA": "Light Thunderstorm with Rain", "+TSRA": "Heavy Thunderstorm with Rain",
    "VCTS": "Thunderstorm in Vicinity", "VCFG": "Fog in Vicinity",
    "FZRA": "Freezing Rain", "-FZRA": "Light Freezing Rain", "+FZRA": "Heavy Freezing Rain",
    "FZDZ": "Freezing Drizzle", "FZFG": "Freezing Fog",
    "GR": "Hail", "GS": "Small Hail", "PL": "Ice Pellets",
    "SH": "Showers", "-SHRA": "Light Rain Showers", "SHRA": "Rain Showers", "+SHRA": "Heavy Rain Showers",
    "-SHSN": "Light Snow Showers", "SHSN": "Snow Showers",
    "IC": "Ice Crystals", "SQ": "Squall", "FC": "Funnel Cloud",
    "SS": "Sandstorm", "DS": "Dust Storm", "SA": "Sand", "DU": "Dust",
    "VA": "Volcanic Ash",
}

SKY_COVER: dict[str, str] = {
    "CLR": "Clear", "SKC": "Clear", "NSC": "Clear",
    "FEW": "Few", "SCT": "Scattered", "BKN": "Broken",
    "OVC": "Overcast", "VV": "Obscured",
}

FRACTIONS = {0.25: "1/4", 0.5: "1/2", 0.75: "3/4", 0.125: "1/8", 0.375: "3/8"}


def degrees_to_compass(degrees: int) -> str:
    idx = round(degrees / 22.5) % 16
    return COMPASS_DIRS[idx]


def visibility_to_str(visib) -> str:
    if visib is None:
        return "Unknown"
    raw = str(visib).strip().rstrip("+")
    suffix = "+" if "+" in str(visib) else ""
    try:
        val = float(raw)
    except ValueError:
        return str(visib)
    if val >= 10:
        return f"10{suffix}+ miles" if suffix else "10+ miles"
    frac = val - int(val)
    frac_str = FRACTIONS.get(round(frac, 3), "")
    whole = int(val)
    if whole == 0 and frac_str:
        return f"{frac_str} mile"
    if frac_str:
        return f"{whole} {frac_str} miles"
    return f"{int(val)} miles" if val == int(val) else f"{val} miles"


def parse_sky(sky_list: list) -> list[str]:
    if not sky_list:
        return ["Clear"]
    layers = []
    for layer in sky_list:
        cover = layer.get("cover", "")
        base = layer.get("base")
        full = SKY_COVER.get(cover, cover)
        if cover in ("CLR", "SKC", "NSC"):
            layers.append("Clear")
        elif base is not None:
            layers.append(f"{full} at {int(base) * 100:,} ft")
        else:
            layers.append(full)
    if all(l == "Clear" for l in layers):
        return ["Clear"]
    return [l for l in layers if l != "Clear"] or ["Clear"]


def decode_wx(wx_string: str | None) -> str:
    if not wx_string:
        return ""
    parts = wx_string.split()
    decoded = []
    for part in parts:
        decoded.append(WX_CODES.get(part, part))
    return ", ".join(decoded)


def parse_airport(record: dict) -> dict:
    icao = record.get("icaoId", "????")
    name = record.get("name", "Unknown Airport")

    obs_time_raw = record.get("obsTime")
    if obs_time_raw:
        try:
            dt = datetime.fromtimestamp(int(obs_time_raw), tz=timezone.utc)
            obs_time = dt.strftime("%H:%MZ %m/%d/%Y")
        except (ValueError, TypeError):
            obs_time = str(obs_time_raw)
    else:
        obs_time = "Unknown"

    wdir = record.get("wdir")
    wspd = record.get("wspd", 0) or 0
    wgst = record.get("wgst")

    try:
        wspd = int(wspd)
    except (ValueError, TypeError):
        wspd = 0

    if wspd == 0:
        wind_str = "Calm"
        wind_dir = ""
    else:
        try:
            wdir_int = int(wdir) if wdir not in (None, "VRB") else None
        except (ValueError, TypeError):
            wdir_int = None

        dir_label = degrees_to_compass(wdir_int) if wdir_int is not None else "Variable"
        wind_mph = round(wspd * 1.15078)
        wind_str = f"{dir_label} at {wspd} kt ({wind_mph} mph)"
        wind_dir = dir_label

    if wgst:
        try:
            gust_kt = int(wgst)
            wind_str += f", gusting to {gust_kt} kt"
        except (ValueError, TypeError):
            pass

    visib = visibility_to_str(record.get("visib"))

    sky_list = record.get("sky") or []
    sky_conditions = parse_sky(sky_list)

    temp_c = record.get("temp")
    dewp_c = record.get("dewp")

    def c_to_display(val):
        if val is None:
            return "N/A", "N/A"
        try:
            c = round(float(val), 1)
            f = round(c * 9 / 5 + 32, 1)
            return f"{c}°C", f"{f}°F"
        except (ValueError, TypeError):
            return "N/A", "N/A"

    temp_c_str, temp_f_str = c_to_display(temp_c)
    dewp_c_str, dewp_f_str = c_to_display(dewp_c)

    altim = record.get("altim")
    if altim:
        try:
            inhg = round(float(altim) * 0.02953, 2)
            altim_str = f"{inhg:.2f} inHg"
        except (ValueError, TypeError):
            altim_str = "N/A"
    else:
        altim_str = "N/A"

    wx_string = record.get("wxString") or ""
    wx_readable = decode_wx(wx_string) if wx_string else "No significant weather"

    flight_cat = (record.get("flightCategory") or "UNKN").strip()
    if flight_cat not in ("VFR", "MVFR", "IFR", "LIFR"):
        flight_cat = "UNKN"

    raw_metar = record.get("rawOb", "")

    return {
        "icao_id": icao,
        "name": name,
        "obs_time": obs_time,
        "wind": wind_str,
        "wind_dir": wind_dir,
        "visibility": visib,
        "sky": sky_conditions,
        "temp_c": temp_c_str,
        "temp_f": temp_f_str,
        "dewp_c": dewp_c_str,
        "dewp_f": dewp_f_str,
        "altimeter": altim_str,
        "wx_readable": wx_readable,
        "has_weather": bool(wx_string),
        "flight_category": flight_cat,
        "raw_metar": raw_metar,
    }


async def fetch_metar(state_code: str) -> tuple[list[dict], str | None]:
    bbox = STATE_BBOX[state_code]
    bbox_str = f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}"
    timeout = httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=5.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(AWC_API, params={"bbox": bbox_str, "format": "json"})
            resp.raise_for_status()
    except httpx.TimeoutException:
        return [], "The Aviation Weather Center API timed out. Please try again in a moment."
    except httpx.HTTPStatusError as e:
        return [], f"Failed to fetch weather data (HTTP {e.response.status_code}). Please try again."
    except httpx.RequestError as e:
        return [], f"Network error: {e}. Please check your connection."

    try:
        data = resp.json()
    except json.JSONDecodeError:
        return [], "Received a malformed response from the weather API. Please try again."

    if not isinstance(data, list):
        return [], "Unexpected response format from the weather API."

    airports = []
    for record in data:
        try:
            airports.append(parse_airport(record))
        except Exception as exc:
            icao = record.get("icaoId", "unknown")
            logger.warning("Failed to parse airport %s: %s", icao, exc)

    return airports, None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
async def index():
    return render("index.html",
        states=STATES,
        airports=[],
        state_code="",
        state_name="",
        error=None,
        query_time="",
    )


@app.get("/metar/{state_code}", response_class=HTMLResponse)
async def metar(state_code: str):
    code = state_code.strip().upper()

    if code not in STATES:
        return render("index.html",
            states=STATES,
            airports=[],
            state_code=code,
            state_name="",
            error=f"'{code}' is not a valid US state code. Please check the reference panel below.",
            query_time="",
        )

    airports, error = await fetch_metar(code)

    if not error and not airports:
        error = f"No METAR stations found for {STATES[code]}. Data may be temporarily unavailable."

    query_time = datetime.now(tz=timezone.utc).strftime("%H:%MZ %m/%d/%Y")

    return render("index.html",
        states=STATES,
        airports=airports,
        state_code=code,
        state_name=STATES[code],
        error=error,
        query_time=query_time,
    )
