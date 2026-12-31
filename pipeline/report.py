"""Step 5 - Report: export the gold tables and draw the charts."""
import csv

import matplotlib

matplotlib.use("Agg")  # draw to files, without opening windows
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

from pipeline.settings import IMAGES, RESULTS

BLUE, LIGHT_BLUE = "#257de0", "#b6d5f8"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

plt.rcParams.update({
    "font.size": 11, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "savefig.dpi": 200, "savefig.facecolor": "white",
})


def save_csv(name, header, rows):
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / name, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def export_table(con, table, order):
    result = con.execute(f"SELECT * FROM {table} ORDER BY {order}")
    save_csv(f"{table}.csv", [column[0] for column in result.description], result.fetchall())


def add_titles(fig, title, subtitle):
    fig.suptitle(title, x=0.02, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.02, 0.9, subtitle, color=MUTED, fontsize=10.5, va="top")


def draw_ranking(con, config):
    rows = con.execute("""
        SELECT city, max(share_pct) FILTER (WHERE scenario = 'strict'),
               max(share_pct) FILTER (WHERE scenario = 'base'),
               max(share_pct) FILTER (WHERE scenario = 'relaxed')
        FROM city_ranking GROUP BY city ORDER BY 3
    """).fetchall()
    limits = config["thresholds"]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    for position, (city, strict, base, relaxed) in enumerate(rows):
        ax.plot([strict, relaxed], [position, position], color=LIGHT_BLUE, linewidth=6, solid_capstyle="round")
        ax.plot(base, position, "o", color=BLUE, markersize=10)
        ax.annotate(f"{base:.0f}%", (base, position), xytext=(0, 9), textcoords="offset points", ha="center")
    ax.set_yticks(range(len(rows)), [row[0] for row in rows])
    ax.set_ylim(-0.6, len(rows) - 0.3)
    ax.set_xlim(40, 101)
    ax.set_xticks(range(40, 101, 10), [f"{tick}%" for tick in range(40, 101, 10)])
    ax.set_xlabel("Hours of the year suitable for free cooling")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    add_titles(fig, "Five cities lead, but all ten are above 60%",
               f"Dot: outdoor air up to {limits['base']} °C. Band: from {limits['strict']} °C to {limits['relaxed']} °C. "
               f"Average {min(config['years'])}-{max(config['years'])}")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(IMAGES / "city_ranking.png")
    plt.close(fig)


def draw_months(con, config):
    cities = [row[0] for row in con.execute(
        "SELECT city FROM city_ranking WHERE scenario = 'base' ORDER BY position").fetchall()]
    share = {(city, month): value for city, month, value in con.execute(
        "SELECT city, month, share_pct FROM free_cooling_by_month").fetchall()}
    grid = [[share[city, month] for month in range(1, 13)] for city in cities]

    fig, ax = plt.subplots(figsize=(10, 5.4))
    blues = LinearSegmentedColormap.from_list("blues", ["#eef5fe", "#84b9f3", "#1b64be"])
    ax.pcolormesh(grid, cmap=blues, vmin=0, vmax=100, edgecolors="white", linewidth=2)
    for y, row in enumerate(grid):
        for x, value in enumerate(row):
            ax.text(x + 0.5, y + 0.5, f"{value:.0f}", ha="center", va="center", fontsize=10,
                    color="white" if value > 75 else INK)
    ax.invert_yaxis()
    ax.set_xticks([x + 0.5 for x in range(12)], MONTHS)
    ax.set_yticks([y + 0.5 for y in range(len(cities))], cities)
    ax.tick_params(length=0)
    ax.spines["bottom"].set_visible(False)
    add_titles(fig, "Summer makes the difference",
               f"% of hours with outdoor air up to {config['thresholds']['base']} °C, by month (UTC)")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(IMAGES / "seasonality.png")
    plt.close(fig)


def build_report(con, config):
    IMAGES.mkdir(exist_ok=True)
    export_table(con, "city_ranking", "max_temperature_c, position, city")
    export_table(con, "free_cooling_by_year", "city, year, max_temperature_c")
    export_table(con, "free_cooling_by_month", "city, month")
    draw_ranking(con, config)
    draw_months(con, config)
