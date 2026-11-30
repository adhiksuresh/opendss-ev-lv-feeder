# EV charging impact on a low-voltage feeder (OpenDSS)

How much uncontrolled evening EV charging can a small residential LV feeder take before the transformer overloads or customer voltage falls below the supply limit?

This repository models a five-house LV feeder in OpenDSS and runs a 24-hour time series for four EV adoption levels (0%, 20%, 60%, 100%).

## Network

```
Source 11 kV --[50 kVA, 11/0.4 kV]--> Bus0 -- House1 -- House2 -- House3 -- House4 -- House5
                                            (40 m of LV cable between each point)
```

- Household demand: 3 kW peak at 0.95 power factor, evening-peaking daily profile.
- EV chargers: 7 kW at unity power factor, uncontrolled charging from 18:00 to 22:00.
- House5 is the far end of the feeder, where voltage drop is worst.

## Results

| Scenario | Peak transformer loading | Lowest voltage at House5 | Daily losses |
|---|---|---|---|
| 0 EVs (0%) | 32% | 0.977 pu | 1.7 kWh |
| 1 EV (20%) | 46% | 0.972 pu | 2.4 kWh |
| 3 EVs (60%) | 76% | 0.955 pu | 5.4 kWh |
| 5 EVs (100%) | **104% (overloaded)** | **0.930 pu (below limit)** | 11.2 kWh |

Limits used: transformer rating 50 kVA; Australian LV supply range 230 V +10% / −6%, so 0.94 pu minimum.

```mermaid
xychart-beta
    title "Transformer loading (%) over the day"
    x-axis [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23]
    y-axis "Loading (%)" 0 --> 110
    line [8, 6, 6, 6, 6, 10, 14, 16, 13, 11, 11, 13, 14, 13, 13, 14, 18, 24, 31, 32, 29, 22, 16, 11]
    line [8, 6, 6, 6, 6, 10, 14, 16, 13, 11, 11, 13, 14, 13, 13, 14, 18, 24, 44, 46, 43, 36, 16, 11]
    line [8, 6, 6, 6, 6, 10, 14, 16, 13, 11, 11, 13, 14, 13, 13, 14, 18, 24, 74, 75, 72, 65, 16, 11]
    line [8, 6, 6, 6, 6, 10, 14, 16, 13, 11, 11, 13, 14, 13, 13, 14, 18, 24, 103, 104, 101, 95, 16, 11]
```
Lines from bottom to top: 0, 1, 3 and 5 EVs. Running `run_scenarios.py` also saves `results/daily_profiles.png` with loading and voltage plots.

**Finding.** The feeder handles up to about 60% EV adoption. At 100% with uncontrolled evening charging, both limits are broken during 18:00–21:00: the transformer runs above its rating and the feeder end drops below 0.94 pu. Losses grow much faster than load (about 6.6 times the base case for roughly 3 times the peak demand), because they scale with current squared. Shifting part of the charging out of the evening peak would avoid both violations without new hardware.

## Run it

```bash
pip install -r requirements.txt
python run_scenarios.py
```

Outputs in `results/`: `summary.csv`, one hourly CSV per scenario, and `daily_profiles.png` (the figure is created when you run the script).

## Files

| File | Purpose |
|---|---|
| `feeder.dss` | OpenDSS network: source, transformer, cables, load shapes, house and EV loads |
| `run_scenarios.py` | Runs each scenario as a 24-hour daily simulation, checks convergence, applies the limits, saves results |
| `results/` | Outputs from the run above |

## Limitations

- Load and EV profiles are synthetic and illustrative, not measured.
- Houses are modelled as balanced three-phase loads. Real houses are single-phase, so phase unbalance would make the voltage results worse.
- Hourly resolution hides short peaks; the source is held at 1.0 pu with no tap changer.

Natural next steps: single-phase connections, measured smart-meter profiles, and a managed-charging scenario.

## Notes

Model and scripts by Adhik S. The original version was a single OpenDSS script; it was restructured into this repository, with fixes to scenario exports and peak-hour handling, with help from an AI coding assistant.

## License

MIT
