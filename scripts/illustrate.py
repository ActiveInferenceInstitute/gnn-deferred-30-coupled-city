"""Generate the graphical abstract, frontmatter plates and figure registry offline."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs/manuscript/figures"
OUT = ROOT / "output/figures"
INK, TEAL, ORANGE, GREY, LIGHT = "#102942", "#00655e", "#b84f1b", "#5d7079", "#e8f0ef"
MAIN = ["separate-no-links", "routed-both-delay0", "routed-both-delay2", "routed-both-delay4", "centralized-full-info"]
SHORT = ["Separate", "Delay 0", "Delay 2", "Delay 4", "Central"]
COLORS = [GREY, "#3c8f89", "#77b5b0", "#b7d7d4", TEAL]


def load():
    return json.loads((ROOT / "data/measurements.json").read_text(encoding="utf-8"))["evidence"]


def clean(ax):
    ax.set_facecolor("white")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#b7c6cc")
    ax.tick_params(colors=INK, labelsize=8.5)


def box(ax, x, y, w, h, text, fc=LIGHT, ec=TEAL, fs=10, color=INK, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                linewidth=1.4, edgecolor=ec, facecolor=fc, transform=ax.transAxes))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=color, weight=weight, transform=ax.transAxes)


def arrow(ax, xy1, xy2, color=TEAL, ls="-"):
    ax.add_patch(FancyArrowPatch(xy1, xy2, arrowstyle="<|-|>", mutation_scale=12, color=color,
                                 linewidth=1.7, linestyle=ls, transform=ax.transAxes))


def missed(a, v):
    return a["variants"][v]["totals"]["missed_trips_total"]


def peak(a, v):
    return a["variants"][v]["mean"]["peak_kw"]


def cost(a, v):
    return a["variants"][v]["mean"]["energy_cost_eur"]


def cover(a):
    fig = plt.figure(figsize=(13.2, 8.0), facecolor="white")
    gs = fig.add_gridspec(2, 2, height_ratios=[1.2, 1.0], width_ratios=[1.15, 1.0],
                          left=0.04, right=0.97, top=0.90, bottom=0.10, hspace=0.28, wspace=0.16)
    ax = fig.add_subplot(gs[0, 0]); ax.axis("off")
    ax.text(0.0, 1.16, "THE CITY AS COUPLED INFRASTRUCTURE", transform=ax.transAxes, fontsize=10, color=TEAL, weight="bold")
    ax.text(0.0, 0.98, "When should the bus\nfleet and the grid\nplan together?", transform=ax.transAxes,
            fontsize=24, color=INK, weight="bold", va="top", linespacing=1.12)
    ax.text(0.0, 0.50, "An electric bus depot and a CityLearn two-building feeder share\n"
            "an hourly clock, shocks and feasible bounds. Seven variants remove\n"
            "links, delay messages or centralize the joint schedule.",
            transform=ax.transAxes, fontsize=10.5, color=GREY, va="top")
    box(ax, 0.02, 0.05, 0.30, 0.24, "Grid + 2 buildings\nPV + 220 kWh\nfeeder 120 kW", fs=9.2)
    box(ax, 0.38, 0.05, 0.24, 0.24, "Headroom <-> charge\nmessage delay\n0 / 2 / 4 h", fc="#fff4ec", ec=ORANGE, fs=9.0)
    box(ax, 0.68, 0.05, 0.30, 0.24, "Depot\n6 buses, 2 routes\n3 chargers, 45 kW", fs=9.2)
    arrow(ax, (0.32, 0.17), (0.38, 0.17)); arrow(ax, (0.62, 0.17), (0.68, 0.17), color=ORANGE)
    ax = fig.add_subplot(gs[0, 1]); clean(ax)
    s, c = "separate-no-links", "centralized-full-info"
    vals = [missed(a, s), missed(a, c)]
    bars = ax.bar(["Separate", "Central"], vals, color=[GREY, TEAL], width=0.55)
    ax.set_yscale("log")
    ax.set_ylabel("Total missed trips (log scale)", color=INK)
    ax.set_title("Service: 1,095 days per variant", color=INK, fontsize=12, loc="left")
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v * 1.15, f"{v:,}", ha="center", fontsize=10, color=INK, weight="bold")
    ax.set_ylim(10, 10000)
    ax = fig.add_subplot(gs[1, 0]); clean(ax)
    x = [0, 1]
    peaks = [peak(a, s), peak(a, c)]
    costs = [cost(a, s), cost(a, c)]
    bars = ax.bar(x, peaks, color=[GREY, TEAL], width=0.5)
    for bar, v in zip(bars, peaks):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 1.5, f"{v:.1f} kW", ha="center", fontsize=9, color=INK, weight="bold")
    ax.set_xticks(x, ["Separate", "Central"])
    ax.set_ylim(0, 255)
    ax.set_ylabel("Mean peak demand (kW)", color=INK)
    ax.set_title("Peak falls; energy cost rises", color=INK, fontsize=11, loc="left")
    ax.text(0.5, 0.12, f"Mean cost: {costs[0]:.1f} -> {costs[1]:.1f} EUR/day", transform=ax.transAxes,
            ha="center", fontsize=9, color=TEAL, weight="bold")
    ax = fig.add_subplot(gs[1, 1]); ax.axis("off")
    wb = [a["variants"][s]["totals"]["route_B_waiting_minutes_per_passenger"],
          a["variants"][c]["totals"]["route_B_waiting_minutes_per_passenger"]]
    box(ax, 0.0, 0.58, 1.0, 0.36,
        f"ROUTE B WAITING\n{wb[0]:.3f} -> {wb[1]:.3f} min/passenger\nall missed trips on route B", fc="#fff1e8", ec=ORANGE, fs=9.6)
    box(ax, 0.0, 0.10, 0.48, 0.38, "GATE\n7,665 day runs\nbalance residual 0.0", fs=9.0)
    box(ax, 0.52, 0.10, 0.48, 0.38, "SCOPE\ndeterministic 3-year\nsynthetic adaptation", fs=9.0)
    fig.text(0.04, 0.025, "GNN Research Study 30 - coupled transit-energy co-simulation; no citywide, deployment or physical-district claim.",
             fontsize=8.5, color=GREY)
    fig.savefig(FIG / "cover.png", dpi=150, facecolor="white"); plt.close(fig)


def design(a, p):
    fig, ax = plt.subplots(figsize=(12.0, 6.8), facecolor="white"); ax.axis("off")
    ax.text(0.0, 1.05, "Design at a glance", transform=ax.transAxes, fontsize=20, weight="bold", color=INK)
    box(ax, 0.02, 0.56, 0.29, 0.32,
        "PINNED INPUTS\nCityLearn v3.8.4 two buildings\nStudy 09 routes, buses, seats\n3 held-out years\ncommon weather/travel shocks", fs=9.2)
    box(ax, 0.36, 0.56, 0.29, 0.32,
        "SHARED CONTRACT\nhour 0..23; kWh, kW, seats\nheadroom + charging messages\ninteger delay 0/2/4 h\nlink removal; equal bounds", fs=9.2)
    box(ax, 0.70, 0.56, 0.28, 0.32,
        "SEVEN VARIANTS\nseparate-no-links\nrouted delay 0/2/4\none-way link removals\ncentralized full info", fs=9.2)
    arrow(ax, (0.315, 0.72), (0.355, 0.72)); arrow(ax, (0.655, 0.72), (0.695, 0.72))
    box(ax, 0.02, 0.18, 0.46, 0.28,
        "GATES\n7,665 day runs; error 0.0\ncharger cap 3 of 3\ntimestamps satisfy delay rule", fs=9.7)
    box(ax, 0.52, 0.18, 0.46, 0.28,
        "OUTCOMES\nmissed trips; peak kW; cost EUR\nwaiting person-hours\nroute-level distribution\nlink and delay contrasts", fs=9.7)
    fig.text(0.02, 0.04, "Energy: 220 kWh / 115 kW battery, feeder 120 kW. Depot: 6 buses, 3 chargers at 45 kW. "
             "Clock: 24 hours/day, 365 days/year over three held-out years.", fontsize=9, color=GREY)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.savefig(FIG / "design.png", dpi=150, facecolor="white"); plt.close(fig)


def results(a):
    fig, axes = plt.subplots(1, 3, figsize=(13.0, 5.8), facecolor="white")
    for ax, get, title, unit in [
        (axes[0], lambda v: missed(a, v), "Total missed trips", "trips over 1,095 days"),
        (axes[1], lambda v: peak(a, v), "Mean peak demand", "kW"),
        (axes[2], lambda v: cost(a, v), "Mean energy cost", "EUR/day"),
    ]:
        clean(ax)
        vals = [get(v) for v in MAIN]
        bars = ax.bar(range(len(MAIN)), vals, color=COLORS, width=0.64)
        ax.set_xticks(range(len(MAIN)), SHORT, rotation=35, ha="right")
        ax.set_title(title, color=INK, fontsize=11, loc="left")
        ax.set_ylabel(unit, color=INK)
        if "missed" in unit:
            ax.set_yscale("log")
        ax.set_ylim(min(vals) * 0.75 if "trips" in unit else min(vals) * 0.88, max(vals) * 1.18)
        for bar, v in zip(bars, vals):
            label = f"{v:,.0f}" if v >= 100 else f"{v:.2f}" if v < 10 else f"{v:.1f}"
            if "EUR" in unit:
                label = f"{v:.1f}"
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() * (1.04 if "trips" in unit else 1.007),
                    label, ha="center", fontsize=7.5, color=INK)
    fig.suptitle("Coupled-city variants: service versus peak and cost", color=INK, fontsize=13, x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.94)); fig.savefig(FIG / "results.png", dpi=150, facecolor="white"); plt.close(fig)


def delay(a):
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.8), facecolor="white")
    ax = axes[0]; clean(ax)
    delays = [0, 2, 4]
    vals = [missed(a, f"routed-both-delay{d}") for d in delays]
    ax.plot(delays, vals, marker="o", lw=2.2, color=TEAL, ms=7, label="routed both links")
    ax.axhline(missed(a, "separate-no-links"), color=GREY, ls="--", lw=1.3, label="separate")
    ax.axhline(missed(a, "centralized-full-info"), color=ORANGE, ls=":", lw=1.5, label="centralized")
    for x, v in zip(delays, vals):
        ax.annotate(f"{v:,}", (x, v), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=8.5, color=TEAL)
    ax.set_yscale("log")
    ax.set_xticks(delays)
    ax.set_xlabel("Message delay (hours)", color=INK)
    ax.set_ylabel("Total missed trips (log scale)", color=INK)
    ax.set_title("Delay is non-monotonic in this fixture", color=INK, fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=8, loc="center right")
    ax = axes[1]; clean(ax)
    names = ["separate", "routed\ndelay 0", "energy->\ntransit only", "transit->\nenergy only", "central"]
    keys = ["separate-no-links", "routed-both-delay0", "routed-energy-to-transit-only", "routed-transit-to-energy-only", "centralized-full-info"]
    vals = [missed(a, k) for k in keys]
    bars = ax.bar(names, vals, color=[GREY, TEAL, TEAL, GREY, ORANGE], width=0.58)
    ax.set_ylabel("Total missed trips", color=INK)
    ax.set_title("Link removal identifies the service signal", color=INK, fontsize=11, loc="left")
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 70, f"{v:,}", ha="center", fontsize=8, color=INK)
    ax.set_ylim(0, 4050)
    fig.tight_layout(); fig.savefig(FIG / "delay.png", dpi=150, facecolor="white"); plt.close(fig)


def checks(a):
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 6.2), facecolor="white")
    ax = axes[0]; clean(ax)
    vals_b = [a["variants"][v]["totals"]["missed_trips_B"] for v in MAIN]
    vals_a = [a["variants"][v]["totals"]["missed_trips_A"] for v in MAIN]
    x = range(len(MAIN))
    b1 = ax.bar([i - 0.18 for i in x], vals_a, width=0.34, color=GREY, label="route A")
    b2 = ax.bar([i + 0.18 for i in x], vals_b, width=0.34, color=ORANGE, label="route B")
    for i, v in enumerate(vals_b):
        ax.text(i + 0.18, v + 60, f"{v:,}", ha="center", fontsize=7.5, color=INK)
    ax.set_xticks(list(x), SHORT, rotation=35, ha="right")
    ax.set_ylabel("Total missed trips over 1,095 days", color=INK)
    ax.set_title("All missed trips occur on route B", color=INK, fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    ax = axes[1]; ax.axis("off")
    g = a["gate_checks"]
    rows = [
        ("Day runs", f"{g['day_runs']} / {g['expected_day_runs']}"),
        ("Energy balance closes", str(g["all_energy_balances_ok"])),
        ("Max residual", f"{g['max_energy_balance_error']:.1f}"),
        ("Charger cap respected", str(g["charger_cap_respected"])),
        ("Max chargers used", f"{g['max_chargers_used']} of 3"),
        ("Held-out years", "1, 2, 3"),
    ]
    ax.text(0.0, 1.02, "Gate checks", transform=ax.transAxes, fontsize=12, weight="bold", color=INK)
    for i, (k, v) in enumerate(rows):
        y = 0.86 - i * 0.14
        ax.text(0.02, y, k, transform=ax.transAxes, fontsize=9.5, color=GREY)
        ax.text(0.98, y, v, transform=ax.transAxes, fontsize=9.5, color=TEAL, weight="bold", ha="right")
    fig.tight_layout(); fig.savefig(FIG / "checks.png", dpi=150, facecolor="white"); plt.close(fig)


def registry():
    entries = [
        ("design.png", "fig:design", "Design at a glance: seven coupled-city variants share an hourly clock, pinned CityLearn two-building energy profile, Study 09-derived two-route electric bus depot, common travel and weather shocks and feasible bounds; central uses current state while routed variants use timestamped headroom and charging messages."),
        ("results.png", "fig:results", "Variant comparison over 1,095 service days per variant: mean peak demand, mean energy cost, total missed trips and route B waiting minutes per passenger for separate, routed delay 0/2/4, link-removal and centralized variants."),
        ("delay.png", "fig:delay", "Delay and link-removal stress on the shared message contract: routed variants with 0, 2 and 4 hour delay and one-way link removal; removing transit-to-energy leaves service identical to separate, while removing energy-to-transit preserves routed delay-0 service and shifts cost."),
        ("checks.png", "fig:checks", "Gate checks and route-level distribution: all 7,665 day runs close energy balance, charger use stays within three chargers, message timestamps satisfy the delay rule, and all missed trips occur on route B."),
    ]
    records = [{"filename": f, "caption": c, "label": l, "metadata": {"alt_text": c}, "generated_by": "scripts/illustrate.py"}
               for f, l, c in entries]
    FIG.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    (FIG / "figure_registry.json").write_text(json.dumps({"schema_version": "template-infrastructure-figure-registry-v1", "figures": records}, indent=2) + "\n", encoding="utf-8")
    for path in FIG.iterdir():
        if path.suffix in {".png", ".json"}:
            shutil.copyfile(path, OUT / path.name)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    ev = load(); a, p = ev["analysis.json"], ev["protocol.json"]
    cover(a); design(a, p); results(a); delay(a); checks(a); registry()


if __name__ == "__main__":
    main()
