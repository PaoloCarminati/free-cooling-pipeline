"""Steps 2 and 4 - Transform: run the SQL files that build the silver and gold layers."""
from pipeline.settings import BRONZE, SQL


def build_silver(con, config):
    """Read only the cities and years in the configuration, even if other files exist."""
    files = [
        (BRONZE / f"{city['name']}_{year}.json").as_posix()
        for city in config["cities"]
        for year in config["years"]
    ]
    con.execute((SQL / "silver.sql").read_text(encoding="utf-8"), {"files": files})


def build_gold(con, config):
    con.execute("CREATE OR REPLACE TABLE thresholds (scenario VARCHAR, max_temperature_c DOUBLE)")
    con.executemany("INSERT INTO thresholds VALUES (?, ?)", list(config["thresholds"].items()))
    con.execute((SQL / "gold.sql").read_text(encoding="utf-8"))
