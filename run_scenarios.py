"""Run the four EV adoption scenarios on feeder.dss and save the results.

Usage:  pip install -r requirements.txt
        python run_scenarios.py
Outputs go to results/.
"""
from pathlib import Path
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import opendssdirect as dss

HERE = Path(__file__).parent
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)

XFMR_KVA = 50.0
V_MIN_PU = 0.94   # Australian LV supply: 230 V +10% / -6%
V_MAX_PU = 1.10

SCENARIOS = {
    "0 EVs (0%)": [],
    "1 EV (20%)": ["EV1"],
    "3 EVs (60%)": ["EV1", "EV2", "EV3"],
    "5 EVs (100%)": ["EV1", "EV2", "EV3", "EV4", "EV5"],
}


def element_kva(name):
    dss.Circuit.SetActiveElement(name)
    p = dss.CktElement.Powers()
    n = dss.CktElement.NumPhases()
    return abs(complex(sum(p[0:2 * n:2]), sum(p[1:2 * n:2])))


def min_pu(bus):
    dss.Circuit.SetActiveBus(bus)
    return min(dss.Bus.puVmagAngle()[0::2])


def run(evs):
    dss.Text.Command(f"redirect {HERE / 'feeder.dss'}")
    for ev in evs:
        dss.Text.Command(f"edit Load.{ev} enabled=yes")
    dss.Text.Command("set mode=daily stepsize=1h number=1")
    rows = []
    for hour in range(24):
        dss.Solution.Solve()
        if not dss.Solution.Converged():
            raise RuntimeError(f"Power flow did not converge at hour {hour}")
        rows.append({
            "hour": hour,
            "xfmr_kva": round(element_kva("Transformer.DistXFMR"), 2),
            "house5_v_pu": round(min_pu("House5"), 4),
            "losses_kw": round(dss.Circuit.Losses()[0] / 1000, 3),
        })
    return rows


def main():
    summary, profiles = [], {}
    for label, evs in SCENARIOS.items():
        rows = run(evs)
        profiles[label] = rows
        with open(OUT / f"hourly_{len(evs)}ev.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        peak = max(rows, key=lambda r: r["xfmr_kva"])
        low = min(rows, key=lambda r: r["house5_v_pu"])
        summary.append({
            "scenario": label,
            "peak_xfmr_kva": round(peak["xfmr_kva"], 1),
            "peak_xfmr_loading_pct": round(100 * peak["xfmr_kva"] / XFMR_KVA, 1),
            "peak_hour": f"{peak['hour']:02d}:00-{peak['hour'] + 1:02d}:00",
            "min_house5_v_pu": round(low["house5_v_pu"], 3),
            "xfmr_overloaded": peak["xfmr_kva"] > XFMR_KVA,
            "voltage_below_limit": low["house5_v_pu"] < V_MIN_PU,
            "daily_losses_kwh": round(sum(r["losses_kw"] for r in rows), 2),
        })

    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=summary[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(summary)

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4))
    hours = list(range(24))
    for label, rows in profiles.items():
        a1.plot(hours, [100 * r["xfmr_kva"] / XFMR_KVA for r in rows], label=label)
        a2.plot(hours, [r["house5_v_pu"] for r in rows], label=label)
    a1.axhline(100, color="k", ls="--", lw=1)
    a1.set(xlabel="Hour of day", ylabel="Transformer loading (%)", title="Transformer loading")
    a2.axhline(V_MIN_PU, color="k", ls="--", lw=1)
    a2.set(xlabel="Hour of day", ylabel="Voltage (pu)", title="Voltage at House5 (feeder end)")
    a1.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "daily_profiles.png", dpi=150)

    for s in summary:
        print(s)


if __name__ == "__main__":
    main()
