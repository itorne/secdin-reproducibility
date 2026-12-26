"""Análise completa — célula seriada."""
import numpy as np
from scipy import stats
from secdin_serial import run_serial, ORDER
from secdin_sim import MACHINES

CELL_OUT = ORDER[-1]  # M3 = saída da célula

def cell(o, sc, key='E'):
    return sum(o[m][sc][key] for m in ORDER)

print("="*76)
print("TABELA 4 (SERIADA) — desempenho por ativo, ocioso 120 s, 30 réplicas")
print("="*76)
o, pcs = run_serial(120)
out = pcs[CELL_OUT].mean()  # peças acabadas pela célula
print(f"{'Ativo':<16}{'Peças':>6}{'E_A':>9}{'E_B':>9}{'E_C':>9}{'Red_B':>8}{'Red_C':>8}")
for m in ORDER:
    EA, EB, EC = (o[m][s]['E'].mean() for s in 'ABC')
    print(f"{m.split(' - ')[0]:<16}{pcs[m].mean():>6.0f}{EA:>9.2f}{EB:>9.2f}{EC:>9.2f}"
          f"{100*(EA-EB)/EA:>7.2f}%{100*(EA-EC)/EA:>7.2f}%")
cA, cB, cC = (cell(o, s).mean() for s in 'ABC')
print(f"{'Célula (total)':<16}{out:>6.0f}{cA:>9.2f}{cB:>9.2f}{cC:>9.2f}"
      f"{100*(cA-cB)/cA:>7.2f}%{100*(cA-cC)/cA:>7.2f}%")
print(f"\nThroughput coerente: M1={pcs['M1 - Corte'].mean():.0f} >= "
      f"M2={pcs['M2 - Solda'].mean():.0f} >= M3={pcs[CELL_OUT].mean():.0f} (saída da célula)")
print(f"SEC da célula (kWh/peça acabada): A={cA/out:.3f}  B={cB/out:.3f}  C={cC/out:.3f}")

print("\n" + "="*76)
print("TABELA B vs C (SERIADA) — valor do indicador")
print("="*76)
cmB = sum(o[m]['B']['comut'].mean() for m in ORDER)
cmC = sum(o[m]['C']['comut'].mean() for m in ORDER)
print(f"{'Cenário':<26}{'Consumo':>10}{'Comut/turno':>13}{'kWh/comut':>12}")
print(f"{'B — timer fixo (30 s)':<26}{cB:>10.2f}{cmB:>13.0f}{(cA-cB)/cmB:>12.4f}")
print(f"{'C — guiado pelo indicador':<26}{cC:>10.2f}{cmC:>13.0f}{(cA-cC)/cmC:>12.4f}")
print(f"Redução de comutações B->C: {100*(cmB-cmC)/cmB:.1f}%")

print("\n" + "="*76)
print("TESTE t PAREADO (SERIADA) — consumo da célula, 30 réplicas")
print("="*76)
EA, EB, EC = cell(o, 'A'), cell(o, 'B'), cell(o, 'C')
def paired(x, y, la, lb):
    t, p = stats.ttest_rel(x, y); d = x - y
    ci = stats.t.interval(0.95, len(d)-1, loc=d.mean(), scale=stats.sem(d))
    print(f"  {la} vs {lb}: Δ={d.mean():+.2f}±{d.std(ddof=1):.2f} kWh | "
          f"t({len(d)-1})={t:.2f}, p={p:.2e} | IC95%=[{ci[0]:.2f}, {ci[1]:.2f}]")
paired(EA, EB, 'A', 'B'); paired(EA, EC, 'A', 'C'); paired(EB, EC, 'B', 'C')
print(f"  Médias: A={EA.mean():.2f}±{EA.std(ddof=1):.2f}  "
      f"B={EB.mean():.2f}±{EB.std(ddof=1):.2f}  C={EC.mean():.2f}±{EC.std(ddof=1):.2f}")

print("\n" + "="*76)
print("TABELA 5 (SERIADA) — sensibilidade ao tempo ocioso de suprimento (A vs B)")
print("="*76)
TARIFA, FEMIS = 0.89, 0.0385
print(f"{'Ocioso(s)':>10}{'Red%':>8}{'kWh/turno':>11}{'R$/turno':>10}{'kgCO2':>8}")
for im in (30, 60, 120, 300, 600):
    oo, _ = run_serial(im, scenarios=('A', 'B'))
    A_ = cell(oo, 'A').mean(); B_ = cell(oo, 'B').mean(); eco = A_ - B_
    print(f"{im:>10}{100*eco/A_:>7.2f}%{eco:>11.2f}{eco*TARIFA:>10.2f}{eco*FEMIS:>8.2f}")

print("\n" + "="*76)
print("NOVA — SENSIBILIDADE AO LIMIAR DE COMUTAÇÃO (Cenário B, ocioso 120 s)")
print("="*76)
print(f"{'Limiar(s)':>10}{'Red%':>8}{'kWh/turno':>11}{'Comut/turno':>13}{'kWh/comut':>11}")
for thr in (5, 15, 30, 60, 120):
    oo, _ = run_serial(120, scenarios=('A', 'B'), eco_threshold=thr)
    A_ = cell(oo, 'A').mean(); B_ = cell(oo, 'B').mean(); eco = A_ - B_
    cm = sum(oo[m]['B']['comut'].mean() for m in ORDER)
    print(f"{thr:>10}{100*eco/A_:>7.2f}%{eco:>11.2f}{cm:>13.0f}{eco/cm:>11.4f}")
