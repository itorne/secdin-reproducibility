"""
Final figures for the SECdin paper (English labels, conference numbering).

Generates:
  fig2a_power_A_vs_B.png        Figure 2a — Scenarios A and B on a single axis,
                                shaded area = eliminated idle waste.
  fig2b_eliminated_power.png    Figure 2b — eliminated electrical power (A - B).
  fig3_switchings_BvsC.png      Figure 3  — switchings to Eco per shift, B vs C.
  fig4a_sensitivity_idle.png    Figure 4a — sensitivity to mean idle supply time.
  fig4b_threshold_per_machine.png  Figure 4b — per-machine switching threshold.

Run from the folder containing secdin_sim.py and secdin_serial.py:
    python figures_final.py
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from secdin_serial import serial_timelines, power_series, run_serial, ORDER
from secdin_sim import MACHINES, SHIFT, E_BUDGET, TAU_MIN, TAU_MAX

plt.rcParams.update({
    'font.family': 'serif', 'font.size': 10, 'axes.linewidth': 0.8,
    'axes.grid': True, 'grid.alpha': 0.3, 'grid.linewidth': 0.5,
    'figure.dpi': 150, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
})

NAVY = '#1f3a5f'
RED = '#c0392b'
GRAY = '#95a5a6'
ORANGE = '#d68910'
GREEN = '#1e8449'
ECO_B = 30                      # Scenario B fixed threshold (s)
SEED = 7                        # representative replication for the time series
IDLES = [30, 60, 120, 300, 600]
ENG_NAME = {'M1 - Corte': 'M1', 'M2 - Solda': 'M2', 'M3 - Acabamento': 'M3'}


def aggregate(seed, scenario):
    """Aggregate cell power (1 Hz) over the whole shift for a given scenario."""
    tl = serial_timelines(120, seed)
    total = np.zeros(SHIFT)
    for m in ORDER:
        total += power_series(tl[m], MACHINES[m], scenario, ECO_B)
    return total


t_min = np.arange(SHIFT) / 60.0
win = (t_min >= 60) & (t_min <= 120)          # representative 60-min excerpt
A = aggregate(SEED, 'A')
B = aggregate(SEED, 'B')

# ---------------------------------------------------------------- Figure 2a
# Scenarios A and B merged on one axis; the gap between them is the waste
# eliminated by Eco switching.
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.fill_between(t_min[win], B[win], A[win], step='pre',
                color=GRAY, alpha=0.45, lw=0, label='Eliminated waste')
ax.step(t_min[win], A[win], where='pre', color=RED, lw=1.0,
        label='Scenario A — passive (standby)')
ax.step(t_min[win], B[win], where='pre', color=NAVY, lw=1.0, ls='--',
        label='Scenario B — Eco switching')
ax.set_xlabel('Operating time (minutes)')
ax.set_ylabel('Aggregate active power (kW)')
ax.set_xlim(60, 120)
ax.set_ylim(0, 52)
ax.xaxis.set_major_locator(MultipleLocator(10))
ax.legend(fontsize=8, loc='upper right', framealpha=0.92)
fig.savefig('fig2a_power_A_vs_B.png')
plt.close(fig)

# ---------------------------------------------------------------- Figure 2b
eliminated = np.clip(A - B, 0, None)
fig, ax = plt.subplots(figsize=(7, 3.4))
ax.fill_between(t_min[win], eliminated[win], step='pre',
                color=GRAY, alpha=0.6, lw=0)
ax.set_xlabel('Operating time (minutes)')
ax.set_ylabel('Eliminated power (kW)')
ax.set_xlim(60, 120)
ax.set_ylim(0, 15)
ax.xaxis.set_major_locator(MultipleLocator(10))
fig.savefig('fig2b_eliminated_power.png')
plt.close(fig)

# ---------------------------------------------------------------- Figure 3
sw_B, sw_C = [], []
for idle in IDLES:
    out, _ = run_serial(idle, scenarios=('A', 'B', 'C'))
    sw_B.append(sum(out[m]['B']['comut'].mean() for m in ORDER))
    sw_C.append(sum(out[m]['C']['comut'].mean() for m in ORDER))

fig, ax = plt.subplots(figsize=(7, 3.6))
x = np.arange(len(IDLES))
bw = 0.36
ax.bar(x - bw / 2, sw_B, bw, color=GRAY, label='B — fixed timer (30 s)')
ax.bar(x + bw / 2, sw_C, bw, color=NAVY, label='C — indicator-guided')
for k, (b_, c_) in enumerate(zip(sw_B, sw_C)):
    ax.text(k + bw / 2, c_ + 6, f'\u2212{100 * (b_ - c_) / b_:.0f}%',
            ha='center', fontsize=8, color=GREEN)
ax.set_xticks(x)
ax.set_xticklabels(IDLES)
ax.set_xlabel('Mean idle supply time (s)')
ax.set_ylabel('Switchings to Eco per shift')
ax.legend(fontsize=9)
fig.savefig('fig3_switchings_BvsC.png')
plt.close(fig)

# ---------------------------------------------------------------- Figure 4a
reduction, saving = [], []
for idle in IDLES:
    out, _ = run_serial(idle, scenarios=('A', 'B'))
    EA = sum(out[m]['A']['E'].mean() for m in ORDER)
    EB = sum(out[m]['B']['E'].mean() for m in ORDER)
    reduction.append(100 * (EA - EB) / EA)
    saving.append(EA - EB)

fig, ax1 = plt.subplots(figsize=(6.6, 3.6))
ax2 = ax1.twinx()
l1, = ax1.plot(IDLES, reduction, '-o', color=NAVY, lw=1.6,
               label='Consumption reduction (%)')
l2, = ax2.plot(IDLES, saving, '--s', color=ORANGE, lw=1.6,
               label='Saving (kWh/shift)')
ax1.set_xlabel('Mean idle supply time (s)')
ax1.set_ylabel('Consumption reduction (%)', color=NAVY)
ax2.set_ylabel('Saving (kWh/shift)', color=ORANGE)
ax2.grid(False)
ax1.legend(handles=[l1, l2], loc='upper left', fontsize=9, framealpha=0.92)
fig.savefig('fig4a_sensitivity_idle.png')
plt.close(fig)

# ---------------------------------------------------------------- Figure 4b
# Per-machine threshold. The standby differential is shown in the x-axis
# labels (NOT inside the bars, where it was unreadable).
waste = [MACHINES[m]['Pstd'] - MACHINES[m]['Peco'] for m in ORDER]
thr_C = [float(np.clip(E_BUDGET * 3600 / w, TAU_MIN, TAU_MAX)) for w in waste]
xlabels = [f'{ENG_NAME[m]}\n(\u0394P = {w:.1f} kW)' for m, w in zip(ORDER, waste)]

fig, ax = plt.subplots(figsize=(6.4, 3.6))
x = np.arange(len(ORDER))
bw = 0.36
ax.bar(x - bw / 2, [ECO_B] * len(ORDER), bw, color=GRAY,
       label='B — uniform fixed timer (30 s)')
ax.bar(x + bw / 2, thr_C, bw, color=NAVY,
       label='C — indicator-guided threshold')
for xi, tv in zip(x, thr_C):
    ax.text(xi + bw / 2, tv + 2.5, f'{tv:.0f} s', ha='center', fontsize=9)
ax.set_xticks(x)
ax.set_xticklabels(xlabels)
ax.set_ylabel('Switching threshold (s)')
ax.set_ylim(0, 138)
ax.legend(fontsize=8.5, loc='upper left', framealpha=0.92)
fig.savefig('fig4b_threshold_per_machine.png')
plt.close(fig)

print('Final figures generated (English, conference numbering):')
for f in ['fig2a_power_A_vs_B.png', 'fig2b_eliminated_power.png',
          'fig3_switchings_BvsC.png', 'fig4a_sensitivity_idle.png',
          'fig4b_threshold_per_machine.png']:
    print(' ', f)
print('Thresholds (Scenario C):', {ENG_NAME[m]: round(t) for m, t in zip(ORDER, thr_C)})
