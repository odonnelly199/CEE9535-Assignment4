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

# ---- SITE CONFIGURATION ----

SITE = dict(
    name="London International Airport",
    lat=43.033,
    lon=-81.151,
    climate_id="6144475",
    start="1980-01-01",
    end="2002-12-31"
)

def sha256(path):
    h = hashlib.sha256(); h.update(open(path, "rb").read()); return h.hexdigest()

def log_request(path, request):
    """Append what was asked for, when, and the checksum of what came back: the raw material of the data card."""
    rec = dict(file=os.path.basename(path), request=request, utc=datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"), sha256=sha256(path))
    with open(os.path.join(RAW, "REQUESTS.jsonl"), "a") as f: f.write(json.dumps(rec) + "\n")

# 1. Daymet V4 R1 single pixel
# Daily precipitation, 1 km spatial resolution

def fetch_daymet_point(lat, lon, start_year, end_year,
                       vars_="prcp"):

    # Define output filename
    out = os.path.join(
        RAW,
        f"daymet_{lat:.3f}_{lon:.3f}_{start_year}_{end_year}.csv"
    )

    # Do not overwrite existing raw data
    if os.path.exists(out):
        print(f"File already exists: {out}")
        return out

    # Define API request parameters
    q = dict(
        lat=lat,
        lon=lon,
        vars=vars_,
        start=f"{start_year}-01-01",
        end=f"{end_year}-12-31"
    )

    # Construct API request URL
    url = (
        "https://daymet.ornl.gov/single-pixel/api/data?"
        + urllib.parse.urlencode(q)
    )

    # Retrieve data from Daymet
    print("Retrieving Daymet precipitation data...")
    print(url)

    with urllib.request.urlopen(url, timeout=120) as response:
        raw_data = response.read()

    # Save original response, including metadata
    with open(out, "xb") as f:
        f.write(raw_data)

    # Record request and checksum
    log_request(out, url)

    print(f"Daymet data saved to: {out}")

    return out

# 2. ECCC station daily climate through the MSC GeoMet API
# Open Government Licence - Canada

def fetch_eccc_daily(climate_id, start, end):

    # Define output filename
    out = os.path.join(
        RAW,
        f"eccc_daily_{climate_id}_{start[:4]}_{end[:4]}.csv"
    )

    # Do not overwrite existing raw data
    if os.path.exists(out):
        print(f"File already exists: {out}")
        return out

    # Define API request parameters
    q = dict(
        f="json",
        CLIMATE_IDENTIFIER=climate_id,
        datetime=f"{start}/{end}",
        sortby="LOCAL_DATE",
        limit=1000,
        properties="LOCAL_DATE,TOTAL_PRECIPITATION,TOTAL_PRECIPITATION_FLAG"
    )

    # Construct initial API request URL
    url = (
        "https://api.weather.gc.ca/collections/climate-daily/items?"
        + urllib.parse.urlencode(q, safe="/,")
    )

    # Initialise storage
    rows = []
    requests = []
    page = 1

    print("Retrieving ECCC daily precipitation data...")

    # Retrieve all pages
    while url:

        print(f"Retrieving page {page}...")

        requests.append(url)

        with urllib.request.urlopen(url, timeout=120) as response:
            data = json.load(response)

        # Extract station observations
        features = data["features"]
        rows.extend([f["properties"] for f in features])

        # Find URL for the next page
        next_url = next(
            (link["href"] for link in data.get("links", [])
             if link.get("rel") == "next"),
            None
        )

        url = urllib.parse.urljoin(url, next_url) if next_url else None

        page += 1

    # Convert observations into a table
    df = pd.DataFrame(rows)

    # Check that records were retrieved
    if df.empty:
        raise ValueError("No ECCC observations were retrieved.")

    # Save observations without modifying values or flags
    df.to_csv(out, index=False, mode="x")

    # Record all API requests and file checksum
    log_request(out, requests)

    print(f"ECCC data saved to: {out}")
    print(f"Number of records retrieved: {len(df)}")

    return out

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

    # Retrieve Daymet daily precipitation
    daymet_file = fetch_daymet_point(
        lat=SITE["lat"],
        lon=SITE["lon"],
        start_year=int(SITE["start"][:4]),
        end_year=int(SITE["end"][:4]),
        vars_="prcp"
    )

    # Retrieve ECCC daily precipitation
    eccc_file = fetch_eccc_daily(
        climate_id=SITE["climate_id"],
        start=SITE["start"],
        end=SITE["end"]
    )

    # Summarise retrieval
    print("\nData retrieval complete.")
    print("Daymet:", daymet_file)
    print("ECCC:", eccc_file)
