# CEE 9535 Assignment 4: starter repository (worked example included)

Start your Assignment 4 from a copy of this repository: replace the inputs, the site and the interpretation, keep the structure. As delivered it is the instructor's worked example and runs as it is. It compares Daymet V4 R1 basin-average daily precipitation over the Nith River near Canning (the gridded product) with the ECCC London CS station's annual maximum 24-hour rainfall (the observations), 1980 to 2017, and produces one figure and one table. It is also the fallback repository for Task 4 if your partner's is not available.

To make it yours: (1) edit SITE and the __main__ block of src/fetch_data.py and run it once; (2) commit the files it writes to data/raw/ (the licences of the listed products allow this with attribution); (3) point src/analysis.py at your files and your statistic; (4) fill DATA_CARD.md from data/raw/REQUESTS.jsonl; (5) rewrite this README.

## 0. Put it on GitHub (once)
    git init && git add . && git commit -m "start from the A4 starter"
    git branch -M main && git remote add origin <your repository URL> && git push -u origin main
    # when the clean-clone test passes:
    git tag v1.0 && git push origin v1.0

## 1. Install (once)
    conda env create -f environment.yml && conda activate a4      # or: pip install -r requirements.txt

## 2. Run
    bash run.sh          # Windows: run.bat, or: python src/analysis.py
This reads only data/raw/ and needs no network or account. Retrieval is separate: python src/fetch_data.py

## 3. What comes out, and how long it takes
- figures/compare.png: the two annual-maximum series (station 24-hour maxima; gridded annual maxima of daily totals) and their scatter
- results/compare_table.csv: common years, means, bias with its 95 % bootstrap interval, ratio, Pearson, RMSE, Gumbel 10-year values, Sen's slopes and Mann-Kendall p-values
About five seconds on a laptop. No download: the two input files are in data/raw/ (see DATA_CARD.md for where they came from).

## 4. Data and licences
data/raw/L8_nith_daymet_daily.csv: Daymet V4 R1 (Thornton et al. 2022, https://doi.org/10.3334/ORNLDAAC/2129), basin average over the WSC 02GA010 polygon, 1980 to 2025; Daymet data are freely available with citation. data/raw/london_cs_6144478_annual_max_24h_mm.csv: ECCC Engineering Climate Datasets, IDF v3.20, station 6144478, Table 1; Open Government Licence – Canada.

## 5. Cite
See CITATION.cff. Code licence: MIT.
