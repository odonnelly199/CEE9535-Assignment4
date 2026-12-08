
# CEE 9535 Assignment 4: Reproducible Precipitation Analysis

## Overview

This repository compares daily precipitation from Daymet V4 R1
with Environment and Climate Change Canada (ECCC) station
observations at London International Airport, Ontario.

The analysis evaluates the suitability of gridded precipitation
data for characterising precipitation magnitude, extremes
and long-term trends in southern Ontario. This supports a
hydroclimate research project investigating precipitation,
lake levels and waves near Port Stanley, Ontario.

Data were retrieved for 1980–2002. Following quality control and annual 
completeness screening, the common analysis period is 1980–2001, comprising
 22 eligible years and 8,007 paired daily observations. The year 2002 was
 excluded because the ECCC station record did not meet the minimum requirement
 of 90% valid daily observations.

This repository was adapted from CEE 9535
Assignment 4 starter repository.

## 1. Install the environment (once)

### Requirements

- Python 3.12
- Windows 11 (tested operating system)
- Internet access for initial package installation

Python can be downloaded from https://www.python.org/.

Download or clone this repository and open Command Prompt
in the repository root (the folder containing `run.bat`
and `requirements.txt`).

Create an isolated Python environment:

```cmd
py -3.12 -m venv .venv
```

Activate the environment:

```cmd
.venv\Scripts\activate.bat
```

Install the required packages:

```cmd
python -m pip install -r requirements.txt
```

All direct and indirect package dependencies are pinned
to their tested versions in `requirements.txt`.

Alternatively, users with Conda may create the environment
using:

```bash
conda env create -f environment.yml
conda activate cee9535-a4
```

The virtual environment installation method was tested
using Python 3.12.10 on Windows 11. The Conda alternative
has not been independently tested.

## 2. Run the analysis

From the repository root, with the environment activated,
run the following command on Windows:

```cmd
run.bat
```

Alternatively, on Linux or macOS:

```bash
bash run.sh
```

The analysis can also be executed directly:

```bash
python src/analysis.py
```

The workflow reads only the committed input files in
`data/raw/` and runs entirely offline. No API account,
credentials, manual data processing or Jupyter notebook
execution is required.

## 3. Outputs and runtime

The workflow automatically generates the following files.

### Figures

| File | Description |
|---|---|
| `figures/compare.png` | Daily precipitation time series and scatter plot with a one-to-one line. |
| `figures/extremes.png` | Annual maximum daily precipitation and Gumbel return-level comparison. |

### Numerical results

| File | Description |
|---|---|
| `results/compare_table.csv` | Summary statistics, bootstrap confidence intervals, return levels and trend statistics. |
| `results/annual_completeness.csv` | Annual record counts, completeness fractions and year eligibility. |
| `results/annual_maxima.csv` | Annual maximum daily precipitation for both datasets. |
| `results/paired_daily.csv` | Quality-controlled and aligned daily precipitation measurements. |

The complete workflow took 5.36 seconds when tested using Python 3.12.10 on the
author's Windows 11 computer. The execution time is reported automatically at 
the end of each run and may vary depending on hardware and execution conditions.
This excludes environment installation and optional data retrieval.

Successful execution ends with:

All automated checks passed.
Figures saved to: ...
Results saved to: ...
Total execution time: X.XX seconds

## 4. Expected results

The following values provide reference results for
checking successful reproduction.

| Statistic | Expected value |
|---|---:|
| First eligible year | 1980 |
| Last eligible year | 2001 |
| Eligible years | 22 |
| Paired daily observations | 8007 |
| Mean ECCC precipitation (mm/day) | 2.7541 |
| Mean Daymet precipitation (mm/day) | 2.8662 |
| Daily bias (mm/day) | 0.1122 |
| 95% bias CI lower (mm/day) | 0.0758 |
| 95% bias CI upper (mm/day) | 0.1472 |
| Precipitation ratio | 1.0407 |
| Percentage bias (%) | 4.0737 |
| Pearson correlation | 0.8846 |
| Daily RMSE (mm/day) | 3.0018 |
| ECCC mean annual maximum (mm/day) | 51.4227 |
| Daymet mean annual maximum (mm/day) | 46.0668 |
| ECCC 10-year return level (mm/day) | 74.5078 |
| Daymet 10-year return level (mm/day) | 64.4346 |
| ECCC Sen's slope (mm/day/year) | -0.4500 |
| Daymet Sen's slope (mm/day/year) | -0.1820 |
| ECCC Mann-Kendall p-value | 0.3972 |
| Daymet Mann-Kendall p-value | 0.7780 |

