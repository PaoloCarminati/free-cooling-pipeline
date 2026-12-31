# Where in Italy could a data center use the most free cooling?

## Context and questions

Data centers need cooling all year round. When the outdoor air is cool enough, it can replace part of the mechanical cooling and save energy: this is called **free cooling**. Climate is therefore one of the factors to consider when choosing a location.

This project builds a small **data pipeline** that compares ten Italian cities, using hourly temperatures from 2021 to 2025:

1. Which city has the most hours suitable for free cooling?
2. Does the answer change with a different temperature limit or in a different year?

## Key findings

**Bolzano has the highest potential, with outdoor air at or below 22 °C for 79% of the year.** Palermo has the lowest, at 61%: a gap of about 1,560 hours a year, or 65 days.

- **Good potential everywhere:** all ten cities are above 60% in the base scenario.
- **The top is close:** Bolzano leads in four years out of five, but only 4.5 percentage points separate the first five cities. With the strict limit (18 °C), Turin is first by just 7 hours.
- **Summer makes the difference:** in July the share goes from 32% in Bolzano to 1% in Palermo. From December to February it is at least 99% in every city.

**What it means:** climate separates the first five cities from the others. Among the first five, the differences are small, so other factors such as energy supply, connectivity and natural risks should guide the choice.

![Free cooling potential by city](images/city_ranking.png)

![Free cooling by month](images/seasonality.png)

## How the pipeline works

```mermaid
flowchart LR
    A[Weather API] --> B[Bronze<br>original files]
    B --> C[Silver<br>one row per city and hour]
    C --> D{Quality checks<br>data contract}
    D -- passed --> E[Gold<br>answers to the questions]
    D -- failed --> F[Pipeline stops]
    E --> G[Tables and charts]
```

| Step | What happens | File |
|---|---|---|
| 1. Extract | Downloads only the missing files and keeps them unchanged | [`extract.py`](pipeline/extract.py) |
| 2. Silver | Creates a clean table with 438,240 hourly rows | [`silver.sql`](sql/silver.sql) |
| 3. Quality | Compares the table with the data contract | [`quality.py`](pipeline/quality.py) |
| 4. Gold | Calculates hours, ranking and seasonality | [`gold.sql`](sql/gold.sql) |
| 5. Report | Saves the tables and draws the charts | [`report.py`](pipeline/report.py) |

## The data contract

[`data_contract.yaml`](data_contract.yaml) states in plain language what users can expect from the data: columns, valid values, unique key and completeness. The pipeline reads this file and **stops before producing results** if a rule is broken. In this run, all 7 checks passed: see the [quality report](results/quality_report.csv).

## Decisions

| Topic | Decision | Reason |
|---|---|---|
| Temperature limit | Three scenarios: 18, 22 and 27 °C | The right limit depends on the data center, so the result is tested with more than one |
| Time zone | UTC | Daylight saving time would create days of 23 and 25 hours |
| Weather model | Same model (ERA5) for all years | Mixing sources would make the years less comparable |
| Period | Five complete years | A single year can be unusually hot or cold |

## Limits

- The limits of 18, 22 and 27 °C are project assumptions, not a technical standard.
- Only temperature is considered. Humidity, air quality and the cooling system also matter.
- The project counts suitable hours. It does not estimate energy or cost savings.
- The weather data describes areas of about 25 km, not a specific site. This matters most near mountains and coasts, for example in Bolzano.

## How to run it

Tested with Python 3.12. On Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python run_pipeline.py
```

The first run downloads 50 files and takes a few minutes. No account or key is needed. To change cities, years or limits, edit [`config.yaml`](config.yaml). To run the tests:

```powershell
.\.venv\Scripts\python -m unittest
```

## Repository structure

```text
├── run_pipeline.py      runs all the steps
├── config.yaml          cities, years and temperature limits
├── data_contract.yaml   rules that the data must respect
├── pipeline/            Python code, one file per step
├── sql/                 transformations
├── tests/               automatic tests on invented data
├── results/             final tables and quality report
└── images/              charts
```

## Data sources

Weather data by [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), based on ERA5 from the Copernicus Climate Change Service. The hourly data was aggregated for this project.

## In breve (italiano)

Pipeline di dati in Python e SQL che confronta dieci città italiane per capire dove un data center potrebbe usare di più l'aria esterna per il raffreddamento. Con un limite di 22 °C, Bolzano è prima con il 79% delle ore dell'anno e Palermo ultima con il 61%. Un data contract controlla la qualità dei dati e ferma il processo se qualcosa non va.
