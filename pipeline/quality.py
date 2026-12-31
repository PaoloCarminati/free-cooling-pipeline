"""Step 3 - Quality: compare the silver table with the data contract."""
from datetime import date


class ContractError(Exception):
    """The data does not respect the contract."""


def expected_hours(config):
    days = sum((date(year + 1, 1, 1) - date(year, 1, 1)).days for year in config["years"])
    return days * 24


def check_contract(con, contract, config):
    """Return one row per check: (check, number of problems)."""
    table = contract["dataset"]
    actual = {name: kind for name, kind, *_ in con.execute(f"DESCRIBE {table}").fetchall()}
    expected = {name: rule["type"] for name, rule in contract["columns"].items()}
    results = [("columns and types match the contract", len(set(actual.items()) ^ set(expected.items())))]
    if results[0][1]:
        return results  # the other checks need the right columns

    def count(condition):
        return con.execute(f"SELECT count(*) FROM {table} WHERE {condition}").fetchone()[0]

    for name, rule in contract["columns"].items():
        if rule.get("required"):
            results.append((f"{name} is always present", count(f"{name} IS NULL")))
        if "minimum" in rule:
            low, high = rule["minimum"], rule["maximum"]
            results.append((f"{name} is between {low} and {high}", count(f"{name} NOT BETWEEN {low} AND {high}")))

    key = ", ".join(contract["unique_key"])
    duplicates = con.execute(
        f"SELECT count(*) FROM (SELECT {key} FROM {table} GROUP BY {key} HAVING count(*) > 1)"
    ).fetchone()[0]
    results.append((f"no duplicates on {key}", duplicates))

    if contract["complete_hours"]:
        hours = dict(con.execute(f"SELECT city, count(DISTINCT observed_at) FROM {table} GROUP BY city").fetchall())
        missing = sum(abs(expected_hours(config) - hours.get(city["name"], 0)) for city in config["cities"])
        results.append(("every city has every hour", missing))
    return results


def enforce(results):
    """Stop the pipeline if any check found a problem."""
    broken = [f"{check}: {problems} problems" for check, problems in results if problems]
    if broken:
        raise ContractError("; ".join(broken))
