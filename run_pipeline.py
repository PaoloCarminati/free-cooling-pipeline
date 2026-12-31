"""Run the whole pipeline: extract -> silver -> quality checks -> gold -> report."""
import logging

import duckdb

from pipeline.extract import extract
from pipeline.quality import check_contract, enforce
from pipeline.report import build_report, save_csv
from pipeline.settings import DATABASE, load_yaml
from pipeline.transform import build_gold, build_silver

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s", datefmt="%H:%M:%S")


def main():
    config = load_yaml("config.yaml")
    contract = load_yaml("data_contract.yaml")

    logging.info("1/5 Extract: %s new files downloaded", extract(config))

    with duckdb.connect(str(DATABASE)) as con:
        build_silver(con, config)
        rows = con.execute("SELECT count(*) FROM weather_hourly").fetchone()[0]
        logging.info("2/5 Silver: %s hourly rows", f"{rows:,}")

        checks = check_contract(con, contract, config)
        save_csv("quality_report.csv", ["check", "problems"], checks)
        enforce(checks)
        logging.info("3/5 Quality: %s checks passed", len(checks))

        build_gold(con, config)
        logging.info("4/5 Gold: tables ready")

        build_report(con, config)
        logging.info("5/5 Report: files saved in results/ and images/")


if __name__ == "__main__":
    main()
