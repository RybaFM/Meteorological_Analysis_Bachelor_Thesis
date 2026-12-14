# Analysis of the Impact of Meteorological Conditions on Mosquito Abundance — *Bachelor Thesis (In Progress)*


## Study Sites & Data Sources

Hourly meteorological records (April–October, 2024–2025) are collected via automated **Ogimet SYNOP** parsing (`code/ogimet_service.py`).

| Primary WMO Station | Location | Coordinates | Elevation | Distance to Trap Site | Trap ID | Paired Alternative Station (Imputation) |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **WMO 11858** | Hurbanovo | 47.8725° N, 18.1931° E | 115 m | 22.6 km | `KN` | WMO 12836 — Tata (128 m, 26 km, Danubian lowland) |
| **WMO 11903** | Sliač | 48.6425° N, 19.1419° E | 313 m | 4.1 km | `BB` | WMO 11900 — Žiar nad Hronom (275 m, 22 km, Hron valley) |
| **WMO 11978** | Trebišov – Milhostov | 48.6631° N, 21.7219° E | 105 m | 25.2 km | `MI.1` | *Not required (no long missing periods)* |

---

## Methodology & Preliminary Temperature Analysis Results

### 1. Missing Data Analysis & Data Imputation
An inspection of the dataset revealaed that there were 223 rows (0.84% of the total recorded hours) where temperature data
was missing in total and most of them were in location 11903. Location 11858 had
38 missing temperature records, 11903 had 166 and 11978 had 19. There were 57 single-hour temperature missing records. There were 12 continuous periods where temperature data was missing. Median duration of those
periods was 4 hours. Most periods lasted up to 10 hours, with one exception of 117
hours. Locations 11858 and 11978 included only small to moderate continuous missing
periods, while location 11903 included bigger missing periods including one that lasted 117 hours that happened in the second half of July. Rows with ’existence’ marked as ’yes’ or ’no’ that had missing temperature data
were mainly isolated single hours, while rows marked as ’NIL’ were usually part of
missing period.

To reconstruct the missing temperature values without distorting local thermal patterns, a two-stage imputation procedure was applied. Firstly are filled all big (>3 hours) gaps using linear regression that predicts primary stations temperature data based on alternative stations data (RMSE for WMO 11858 is 1.34°C and RMSE for WMO 11903 is 1.19°C). Then are filled small ($\le$ 3 hours) gaps with linear interpolation.
Linear interpolation is used, since there only remain small gaps that do not include
complex heat curve patterns, for which linear interpolation is the most precise filler.

---

### 2. Statistical Testing & Historical Baseline Comparison

Because observed *Culex pipiens* counts differed significantly between 2024 and 2025, statistical testing was performed to determine whether underlying meteorological conditions also diverged across seasons:

* **Inter-Annual Comparison (2024 vs. 2025):** Paired Student's *t*-tests were applied to evaluate whether meteorological conditions differed significantly between the two study years. Tests showed that year 2024 was warmer than year 2025.
* **Historical Baseline Comparison (2024 & 2025 vs. 2013–2023):** Each study year was tested against an 11-year historical baseline (2013–2023, to be expanded with additional years) using Crawford-Howell test to assess whether 2024 or 2025 deviated significantly from long-term regional norms. Tests showed that 2024 was exceptionally close to being a statistical anomaly (p = 0.059).

#### Self-Contained Diurnal Heat-Curve Imputation (2013–2023)
Rather than downloading paired alternative-station records for the 2013–2023 historical baseline, missing temperature values were reconstructed using a custom, single-station **diurnal heat-curve scaling** algorithm (`code/cleaning.py`):

1. For each day containing missing temperature records, an **average diurnal heat curve** $\bar{T}(h)$ is computed from the hourly temperature means of the 3 preceding and 3 following days ($\pm 3$-day window, excluding the target day).
2. Using the observed hourly measurements on the target day, the average heat curve is linearly fitted and stretched via least squares ($\hat{T}(h) = a\,\bar{T}(h) + b$) to match that day's thermal baseline and amplitude.
3. Missing hours are imputed directly from the fitted curve $\hat{T}(h)$, accurately reconstructing the diurnal temperature cycle in nearly all cases without requiring external station data.

---

### 3. Biological Feature Engineering: Hatching Rate Index (HRI)
The derivation of the Hatching Rate Index (HRI) is based on empirical temperature thresholds for Culex pipiens egg development reported in the literature. The eggs hatch after only one day at 30°C, after three days at 20°C, ten days at 10°C, and below 7°C, embryonic development cannot be completed [1]. Egg hatching remained relatively steady at 70–81% at 15–27.5 °C, then fell off at 30 °C and ceased at 32.5 °C [2].

Conceptually, each hourly value represents the proportion of embryonic development completed in one hour, while the weekly total is the number of developmental cycles that could be completed within a week.

Two candidate formulations were evaluated (both returning $0$ for $T < 7\text{ °C}$ and capped at $1/24$ above $30\text{ °C}$):

- **Newton Interpolation (Selected):**

  ```math
  R_{\text{interp}}(T) =
  \begin{cases}
  0, & T < 7, \\
  5.319 \times 10^{-6}\,T^3 - 2.288 \times 10^{-4}\,T^2 + 4.114 \times 10^{-3}\,T - 0.01941, & 7 \le T \le 30, \\
  \frac{1}{24}, & T > 30.
  \end{cases}
  ```

