"""Small tests on invented data: no download is needed. Run with: python -m unittest"""
import unittest

import duckdb

from pipeline.quality import ContractError, check_contract, enforce
from pipeline.settings import load_yaml
from pipeline.transform import build_gold

CONFIG = {
    "years": [2023],
    "cities": [{"name": "Testville"}],
    "thresholds": {"strict": 18, "base": 22, "relaxed": 27},
}
CONTRACT = load_yaml("data_contract.yaml")


class PipelineTest(unittest.TestCase):
    def setUp(self):
        """One year of invented data: 20 °C in every hour."""
        self.con = duckdb.connect()
        self.con.execute("""
            CREATE TABLE weather_hourly AS
            SELECT 'Testville' AS city, observed_at, 20.0::DOUBLE AS temperature_c
            FROM range(TIMESTAMP '2023-01-01', TIMESTAMP '2024-01-01', INTERVAL 1 HOUR) AS t(observed_at)
        """)

    def tearDown(self):
        self.con.close()

    def assert_broken(self, message):
        with self.assertRaisesRegex(ContractError, message):
            enforce(check_contract(self.con, CONTRACT, CONFIG))

    def test_good_data_passes(self):
        enforce(check_contract(self.con, CONTRACT, CONFIG))

    def test_missing_temperature_stops_the_pipeline(self):
        self.con.execute("UPDATE weather_hourly SET temperature_c = NULL WHERE observed_at = '2023-05-01'")
        self.assert_broken("temperature_c is always present: 1")

    def test_impossible_temperature_stops_the_pipeline(self):
        self.con.execute("UPDATE weather_hourly SET temperature_c = 99 WHERE observed_at = '2023-05-01'")
        self.assert_broken("between -30 and 50: 1")

    def test_duplicate_hour_stops_the_pipeline(self):
        self.con.execute("INSERT INTO weather_hourly SELECT * FROM weather_hourly LIMIT 1")
        self.assert_broken("no duplicates")

    def test_missing_hour_stops_the_pipeline(self):
        self.con.execute("DELETE FROM weather_hourly WHERE observed_at = '2023-05-01'")
        self.assert_broken("every city has every hour: 1")

    def test_changed_column_stops_the_pipeline(self):
        self.con.execute("ALTER TABLE weather_hourly RENAME temperature_c TO temp")
        self.assert_broken("columns and types")

    def test_thresholds_are_applied(self):
        """20 °C is too warm for the strict scenario; exactly 22 °C still counts as base."""
        self.con.execute("UPDATE weather_hourly SET temperature_c = 22 WHERE observed_at < '2023-01-02'")
        build_gold(self.con, CONFIG)
        hours = dict(self.con.execute("SELECT scenario, free_cooling_hours FROM free_cooling_by_year").fetchall())
        self.assertEqual(hours, {"strict": 0, "base": 8760, "relaxed": 8760})


if __name__ == "__main__":
    unittest.main()