Daymet overestimates mean daily precipitation by 4.07%
but underestimates the mean annual maximum by 10.42%
and the Gumbel 10-year return level by 13.52%.

## 5. Analysis methodology

The analysis performs the following steps:

1. Verify SHA-256 checksums of the raw input files.
2. Convert Daymet year and day-of-year into calendar dates.
3. Treat ECCC trace precipitation as zero and exclude
   missing, accumulated and negative precipitation values.
4. Calculate annual completeness for both datasets
   relative to the Gregorian calendar.
5. Retain years with at least 90% completeness in each
   dataset and pair valid observations by calendar date.
6. Calculate daily means, bias, precipitation ratio,
   Pearson correlation and RMSE.
7. Estimate the 95% bias confidence interval using
   2,000 whole-year bootstrap resamples.
8. Compare annual maxima and Gumbel 10-year return levels.
9. Calculate Mann-Kendall trend statistics and Sen's slopes.
10. Generate figures and numerical results.

The bootstrap uses a fixed random seed of 9535.

The statistical functions in `src/a4_compare.py` are
retained from the instructor's Assignment 4 starter
repository.

## 6. Automated checks

The workflow checks:

- Input files exist and contain the expected record counts.
- Raw input SHA-256 checksums match the retrieval log.
- Daymet precipitation units match the assumed units.
- Calendar dates are unique.
- Paired precipitation measurements are non-negative.
- Sufficient eligible years are available.
- Paired record counts agree with the completeness table.
- The precipitation ratio lies within the specified
  plausibility range of 0.5-1.5.
- All required numerical summary statistics are finite.
- All expected output files exist and are non-empty.

## 7. Data retrieval (optional)

The original data files required for the analysis are
included in `data/raw/`.

To execute the scripted retrieval separately:

```bash
python src/fetch_data.py
```

An internet connection is required for this step.

The retrieval script does not overwrite existing data files.
To repeat a live retrieval, use a separate working copy
rather than modifying the archived inputs of this repository.

Live API responses may change if the providers revise
their datasets. The committed inputs represent the
data used to produce the reported results.

## 8. Data provenance and licences

The analysis uses the following two input files:

- `data/raw/daymet_43.033_-81.151_1980_2002.csv`
- `data/raw/eccc_daily_6144475_1980_2002.csv`

Both datasets are redistributed under their respective
provider terms of use.

Daymet data are openly available through ORNL DAAC,
with appropriate attribution to the original dataset.

ECCC observations are distributed under the
Open Government Licence - Canada:
https://open.canada.ca/en/open-government-licence-canada

Complete data provenance, retrieval parameters, timestamps,
checksums, quality control decisions and limitations
are documented in `DATA_CARD.md`.

The full API request history is retained in
`data/raw/REQUESTS.jsonl`.

## 9. Verify raw data integrity

On Windows, the SHA-256 checksums can be calculated using:

```cmd
certutil -hashfile "data\raw\daymet_43.033_-81.151_1980_2002.csv" SHA256
certutil -hashfile "data\raw\eccc_daily_6144475_1980_2002.csv" SHA256
```

Expected SHA-256 checksums:

Daymet:

```text
23c0ee29df83819fe41110893058042af0b4d5497672f0f4ec081573d407ab3a
```

ECCC:

```text
9a299388a3af98c3ce74e52f9bb2c1a141974e310875bddf2dd1d48125f74698
```

These checks are also performed automatically whenever
the analysis is executed.

## 10. Citation and code licence

See `CITATION.cff` for information on citing this repository.

Code licence: MIT (see `LICENSE`).

### Data citations

Thornton, M.M., R. Shrestha, Y. Wei, P.E. Thornton,
S-C. Kao, and B.E. Wilson. (2022).
Daymet: Daily Surface Weather Data on a 1-km Grid for
North America, Version 4 R1. ORNL DAAC.
https://doi.org/10.3334/ORNLDAAC/2129

Environment and Climate Change Canada. (2026).
National Climate Archive, daily climate observations
for London International Airport (Climate ID 6144475).
Retrieved December 2, 2026, through the MSC GeoMet API.
https://api.weather.gc.ca/collections/climate-daily