- **Quadratic Least-Squares Approximation (Rejected):**

  ```math
  R_{\text{approx}}(T) =
  \begin{cases}
  0, & T < 7, \\
  7.074 \times 10^{-5}\,T^2 - 8.721 \times 10^{-4}\,T + 3.911 \times 10^{-3}, & 7 \le T \le 30, \\
  \frac{1}{24}, & T > 30.
  \end{cases}
  ```

![Comparison of interpolation and approximation for HRI](temperature_analysis/images/intvsapr.png)

The approximation method was rejected in favor of interpolation because an error for temperatures under 15 is huge, which is not negligible.

This index relies on several simplifying assumptions. In particular, laboratory development durations at a constant temperature are applied to fluctuating temperatures, air temperature replaces water temperature in the hatchery, and the index covers only eggs, not larvae or pupae.

#### Weekly HRI vs. *Culex pipiens* Abundance (2024–2025)

![Weekly Hatching Rate Index combined with Culex pipiens complex counts across WMO stations 11858, 11903, and 11978 for 2024 and 2025](temperature_analysis/images/hrimosq.png)

*Comparison of weekly HRI totals (bars) against observed weekly Cx. pipiens complex trap counts (blue line) across all three Slovak study sites. Red bars indicate weeks where temperatures exceeded 32 °C (near the upper thermal limit for egg hatching). Mosquito counts should
not be compared between each other across different locations or years based on this plot,
they are provided to show relationship between them and HRI.*

---

### 4. Testing in Negative Binomial Regression
To evaluate how different temperature representations explain overdispersed weekly *Culex pipiens* counts ($n = 120$ weekly observations), four Negative Binomial Regression models were compared using Log-Likelihood, AIC, BIC, and cross-validation error:

* **Baseline:** Locality, year, week number, and $\text{week}^2$.
* **HRI:** Baseline + weekly Hatching Rate Index for the current week and 4 preceding weeks.
* **Avg Temp:** Baseline + weekly average temperature features for the current week and 4 preceding weeks.
* **Temperature Bins (PCA):** Baseline + hourly counts across 7 thermal intervals ($<7$, $7\text{–}10$, $10\text{–}15$, $15\text{–}20$, $20\text{–}25$, $25\text{–}30$, $>30\text{ °C}$) for the current and 4 preceding weeks. Because the full 38-parameter specification would not converge on 120 rows, temperature bin features were compressed via **PCA** (3–10 components evaluated via cross-validation; **4 principal components** selected).

#### Model Comparison

| Model | Log-Likelihood | AIC | BIC | CV Error |
| :--- | :---: | :---: | :---: | :---: |
| **Baseline** | -553.36 | 1120.72 | **1140.23** | 2.493 |
| **HRI** | -551.47 | 1126.94 | 1160.39 | 2.488 |
| **Avg Temp** | -551.04 | 1126.08 | 1159.53 | 2.506 |
| **Temperature Bins (PCA)** | **-545.66** | **1113.33** | 1143.99 | **2.447** |

#### Key Findings
* The **Temperature Bins (PCA)** model achieved the highest log-likelihood (**-545.66**), lowest AIC (**1113.33**, improving on the baseline by >7 points), and lowest cross-validation error (**2.447**).
* Due to the stronger complexity penalty on a small sample ($n = 120$), the **Baseline** retained a slightly lower BIC (**1140.23** vs. **1143.99** for Temperature Bins).

---

## Repository Structure

```text
├── code/
│   ├── ogimet_service.py          # Automated Ogimet SYNOP downloader & raw message parser
│   ├── era5L_service.py           # Copernicus CDS API client & xarray/cfgrib ERA5-Land parser
│   ├── cleaning.py                # Gap detection, two-stage imputation & diurnal curve utilities
│   ├── config.py                  # Station metadata, trap-site mappings & pipeline constants
│   └── runner.py                  # Interactive CLI for batch SYNOP data retrieval
├── missing_data_analysis/
│   └── missing_data_analysis.ipynb    # Missingness EDA, station regression models & imputation validation
├── precipitation_analysis/
│   └── ogimet_precip_analysis.ipynb   # Precipitation analysis
└── temperature_analysis/
    └── ogimet_temperature_analysis.ipynb  # Temperature analysis
```

---

## Tech Stack

* **Language:** Python
* **Data Processing & Reanalysis:** `pandas`, `numpy`, `xarray`, `cfgrib`, `cdsapi`, `requests`
* **Statistical Analysis & Modeling:** `scikit-learn`, `statsmodels`, `scipy`
* **Visualization:** `matplotlib`, `seaborn`

---

## Data Availability

Raw meteorological dumps, ERA5-Land GRIB files, institutional *Culex pipiens* surveillance counts, and thesis manuscript drafts are excluded from this public repository. Meteorological station records can be re-downloaded directly via `code/ogimet_service.py` and `code/era5L_service.py`.

---

## References

1. European Centre for Disease Prevention and Control (ECDC). *Culex pipiens – Factsheet for experts*, 2020.
2. S. Kane Moser et al. *Scoping review of Culex mosquito life history trait heterogeneity in response to temperature*. Parasites & Vectors, 16:200, 2023.
