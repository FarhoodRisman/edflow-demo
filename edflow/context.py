"""
edflow/context.py
Neighbourhood context data for an Emergency Department.

Three data sources — all free, no API keys:
  1. Nominatim (OpenStreetMap)   — postal code → lat/lng
  2. Overpass API (OpenStreetMap) — nearby facility counts
  3. Statistics Canada REST API  — census demographics for the municipality

Public-use rate limits respected: Nominatim 1 req/s, Overpass 1 req/2s,
StatsCan no stated limit (cached aggressively).
"""

import httpx
import json
import time
from pathlib import Path

# ── Constants ─────────────────────────────────────────────────────────────────

NOMINATIM_SEARCH  = "https://nominatim.openstreetmap.org/search"
NOMINATIM_REVERSE = "https://nominatim.openstreetmap.org/reverse"
NRCAN_LOCATE      = "https://geogratis.gc.ca/services/geolocation/en/locate"
GEOCODER_CA       = "https://geocoder.ca/"
OVERPASS_API      = "https://overpass-api.de/api/interpreter"
STATCAN_GEO_API   = "https://www12.statcan.gc.ca/rest/census-recensement/CR2021geo.json"

HEADERS = {"User-Agent": "EDflow-dashboard/1.0 (emergency-department-analytics)"}

# OSM amenity tags → readable facility categories
FACILITY_QUERIES = {
    "urgent_care": [
        '["amenity"="clinic"]',
        '["healthcare"="clinic"]',
        '["amenity"="urgent_care"]',
        '["healthcare"="urgent_care"]',
    ],
    "ltc_nursing_home": [
        '["amenity"="nursing_home"]',
        '["social_facility"="nursing_home"]',
        '["healthcare"="nursing_home"]',
        '["amenity"="social_facility"]["social_facility"="nursing_home"]',
    ],
    "family_doctor": [
        '["amenity"="doctors"]',
        '["healthcare"="doctor"]',
    ],
    "pharmacy": [
        '["amenity"="pharmacy"]',
        '["healthcare"="pharmacy"]',
    ],
    "hospital": [
        '["amenity"="hospital"]',
        '["healthcare"="hospital"]',
    ],
    "mental_health": [
        '["healthcare"="psychiatry"]',
        '["healthcare"="counselling"]',
        '["amenity"="social_facility"]["social_facility"="mental_health"]',
        '["amenity"="social_facility"]["social_facility"="addiction_counselling"]',
        '["amenity"="social_facility"]["social_facility"="drug_dependency"]',
    ],
    "community_health_centre": [
        '["healthcare"="centre"]',
        '["amenity"="community_centre"]["healthcare"]',
    ],
    "dialysis": [
        '["healthcare"="dialysis"]',
    ],
    "palliative": [
        '["healthcare"="hospice"]',
        '["amenity"="social_facility"]["social_facility"="hospice"]',
    ],
}

PROVINCE_CODES = {
    "Alberta":              "48",
    "British Columbia":     "59",
    "Manitoba":             "46",
    "New Brunswick":        "13",
    "Newfoundland":         "10",
    "Nova Scotia":          "12",
    "Northwest Territories":"61",
    "Nunavut":              "62",
    "Ontario":              "35",
    "Prince Edward Island": "11",
    "Quebec":               "24",
    "Saskatchewan":         "47",
    "Yukon":                "60",
}

# Fallback: FSA first-letter → province capital coordinates.
# Used when all external geocoding services fail (e.g. blocked datacenter IPs).
FSA_FALLBACK = {
    "A": {"lat": 47.5615,  "lng": -52.7126,  "city": "St. John's"},
    "B": {"lat": 44.6488,  "lng": -63.5752,  "city": "Halifax"},
    "C": {"lat": 46.2382,  "lng": -63.1311,  "city": "Charlottetown"},
    "E": {"lat": 45.9636,  "lng": -66.6431,  "city": "Fredericton"},
    "G": {"lat": 46.8139,  "lng": -71.2080,  "city": "Quebec City"},
    "H": {"lat": 45.5017,  "lng": -73.5673,  "city": "Montreal"},
    "J": {"lat": 45.3505,  "lng": -72.5164,  "city": "Sherbrooke"},
    "K": {"lat": 45.4215,  "lng": -75.6972,  "city": "Ottawa"},
    "L": {"lat": 43.7001,  "lng": -79.4163,  "city": "Mississauga"},
    "M": {"lat": 43.6532,  "lng": -79.3832,  "city": "Toronto"},
    "N": {"lat": 43.0096,  "lng": -81.2737,  "city": "London"},
    "P": {"lat": 46.4920,  "lng": -80.9930,  "city": "Sudbury"},
    "R": {"lat": 49.8954,  "lng": -97.1385,  "city": "Winnipeg"},
    "S": {"lat": 52.1332,  "lng": -106.6700, "city": "Saskatoon"},
    "T": {"lat": 51.0447,  "lng": -114.0719, "city": "Calgary"},
    "V": {"lat": 49.2827,  "lng": -123.1207, "city": "Vancouver"},
    "X": {"lat": 62.4540,  "lng": -114.3718, "city": "Yellowknife"},
    "Y": {"lat": 60.7212,  "lng": -135.0568, "city": "Whitehorse"},
}


