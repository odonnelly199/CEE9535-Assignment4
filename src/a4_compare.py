"""CEE 9535 Assignment 4: small, dependency-light functions for comparing a gridded series with an observed one.

Every function takes plain pandas Series or numpy arrays so it works for any variable. Nothing here downloads data.
"""
import numpy as np, pandas as pd
from scipy import stats

def align(a, b, how="inner"):
    """Join two Series indexed by date or year on their common index; returns a DataFrame with columns a and b, NaNs dropped."""
    df = pd.concat({"a": a, "b": b}, axis=1, join=how).dropna()
    return df

def bias_table(obs, grid):
    """Mean bias (grid minus obs), ratio of means, Pearson and Spearman correlation, RMSE, n."""
    df = align(obs, grid)
    e = df.b - df.a
    return dict(n=int(len(df)), mean_obs=float(df.a.mean()), mean_grid=float(df.b.mean()), bias=float(e.mean()),
                ratio=float(df.b.mean() / df.a.mean()) if df.a.mean() != 0 else np.nan,
                pearson=float(df.a.corr(df.b)), spearman=float(df.a.corr(df.b, method="spearman")),
                rmse=float(np.sqrt((e ** 2).mean())))

def bootstrap_ci(x, stat=np.mean, B=2000, level=0.95, seed=9535):
    """Percentile bootstrap interval of a statistic of a 1-D sample (resampling with replacement; Lecture 2)."""
    rng = np.random.default_rng(seed); x = np.asarray(x, float); x = x[np.isfinite(x)]
    bs = np.array([stat(rng.choice(x, len(x), replace=True)) for _ in range(B)])
    lo, hi = np.quantile(bs, [(1 - level) / 2, 1 - (1 - level) / 2])
    return float(stat(x)), float(lo), float(hi)

def gumbel_quantile(x, T):
    """Gumbel by the method of moments (the ECCC IDF convention, Lecture 9): x_T = mean + K_T * sd."""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    K = -np.sqrt(6) / np.pi * (0.5772 + np.log(np.log(T / (T - 1))))
    return float(x.mean() + K * x.std(ddof=1))

def mann_kendall(x):
    """Mann-Kendall S, Z and two-sided p with tie correction, and Sen's slope per step (Lecture 3). x: 1-D array in time order."""
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x)
    s = 0
    for i in range(n - 1):
        s += np.sign(x[i + 1:] - x[i]).sum()
    _, counts = np.unique(x, return_counts=True)
    var = (n * (n - 1) * (2 * n + 5) - np.sum(counts * (counts - 1) * (2 * counts + 5))) / 18
    z = (s - np.sign(s)) / np.sqrt(var) if var > 0 else 0.0
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    slopes = [(x[j] - x[i]) / (j - i) for i in range(n - 1) for j in range(i + 1, n)]
    return dict(S=int(s), Z=float(z), p=float(p), sen_slope=float(np.median(slopes)), n=n)

def annual_max(daily, value_col, date_col="date"):
    """Annual maximum of a daily series (calendar years), with the count of available days per year."""
    d = daily[[date_col, value_col]].dropna().copy()
    d["year"] = pd.to_datetime(d[date_col]).dt.year
    g = d.groupby("year")[value_col].agg(["max", "count"])
    return g.rename(columns={"max": "annual_max", "count": "days"})

def summary_lines(name_obs, name_grid, bt, ci, q10_obs, q10_grid, mk_obs, mk_grid):
    """Plain-language lines for the report, with every number from the inputs."""
    lines = [
        f"Over {bt['n']} common years the mean of {name_grid} is {bt['mean_grid']:.1f} against {bt['mean_obs']:.1f} for {name_obs}: "
        f"a bias of {bt['bias']:+.1f} (ratio {bt['ratio']:.2f}), 95 % bootstrap interval {ci[1]:+.1f} to {ci[2]:+.1f}.",
        f"Year-to-year agreement: Pearson {bt['pearson']:.2f}, Spearman {bt['spearman']:.2f}, RMSE {bt['rmse']:.1f}.",
        f"Gumbel 10-year value: {q10_grid:.1f} from {name_grid} against {q10_obs:.1f} from {name_obs}.",
        f"Mann-Kendall trend: Z = {mk_obs['Z']:.2f} (p = {mk_obs['p']:.2f}) for {name_obs}, Z = {mk_grid['Z']:.2f} (p = {mk_grid['p']:.2f}) for {name_grid}.",
    ]
    return lines

def eligible_years(df, date_col="date", cols=("obs", "grid"), min_frac=0.9):
    """Years in which both series have at least min_frac of the days present (the completeness rule of Task 3)."""
    d = df.copy(); d["year"] = pd.to_datetime(d[date_col]).dt.year
    ok = d.dropna(subset=list(cols)).groupby("year").size()
    ndays = d.groupby("year")[date_col].apply(lambda s: 366 if pd.Timestamp(f"{s.name}-12-31").dayofyear == 366 else 365)
    frac = (ok / ndays).fillna(0)
    return sorted(int(y) for y in frac[frac >= min_frac].index)

def bootstrap_bias_by_year(df, year_col="year", obs="obs", grid="grid", B=2000, level=0.95, seed=9535):
    """Bias (mean of grid minus obs over all paired steps) with a percentile bootstrap that resamples whole years,
    so that the dependence between days of the same year is kept. Works for daily, monthly or annual rows."""
    d = df.dropna(subset=[obs, grid]); years = d[year_col].unique(); rng = np.random.default_rng(seed)
    groups = {y: (g[grid] - g[obs]).to_numpy() for y, g in d.groupby(year_col)}
    est = float(np.concatenate(list(groups.values())).mean())
    bs = [np.concatenate([groups[y] for y in rng.choice(years, len(years), replace=True)]).mean() for _ in range(B)]
    lo, hi = np.quantile(bs, [(1 - level) / 2, 1 - (1 - level) / 2])
    return est, float(lo), float(hi)
