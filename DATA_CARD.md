
# Data card: gridded product

| Field | Entry |
|---|---|
| Dataset name and version | Daymet: Daily Surface Weather Data on a 1-km Grid for North America, Version 4 R1. The retrieved file reports Daymet Software Version 4.0. |
| Provider and citation (with DOI) | ORNL DAAC; Thornton et al. (2022), https://doi.org/10.3334/ORNLDAAC/2129 |
| Variables, units as stated in the metadata | Daily total precipitation, `prcp (mm/day)`, representing liquid water equivalent of precipitation. |
| Spatial coverage and resolution; the point or box retrieved | North America, 1 km spatial resolution. Single-point extraction at latitude 43.033 N and longitude 81.151 W, corresponding to London International Airport, Ontario. Daymet tile 11930; reported elevation 274 m. |
| Temporal coverage and step; the period retrieved | Daily data from 1980 onwards. Requested period: 1980-01-01 to 2002-12-31. Analysis period: 1980-2001, following annual completeness screening. |
| Access route (API, client and client version) | Daymet Single Pixel Extraction API, accessed using the Python 3.13.5 standard library (`urllib.request` and `urllib.parse`). The workflow was subsequently tested under Python 3.12.10. |
| Exact query | See the API request below and `data/raw/REQUESTS.jsonl`. |
| Date and time of the request (UTC) | 2026-12-02 16:15:22 UTC |
| File format | Original CSV response, including provider metadata and column units. |
| Raw data filename | `daymet_43.033_-81.151_1980_2002.csv` |
| SHA-256 checksum | `23c0ee29df83819fe41110893058042af0b4d5497672f0f4ec081573d407ab3a` |
| Licence, linked, with attribution and redistribution conditions | [NASA EOSDIS Data Use Policy](https://www.earthdata.nasa.gov/engage/open-data-services-and-software/data-use-policy). Daymet data are openly available for use and redistribution. The original provider and dataset DOI are acknowledged following the [Daymet citation guidance](https://daymet.ornl.gov/citations). |
| Known limitations the provider states | Daymet is an interpolated gridded product derived from weather station observations. It uses a 365-day calendar, retaining February 29 but omitting December 31 in leap years. |
| Conversions applied after retrieval | Year and day-of-year converted into Gregorian calendar dates. Precipitation units retained as mm/day. Missing dates are not filled or interpolated. |
| Retrieval checks performed | 8,395 daily records retrieved, matching the expected 23 x 365 records. No missing precipitation values. Units verified directly from the CSV metadata. A separate API request confirmed precipitation of 15.08 mm/day on 1980-01-10. SHA-256 checksum verified. |

## Daymet exact API request

```text
https://daymet.ornl.gov/single-pixel/api/data?lat=43.033&lon=-81.151&vars=prcp&start=1980-01-01&end=2002-12-31
```

## Independent retrieval verification

A separate request was made for January 1980:

```text
https://daymet.ornl.gov/single-pixel/api/data?lat=43.033&lon=-81.151&vars=prcp&start=1980-01-01&end=1980-01-31
```

The precipitation value on 1980-01-10 was 15.08 mm/day in both
the original and independently retrieved records, giving a
difference of 0.00 mm/day.

This verifies the consistency of the retrieval, rather than
independently validating the gridded precipitation estimate.

## Observed series used for the comparison

| Field | Entry |
|---|---|
| Station or gauge identifier and name | London International Airport, Ontario; Climate ID 6144475; WMO ID 71623; Transport Canada ID YXU. |
| Provider and citation | Environment and Climate Change Canada (ECCC), National Climate Archive, daily climate observations through the MSC GeoMet API. Retrieved December 2, 2026. |
| Dataset version | Live MSC GeoMet `climate-daily` collection. No fixed dataset release identifier was supplied in the retrieved response. |
| Licence | [Open Government Licence - Canada](https://open.canada.ca/en/open-government-licence-canada). Redistribution is permitted provided the source is acknowledged and the licence conditions are respected. |
| Variables and units | `LOCAL_DATE`, `TOTAL_PRECIPITATION` (mm), and `TOTAL_PRECIPITATION_FLAG`. |
| Spatial support | Point-based meteorological station measurements. |
| Station coordinates | 43°01'59" N, 81°09'04" W. |
| Station elevation | 278 m above sea level. |
| Distance and elevation difference from the gridded point or basin | Approximately 0.05 km between the station coordinates and requested Daymet coordinates. The actual grid-cell centre distance was not determined. Daymet elevation is 274 m, 4 m below the station elevation. |
| Access route and client version | MSC GeoMet OGC API, `climate-daily` collection. Python 3.13.5 standard library (`urllib.request`, `urllib.parse`, and `json`) and pandas 2.3.1. |
| Exact query | See request parameters below. All nine paginated request URLs are preserved in `data/raw/REQUESTS.jsonl`. |
| Date and time of retrieval (UTC) | 2026-12-02 16:15:26 UTC, recorded upon completion of retrieval. |
| Raw data filename | `eccc_daily_6144475_1980_2002.csv` |
| File format | CSV generated programmatically from the paginated API JSON responses, retaining original observation values and quality flags. |
| SHA-256 checksum | `9a299388a3af98c3ce74e52f9bb2c1a141974e310875bddf2dd1d48125f74698` |
| Period and completeness | Requested period: 1980-2002. All 8,401 expected calendar dates were retrieved, including 8,317 non-missing precipitation measurements and 84 missing values (99.00% overall completeness). |
| Retrieval checks | Expected and retrieved record counts match. SHA-256 checksum verified. Precipitation units confirmed from ECCC documentation. |
| Known limitations | Missing measurements, trace precipitation, point-scale spatial support and potential differences in daily precipitation accumulation periods relative to Daymet. |

## ECCC exact API request parameters

Endpoint:

https://api.weather.gc.ca/collections/climate-daily/items

| Parameter | Value |
|---|---|
| `f` | `json` |
| `CLIMATE_IDENTIFIER` | `6144475` |
| `datetime` | `1980-01-01/2002-12-31` |
| `sortby` | `LOCAL_DATE` |
| `limit` | `1000` |
| `properties` | `LOCAL_DATE,TOTAL_PRECIPITATION,TOTAL_PRECIPITATION_FLAG` |

The retrieval script follows the next-page links supplied by
the API until all records have been retrieved. Nine requests
were required.

The complete request URLs are recorded in
`data/raw/REQUESTS.jsonl`.

## Quality control and common period

The ECCC record contained:

- 7,177 records without a precipitation flag.
- 1,223 trace precipitation flags (T).
- One missing precipitation flag (M).
- No accumulated precipitation flags (A).
- 84 missing precipitation measurements.

The following processing rules were applied in `src/analysis.py`:

1. Convert trace precipitation to zero.
2. Exclude missing and accumulated precipitation measurements.
3. Exclude negative precipitation values.
4. Check that calendar dates are unique.
5. Calculate annual completeness relative to the number of
   Gregorian calendar days in each year.
6. Retain years in which both datasets individually contain
   at least 90% valid daily precipitation measurements.
7. Pair only dates with valid precipitation in both datasets.

The year 2002 was excluded because ECCC completeness was
83.29%, below the required 90% threshold.

The final common analysis period is 1980-2001, comprising
22 eligible years and 8,007 paired daily observations.

No missing measurements were interpolated. No temporal shift
was applied between the datasets. Matching calendar dates
does not necessarily guarantee identical daily accumulation
windows.

## Limitations of the comparison

Daymet represents a gridded precipitation estimate, whereas
ECCC represents precipitation measured at a point.

Spatial interpolation can smooth local precipitation extremes.
Differences in precipitation accumulation periods and measurement
uncertainty can also contribute to disagreement.

Because Daymet is derived from weather station observations,
the comparison is not necessarily independent of the station
data used in developing the gridded product.

Annual maxima in years with missing observations may
underestimate the true annual maximum precipitation.

## Redistribution and reproducibility

Both daily precipitation files are redistributed in `data/raw/`
under their respective provider terms of use.

The raw files are retained without subsequent manual editing.
All processing is performed by `src/analysis.py`.

API requests, retrieval timestamps and SHA-256 checksums are
recorded in `data/raw/REQUESTS.jsonl`.

The `.gitattributes` configuration prevents Git from modifying
raw data line endings during checkout.

The analysis runs offline using the committed data files.
No account, API credential or new data download is required.

## References and provider documentation

Thornton, M.M., R. Shrestha, Y. Wei, P.E. Thornton,
S-C. Kao, and B.E. Wilson. (2022).
Daymet: Daily Surface Weather Data on a 1-km Grid for
North America, Version 4 R1. ORNL DAAC, Oak Ridge,
Tennessee, USA.
https://doi.org/10.3334/ORNLDAAC/2129

Daymet Single Pixel Extraction Tool:
https://daac.ornl.gov/DAYMET/guides/Daymet_SPET.html

Daymet citation guidance:
https://daymet.ornl.gov/citations

Environment and Climate Change Canada.
MSC GeoMet API, Climate - Daily Observations:
https://api.weather.gc.ca/collections/climate-daily

ECCC station metadata:
https://climate.weather.gc.ca/climate_normals/results_1981_2010_e.html?climate_id=6144475

Open Government Licence - Canada:
https://open.canada.ca/en/open-government-licence-canada
