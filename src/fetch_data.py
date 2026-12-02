"""Scripted retrieval (Task 1). Run separately from the analysis:  python src/fetch_data.py
It writes into data/raw/ and never overwrites a file that is already there (delete the file to fetch again).
The analysis (run.sh) reads only data/raw/, so it runs offline from the committed files.

The worked example's two input files were retrieved earlier (see DATA_CARD.md). The functions below are the routes for YOUR data:
replace the SITE block, call the function you need, commit the file it writes, and record the request in DATA_CARD.md.
"""
import os, io, json, hashlib, datetime, urllib.request, urllib.parse
import pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW, exist_ok=True)

# ---- SITE: replace with yours ----
SITE = dict(name="London ON", lat=43.033, lon=-81.151, climate_id="6144475", start="1991-01-01", end="2020-12-31")

def sha256(path):
    h = hashlib.sha256(); h.update(open(path, "rb").read()); return h.hexdigest()

def log_request(path, request):
    """Append what was asked for, when, and the checksum of what came back: the raw material of the data card."""
    rec = dict(file=os.path.basename(path), request=request, utc=datetime.datetime.utcnow().isoformat(timespec="seconds"), sha256=sha256(path))
    with open(os.path.join(RAW, "REQUESTS.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")

# 1. Daymet V4 R1 single pixel (no account; 1 km; North America; 1980 to the last complete year; 365-day calendar)
def fetch_daymet_point(lat, lon, start_year, end_year, vars_="prcp,tmax,tmin"):
    out = os.path.join(RAW, f"daymet_{lat:.3f}_{lon:.3f}_{start_year}_{end_year}.csv")
    if os.path.exists(out): return out
    q = dict(lat=lat, lon=lon, vars=vars_, start=f"{start_year}-01-01", end=f"{end_year}-12-31")
    url = "https://daymet.ornl.gov/single-pixel/api/data?" + urllib.parse.urlencode(q)
    txt = urllib.request.urlopen(url, timeout=120).read().decode()
    lines = txt.splitlines(); k = next(i for i, l in enumerate(lines) if l.startswith("year,"))   # skip the metadata header
    df = pd.read_csv(io.StringIO("\n".join(lines[k:])))
    df.columns = [c.split(" ")[0] for c in df.columns]          # 'prcp (mm/day)' -> 'prcp'; units are in the header lines
    df.to_csv(out, index=False); log_request(out, url); return out

# 2. ECCC station daily climate through the MSC GeoMet API (no account; Open Government Licence - Canada)
def fetch_eccc_daily(climate_id, start, end):
    out = os.path.join(RAW, f"eccc_daily_{climate_id}_{start[:4]}_{end[:4]}.csv")
    if os.path.exists(out): return out
    rows, offset = [], 0
    while True:
        q = dict(f="json", CLIMATE_IDENTIFIER=climate_id, datetime=f"{start}/{end}", sortby="LOCAL_DATE", limit=10000, offset=offset,
                 properties="LOCAL_DATE,TOTAL_PRECIPITATION,TOTAL_PRECIPITATION_FLAG,MEAN_TEMPERATURE,MAX_TEMPERATURE,MIN_TEMPERATURE")
        url = "https://api.weather.gc.ca/collections/climate-daily/items?" + urllib.parse.urlencode(q, safe="/,")
        feats = json.load(urllib.request.urlopen(url, timeout=120))["features"]
        rows += [f["properties"] for f in feats]
        if len(feats) < 10000: break
        offset += 10000
    pd.DataFrame(rows).to_csv(out, index=False); log_request(out, url.split("&offset")[0]); return out

# 3. ERA5 hourly point time series from the Copernicus CDS (free account; key in ~/.cdsapirc, never in this repository).
#    Precipitation is an hourly accumulation in metres of water equivalent: sum the 24 hours of each UTC day and multiply by 1000.
#    The exact request form changes occasionally: open the dataset page, fill the form, press "Show API request" and paste it here.
def fetch_era5_point(lat, lon, start, end):
    import cdsapi
    out = os.path.join(RAW, f"era5_point_{lat:.2f}_{lon:.2f}_{start[:4]}_{end[:4]}.zip")
    if os.path.exists(out): return out
    req = {"variable": ["total_precipitation", "2m_temperature"], "location": {"latitude": lat, "longitude": lon},
           "date": [f"{start}/{end}"], "data_format": "csv"}
    cdsapi.Client().retrieve("reanalysis-era5-single-levels-timeseries", req, out); log_request(out, req); return out

# 4. Earth Engine (approved account; run `earthengine authenticate` once): ERA5-Land daily aggregates or CHIRPS (50 S to 50 N only)
def fetch_gee_point(lat, lon, start, end, asset="ECMWF/ERA5_LAND/DAILY_AGGR", band="total_precipitation_sum"):
    import ee; ee.Initialize()
    out = os.path.join(RAW, f"gee_{asset.replace('/', '_')}_{band}_{lat:.2f}_{lon:.2f}.csv")
    if os.path.exists(out): return out
    pt = ee.Geometry.Point([lon, lat])
    coll = ee.ImageCollection(asset).filterDate(start, end).select(band)
    feats = coll.map(lambda img: ee.Feature(None, {"date": img.date().format("YYYY-MM-dd"),
                                                   "value": img.reduceRegion(ee.Reducer.first(), pt, 1000).get(band)})).getInfo()["features"]
    df = pd.DataFrame([f["properties"] for f in feats])
    # ERA5-Land total_precipitation_sum is in metres and can carry tiny negative values: convert and clip in the analysis, and say so
    df.to_csv(out, index=False); log_request(out, dict(asset=asset, band=band, lat=lat, lon=lon, start=start, end=end)); return out

if __name__ == "__main__":
    # TODO: call the route you use, for example:
    # fetch_daymet_point(SITE["lat"], SITE["lon"], 1991, 2020)
    # fetch_eccc_daily(SITE["climate_id"], SITE["start"], SITE["end"])
    print("fetch_data: edit the __main__ block to fetch your data; the worked example's inputs are already in data/raw/")