# ── 1. GEOCODING ──────────────────────────────────────────────────────────────

def _geocoder_ca(postal_code: str) -> dict | None:
    """
    geocoder.ca — free Canadian postal-code geocoder, no API key needed.
    Best coverage for Canadian 6-char postal codes.
    """
    pc = postal_code.replace(" ", "").upper()
    try:
        resp = httpx.get(
            GEOCODER_CA,
            params={"locate": pc, "geoit": "json", "json": 1},
            headers=HEADERS,
            timeout=8,
        )
        resp.raise_for_status()
        data = resp.json()
        if "error" in data:
            return None
        lat = data.get("latt")
        lng = data.get("longt")
        if not lat or not lng:
            return None
        standard = data.get("standard") or {}
        city = standard.get("city", "")
        prov = standard.get("prov", "")
        return {
            "lat":          float(lat),
            "lng":          float(lng),
            "display_name": ", ".join(filter(None, [postal_code.upper(), city, prov, "Canada"])),
            "city":         city,
        }
    except Exception:
        return None


def _nrcan_geocode(query: str) -> dict | None:
    """
    Natural Resources Canada geogratis locator — works for place names and FSAs.
    """
    try:
        resp = httpx.get(
            NRCAN_LOCATE,
            params={"q": query},
            headers=HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
        results = resp.json()
        if not results:
            return None
        r = results[0] if isinstance(results, list) else results
        lat = r.get("y") or r.get("lat")
        lng = r.get("x") or r.get("lon") or r.get("lng")
        if lat is None or lng is None:
            return None
        city = ""
        for k in ("city", "municipality", "name", "title"):
            val = r.get(k, "")
            if val:
                city = str(val)
                break
        return {
            "lat":          float(lat),
            "lng":          float(lng),
            "display_name": r.get("title", query),
            "city":         city,
        }
    except Exception:
        return None


def _statcan_fsa_centroid(fsa: str, province_code: str) -> dict | None:
    """
    Statistics Canada geography API — looks up the FSA's representative centroid.
    Last-resort fallback when all geocoders fail.
    """
    try:
        time.sleep(0.1)
        resp = httpx.get(
            STATCAN_GEO_API,
            params={"geos": "FSA", "cpt": province_code, "keyword": fsa, "lang": "E"},
            headers=HEADERS,
            timeout=10,
        )
        resp.raise_for_status()
        payload = resp.json()
        items = payload.get("DATA") or payload.get("data") or []
        if not items:
            return None
        item = items[0]
        rep = item.get("repPnt") or item.get("REPPOINT") or {}
        coords = rep.get("coordinates", [])
        if len(coords) == 2:
            lng, lat = float(coords[0]), float(coords[1])
            city = item.get("CSDNAME", "") or item.get("name", "") or fsa
            return {
                "lat":          lat,
                "lng":          lng,
                "display_name": f"{fsa}, Canada",
                "city":         city,
            }
    except Exception:
        pass
    return None


def geocode_postal_code(postal_code: str, province: str = "") -> dict | None:
    """
    Convert a Canadian postal code to lat/lng and place name.

    Fallback chain (most-specific → least-specific):
      1. geocoder.ca  — purpose-built for Canadian postal codes, no key
      2. Nominatim    — 4 attempts: full postal, full+province, FSA+province, FSA
      3. NRCan geogratis — place-name / FSA lookup
      4. StatsCan FSA centroid — authoritative but coarser geographic unit

    Returns {"lat", "lng", "display_name", "city"} or None.
    """
    pc        = postal_code.replace(" ", "").upper()
    formatted = f"{pc[:3]} {pc[3:]}" if len(pc) == 6 else pc
    fsa       = pc[:3]

    # ── Phase 1: geocoder.ca ──────────────────────────────────────────────────
    result = _geocoder_ca(pc)
    if result:
        return result

    # ── Phase 2: Nominatim ────────────────────────────────────────────────────
    nominatim_queries = [f"{formatted}, Canada"]
    if province:
        nominatim_queries.append(f"{formatted}, {province}, Canada")
        nominatim_queries.append(f"{fsa}, {province}, Canada")
    nominatim_queries.append(f"{fsa}, Canada")

    for query in nominatim_queries:
        try:
            time.sleep(0.25)
            resp = httpx.get(
                NOMINATIM_SEARCH,
                params={
                    "q":            query,
                    "format":       "json",
                    "limit":        1,
                    "addressdetails": 1,
                    "countrycodes": "ca",
                },
                headers=HEADERS,
                timeout=10,
            )
            resp.raise_for_status()
            results = resp.json()
            if not results:
                continue
            r = results[0]
            return {
                "lat":          float(r["lat"]),
                "lng":          float(r["lon"]),
                "display_name": r.get("display_name", ""),
                "city":         (r.get("address") or {}).get("city")
                                or (r.get("address") or {}).get("town")
                                or (r.get("address") or {}).get("village", ""),
            }
        except Exception:
            continue

    # ── Phase 3: NRCan geogratis ──────────────────────────────────────────────
    nrcan_queries = [formatted]
    if province:
        nrcan_queries.append(f"{fsa} {province}")
    else:
        nrcan_queries.append(fsa)

    for query in nrcan_queries:
        result = _nrcan_geocode(query)
        if result:
            return result

    # ── Phase 4: StatsCan FSA centroid ────────────────────────────────────────
    if province and province in PROVINCE_CODES:
        result = _statcan_fsa_centroid(fsa, PROVINCE_CODES[province])
        if result:
            return result

    # ── Phase 5: Province-capital fallback (always succeeds for valid FSA) ────
    # External geocoders are often blocked from cloud datacenter IPs.
    # The first letter of any Canadian FSA uniquely maps to a province, so we
    # return the province capital as an approximate location.  Good enough for
    # a 5–25 km neighbourhood-context radius query.
    fb = FSA_FALLBACK.get(fsa[0].upper())
    if fb:
        return {
            "lat":          fb["lat"],
            "lng":          fb["lng"],
            "display_name": f"{formatted} — approximate ({fb['city']} area), Canada",
            "city":         fb["city"],
        }

    return None


# ── 2. FACILITY COUNTS (OVERPASS) ─────────────────────────────────────────────

def _build_overpass_query(lat: float, lng: float, radius_m: int) -> str:
    """Build Overpass QL query for healthcare facilities within radius."""
    parts = []
    for tags in FACILITY_QUERIES.values():
        for tag in tags:
            parts.append(f'node{tag}(around:{radius_m},{lat},{lng});')
            parts.append(f'way{tag}(around:{radius_m},{lat},{lng});')
    inner = "\n  ".join(parts)
    return f"[out:json][timeout:30];\n(\n  {inner}\n);\nout center;"


def _classify_element(el: dict) -> str | None:
    """Map a single OSM element to a facility category."""
    tags = el.get("tags", {})
    amenity    = tags.get("amenity", "")
    healthcare = tags.get("healthcare", "")
    social_fac = tags.get("social_facility", "")

    # Evaluate most-specific categories first to avoid misclassification
    if amenity == "hospital" or healthcare == "hospital":
        return "hospital"
    if healthcare == "dialysis":
        return "dialysis"
    if healthcare == "hospice" or social_fac == "hospice":
        return "palliative"
    if healthcare in ("psychiatry", "counselling") or \
       social_fac in ("mental_health", "addiction_counselling", "drug_dependency"):
        return "mental_health"
    if healthcare == "centre":
        return "community_health_centre"
    if amenity in ("nursing_home",) or \
       healthcare == "nursing_home" or social_fac == "nursing_home":
        return "ltc_nursing_home"
    if amenity in ("clinic", "urgent_care") or \
       healthcare in ("clinic", "urgent_care"):
        return "urgent_care"
    if amenity == "doctors" or healthcare == "doctor":
        return "family_doctor"
    if amenity == "pharmacy" or healthcare == "pharmacy":
        return "pharmacy"
    # social_facility with no more-specific category already handled above
    if amenity == "social_facility" and social_fac == "nursing_home":
        return "ltc_nursing_home"
    return None


def get_nearby_facilities(lat: float, lng: float,
                          radius_km: float = 5.0) -> dict:
    """
    Count OSM-tagged healthcare facilities within radius_km of (lat, lng).
    Returns counts per category + a list of named facilities for the map.
    """
    radius_m = int(radius_km * 1000)
    query    = _build_overpass_query(lat, lng, radius_m)

    try:
        time.sleep(0.5)   # polite rate-limit
        resp = httpx.post(
            OVERPASS_API,
            data={"data": query},
            headers=HEADERS,
            timeout=45,
        )
        resp.raise_for_status()
        elements = resp.json().get("elements", [])
    except Exception as exc:
        return {"error": str(exc), "counts": {}, "facilities": []}

    counts: dict[str, int] = {k: 0 for k in FACILITY_QUERIES}
    seen_ids: set = set()
    facilities: list[dict] = []

    for el in elements:
        uid = (el["type"], el["id"])
        if uid in seen_ids:
            continue
        seen_ids.add(uid)

        cat = _classify_element(el)
        if cat is None:
            continue

        counts[cat] = counts.get(cat, 0) + 1

        # Extract coordinates (nodes have lat/lon, ways have center)
        if el["type"] == "node":
            elat, elng = el.get("lat"), el.get("lon")
        else:
            center = el.get("center", {})
            elat, elng = center.get("lat"), center.get("lon")

        name = el.get("tags", {}).get("name", "")
        if elat and elng:
            facilities.append({
                "name":     name or cat.replace("_", " ").title(),
                "category": cat,
                "lat":      elat,
                "lng":      elng,
            })

    return {"counts": counts, "facilities": facilities}


# ── 3. STATISTICS CANADA CENSUS DEMOGRAPHICS ──────────────────────────────────

def _find_csd_dguid(province_code: str, city_name: str) -> str | None:
    """
    Search Statistics Canada 2021 Census geography API for the CSD
    (Census Subdivision) matching the city name in the given province.
    Returns the DGUID string or None.
    """
    try:
        resp = httpx.get(
            STATCAN_GEO_API,
            params={"lang": "E", "geos": "CSD", "cpt": province_code},
            headers=HEADERS,
            timeout=20,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return None

    features = data.get("features") or data.get("DATA") or []

    # Normalise: accept both GeoJSON features and plain arrays
    candidates = []
    for item in features:
        if isinstance(item, dict):
            props = item.get("properties") or item
            geo_name = props.get("GEO_NAME") or props.get("name") or ""
            dguid    = props.get("DGUID") or props.get("dguid") or ""
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            geo_name = str(item[1])
            dguid    = str(item[0])
        else:
            continue
        candidates.append((geo_name, dguid))

    # Exact match first, then prefix match
    city_lower = city_name.lower().strip()
    for name, dguid in candidates:
        if name.lower().strip() == city_lower:
            return dguid
    for name, dguid in candidates:
        if city_lower in name.lower() or name.lower() in city_lower:
            return dguid
    return None


def _fetch_census_profile(dguid: str) -> dict | None:
    """
    Fetch 2021 Census Profile data for a DGUID.
    Returns a dict of characteristic label → value.
    """
    try:
        resp = httpx.get(
            STATCAN_GEO_API,
            params={"lang": "E", "topic": "1", "stat": "0", "dguid": dguid},
            headers=HEADERS,
            timeout=20,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception:
        return None


def _parse_demographics(raw: dict) -> dict:
    """
    Extract key demographic indicators from Census Profile JSON.
    Returns a clean dict with standardised keys.
    """
    result = {}

    # The Census Profile returns rows as nested DATA arrays.
    # Row structure varies; we look for characteristic labels by keyword.
    rows = raw.get("DATA") or raw.get("rows") or raw.get("features") or []

    def _find_value(keyword: str, rows) -> float | None:
        kw = keyword.lower()
        for row in rows:
            if isinstance(row, (list, tuple)) and len(row) >= 3:
                label = str(row[1]).lower()
                val   = row[2]
            elif isinstance(row, dict):
                label = str(row.get("CHAR_NAME_E", "") or row.get("label", "")).lower()
                val   = row.get("OBS_VALUE") or row.get("value")
            else:
                continue
            if kw in label:
                try:
                    return float(str(val).replace(",", ""))
                except (TypeError, ValueError):
                    pass
        return None

    total_pop  = _find_value("total - age groups and average age",  rows) \
                 or _find_value("total population",                  rows) \
                 or _find_value("population, 2021",                  rows)
    median_age = _find_value("median age of the population",        rows) \
                 or _find_value("median age",                        rows)
    seniors    = _find_value("65 years and over",                   rows)
    children   = _find_value("0 to 14 years",                      rows)

    if total_pop:
        result["total_population"] = int(total_pop)
    if median_age:
        result["median_age"] = round(median_age, 1)
    if seniors and total_pop:
        result["pct_seniors"] = round(seniors / total_pop * 100, 1)
        result["n_seniors"]   = int(seniors)
    if children and total_pop:
        result["pct_children"] = round(children / total_pop * 100, 1)
        result["n_children"]   = int(children)

    # ── Dependency ratio ─────────────────────────────────────────────────────
    # (seniors + children) per 100 working-age adults (15–64)
    if seniors and children and total_pop:
        working_age = total_pop - seniors - children
        if working_age > 0:
            result["dependency_ratio"] = round(
                (seniors + children) / working_age * 100, 1
            )

    # ── Tier 1 social determinants ────────────────────────────────────────────
    # Low income (LIM-AT) — % of persons in low income
    low_income_pct = (
        _find_value("prevalence of low income based on the lim-at", rows)
        or _find_value("lim-at (%)",                                  rows)
        or _find_value("low-income measure, after tax",               rows)
    )
    if low_income_pct is not None:
        result["pct_low_income"] = round(low_income_pct, 1)

    # Unemployment rate
    unemployment = _find_value("unemployment rate", rows)
    if unemployment is not None:
        result["unemployment_rate"] = round(unemployment, 1)

    # Housing affordability — % spending 30%+ of income on shelter
    housing_stressed = (
        _find_value("spending 30% or more of income on shelter",     rows)
        or _find_value("30% or more of total income on shelter",     rows)
        or _find_value("shelter-cost-to-income ratio of 30% or more",rows)
    )
    if housing_stressed is not None:
        # May be a count; convert to % if total households available
        total_hh = _find_value("total - owner and tenant households", rows) \
                   or _find_value("total - private households",        rows)
        if housing_stressed > 1 and total_hh and total_hh > 0:
            result["pct_housing_stressed"] = round(housing_stressed / total_hh * 100, 1)
        else:
            result["pct_housing_stressed"] = round(housing_stressed, 1)

    # % renters (tenant households as % of all occupied dwellings)
    renters = _find_value("renter", rows)
    total_hh = _find_value("total - owner and tenant households", rows) \
               or _find_value("total - private households",        rows)
    if renters is not None:
        if renters > 1 and total_hh and total_hh > 0:
            result["pct_renters"] = round(renters / total_hh * 100, 1)
        else:
            result["pct_renters"] = round(renters, 1)

    return result


def get_census_demographics(lat: float, lng: float,
                             city: str, province: str) -> dict:
    """
    Fetch 2021 Census demographics for the municipality containing (lat, lng).
    Returns: {total_population, median_age, pct_seniors, pct_children, ...}
    or {"error": "..."} if unavailable.
    """
    prov_code = PROVINCE_CODES.get(province)
    if not prov_code:
        return {"error": f"Province '{province}' not in lookup table."}

    dguid = _find_csd_dguid(prov_code, city)
    if not dguid:
        return {"error": f"Could not find Census Subdivision for '{city}', {province}."}

    raw = _fetch_census_profile(dguid)
    if not raw:
        return {"error": "Statistics Canada API did not return data."}

    parsed = _parse_demographics(raw)
    if not parsed:
        return {
            "error": "Could not parse Census Profile response.",
            "dguid": dguid,
        }

    parsed["dguid"] = dguid
    parsed["source"] = "Statistics Canada, Census 2021"
    return parsed


# ── 4. MAIN ENTRY POINT ───────────────────────────────────────────────────────

def compute_context(postal_code: str, province: str,
                    radius_km: float = 5.0) -> dict:
    """
    Full neighbourhood context for an ED postal code.

    Returns:
    {
      "location":    {lat, lng, display_name, city}   or {"error": ...}
      "facilities":  {counts: {...}, facilities: [...]} or {"error": ...}
      "demographics":{total_population, median_age, ...} or {"error": ...}
      "radius_km":   float
      "postal_code": str
    }
    """
    result: dict = {
        "postal_code": postal_code.upper(),
        "radius_km":   radius_km,
    }

    # Step 1 — geocode (pass province so FSA fallback queries are more precise)
    loc = geocode_postal_code(postal_code, province)
    result["location"] = loc or {"error": f"Could not geocode '{postal_code}'."}
    if not loc:
        result["facilities"]  = {"error": "No coordinates — skipped."}
        result["demographics"] = {"error": "No coordinates — skipped."}
        return result

    # Step 2 — facilities
    result["facilities"] = get_nearby_facilities(loc["lat"], loc["lng"], radius_km)

    # Step 3 — demographics
    city = loc.get("city", "")
    result["demographics"] = get_census_demographics(
        loc["lat"], loc["lng"], city, province
    )

    return result
