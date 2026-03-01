import time
import math
import requests
import geopandas as gpd
from shapely.geometry import Point

COMMUNITY_AREAS_GEOJSON = "https://data.cityofchicago.org/resource/igwz-8jzy.geojson"

CENSUS_GEOCODER = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
NOMINATIM_SEARCH = "https://nominatim.openstreetmap.org/search"

OVERPASS_URLS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.nchc.org.tw/api/interpreter",
]

HEADERS = {
    "User-Agent": "splitcart-loop-finder/1.0 (contact: veeksha3172005@gmail.com)"
}


# Distance
def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)

    a = (math.sin(dphi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2)

    return 2 * R * math.asin(math.sqrt(a))


def load_loop_polygon():
    gdf = gpd.read_file(COMMUNITY_AREAS_GEOJSON)

    for col in gdf.columns:
        if "community" in col.lower() or "name" in col.lower():
            mask = gdf[col].astype(str).str.upper().str.strip() == "LOOP"
            loop_rows = gdf[mask]
            if not loop_rows.empty:
                return loop_rows.geometry.unary_union

    raise RuntimeError("Could not find LOOP community area.")


# GeoPanda
def geocode_address(address):
    full = f"{address}, Chicago, IL"

   
    try:
        params = {"address": full, "benchmark": "Public_AR_Current", "format": "json"}
        r = requests.get(CENSUS_GEOCODER, params=params, timeout=20)
        r.raise_for_status()
        matches = r.json().get("result", {}).get("addressMatches", [])
        if matches:
            coords = matches[0]["coordinates"]
            return float(coords["y"]), float(coords["x"]), matches[0]["matchedAddress"]
    except:
        pass

    
    try:
        time.sleep(1)
        r = requests.get(
            NOMINATIM_SEARCH,
            params={"q": full, "format": "json", "limit": 1},
            headers=HEADERS,
            timeout=20
        )
        r.raise_for_status()
        data = r.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"]), data[0]["display_name"]
    except:
        pass

    return None


# overpass
def overpass_groceries(lat, lon, radius_m):

    brand_regex = "Target|Whole Foods|Walgreens|CVS|7-Eleven|7-11|7 Eleven"

    query = f"""
    [out:json][timeout:30];
    (
      nwr(around:{radius_m},{lat},{lon})[shop=supermarket];
      nwr(around:{radius_m},{lat},{lon})[shop=grocery];
      nwr(around:{radius_m},{lat},{lon})[shop=convenience];
      nwr(around:{radius_m},{lat},{lon})["name"~"{brand_regex}", i];
      nwr(around:{radius_m},{lat},{lon})["brand"~"{brand_regex}", i];
    );
    out tags center;
    """

    for url in OVERPASS_URLS:
        try:
            r = requests.post(url, data=query, timeout=35)
            if r.status_code == 200:
                return r.json().get("elements", [])
        except:
            continue

    raise RuntimeError("Overpass failed.")


def element_center(el):
    if el.get("type") == "node":
        return el.get("lat"), el.get("lon")
    c = el.get("center", {})
    return c.get("lat"), c.get("lon")


# main and print 
def find_loop_groceries(address, km, max_results=80):

    loop_poly = load_loop_polygon()

    geo = geocode_address(address)
    if geo is None:
        return {"ok": False, "error": "Address not found."}

    lat, lon, display_name = geo
    user_pt = Point(lon, lat)

    if not loop_poly.covers(user_pt):
        return {"ok": False, "error": "Address must be inside Chicago Loop."}

    radius_m = int(km * 1000)
    elements = overpass_groceries(lat, lon, radius_m)

    stores = []

    for el in elements:
        el_lat, el_lon = element_center(el)
        if el_lat is None:
            continue

        dist_m = haversine_m(lat, lon, el_lat, el_lon)
        if dist_m > radius_m:
            continue

        store_pt = Point(el_lon, el_lat)
        if not loop_poly.covers(store_pt):
            continue

        tags = el.get("tags", {})

        stores.append({
            "name": tags.get("name", "Unnamed"),
            "address": tags.get("addr:street", "Address not listed"),
            "lat": el_lat,
            "lon": el_lon,
            "distance_m": int(dist_m),
            "website": tags.get("website")
        })

    stores.sort(key=lambda x: x["distance_m"])

    return {
        "ok": True,
        "geocoded_address": display_name,
        "center": {"lat": lat, "lon": lon},
        "radius_m": radius_m,
        "stores": stores[:max_results],
    }