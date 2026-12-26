# SECdin — Code and Data for the Dynamic Specific Energy Consumption Indicator

Reproducibility package for the paper *"Analysis of Energy Efficiency Indicators in the Context of Industry 4.0: A Dynamic, State-Decomposed IoT Indicator"*, presented at the 1st International Online Conference on Technologies (IOCTe2026).

The package reproduces **every number and figure** reported in the paper from fixed random seeds. No step requires data that is not in this repository.

---

## What the paper proposes

Industrial energy management relies on aggregate, retrospective metrics — monthly Specific Energy Consumption (SEC), ISO 50001 EnPIs, energy-augmented OEE — that report one ratio per period and never attribute energy to the machine state that produced it. The **Dynamic Specific Energy Consumption (SEC<sub>din</sub>)** decomposes each asset's consumption into three state-indexed terms:

$$\mathrm{SEC}_{din}(t) = \mathrm{SEC}_{op}(t) + \mathrm{SEC}_{std}(t) + \mathrm{SEC}_{eco}(t)$$

The standby term yields a per-machine estimate of recoverable standby power, which parameterises the low-power switching threshold. This is what Scenario C below tests: whether information available *only* from the state decomposition translates into operational gain.

---

## Repository layout

```
src/        simulation engine, analysis and figure generation
data/       input parameters, raw per-replication results, full text output
figures/    figures as published in the paper
```

### Source files (in dependency order)

| File | Role |
|---|---|
| `src/secdin_sim.py` | Constants (shift length, thermal-cycle budget, threshold bounds) and the machine parameter table. Everything else imports from here. |
| `src/secdin_serial.py` | Discrete-event engine for the serial cell (M1 → M2 → M3). Produces the production line, per-scenario energy and the 1 Hz power series. |
| `src/analysis_serial.py` | Generates every table and statistical test in the paper. |
| `src/figures_final.py` | Generates every figure in the paper. |
| `src/export_dados.py` | Re-exports the CSV files in `data/` (optional; they are already included). |

### Data files

| File | Contents |
|---|---|
| `data/dados_parametros_maquinas.csv` | Input parameters: operation, standby and Eco power plus cycle time per machine (Table 2 of the paper). |
| `data/dados_consumo_por_replica.csv` | Raw output: cell consumption (kWh) across the 30 replications for the three scenarios. This is the basis of the paired *t*-tests. |
| `data/dados_por_maquina.csv` | Mean consumption and mean switchings per machine and scenario. |
| `data/resultados_completos.txt` | Complete text output of the analysis. |

---

## Reproducing the results

Requires Python 3.10+.

```bash
pip install -r requirements.txt
cd src
python3 analysis_serial.py    # all tables and statistical tests
python3 figures_final.py      # all figures
```

`analysis_serial.py` prints the values that appear in Tables 3–5 of the paper and the paired *t*-tests. Expected output for the reference case (mean idle supply time 120 s, 30 replications):

| Scenario | Consumption (kWh) | Switchings/shift | kWh per switching |
|---|---|---|---|
| A — baseline (standby throughout idleness) | 265.36 ± 6.25 | — | — |
| B — fixed 30 s timer | 232.51 ± 9.22 | 260 | 0.126 |
| C — SEC<sub>din</sub>-guided, per-machine threshold | 236.60 ± 9.38 | 184 | 0.156 |

Paired *t*-tests over the 30 replications: A→B Δ = +32.86 ± 2.99 kWh (*p* = 5.1 × 10⁻³²); A→C Δ = +28.76 ± 3.16 kWh (*p* = 1.1 × 10⁻²⁹); B→C Δ = −4.10 ± 0.18 kWh. Scenario C therefore matches B's saving to within 1.76 % while performing 29.2 % fewer switchings.

---

## Key parameters

- Shift: 28,800 s (8 h), acquisition at 1 Hz
- Replications: 30, seeds 1–30
- Scenario B: uniform 30 s threshold
- Scenario C: per-machine adaptive threshold, E<sub>cycle</sub> = 0.05 kWh → 40 s (M1), 24 s (M2), 120 s (M3)
- Reference case: mean idle supply time 120 s

## Nature of the data

The data are **entirely synthetic**, produced by simulation; there is no collection from a physical plant. Variability across replications comes from idle intervals drawn from an exponential distribution using NumPy's default generator with seeds 1–30, so any run reproduces the published numbers exactly.

The machine parameters reproduce metal-mechanic profiles, with state decomposition following ISO 14955-1 and the predominance of non-productive consumption documented in CNC turning measurements.

---

## Licence

- **Code** (`src/`): MIT Licence — see `LICENSE`.
- **Data and figures** (`data/`, `figures/`): Creative Commons Attribution 4.0 International (CC BY 4.0), matching the open-access licence of the paper.

## Citation

See `CITATION.cff`. Please cite both the paper and this deposit.

## Authors

- **Célio Neves de Oliveira** — [0009-0008-1965-6874](https://orcid.org/0009-0008-1965-6874)
- **Israel Gondres Torné** — [0000-0002-1267-1878](https://orcid.org/0000-0002-1267-1878)

Graduate Program in Electrical Engineering, Amazonas State University (UEA), Manaus, AM, Brazil

## Funding

Amazonas State Research Support Foundation (FAPEAM), Scientific Initiation Support Program (PAIC).
