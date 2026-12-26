"""Exporta os dados da simulação em CSV para material suplementar."""
import numpy as np, csv
from secdin_serial import run_serial, ORDER
from secdin_sim import MACHINES, SHIFT, E_BUDGET
 
# 1) Parâmetros das máquinas (Tabela 2)
with open('dados_parametros_maquinas.csv','w',newline='') as f:
    w = csv.writer(f)
    w.writerow(['Maquina','P_op_kW','P_std_kW','P_eco_kW','ciclo_s'])
    for m in ORDER:
        p = MACHINES[m]
        w.writerow([m, p['Pop'], p['Pstd'], p['Peco'], p['cycle']])
 
# 2) Resultados por réplica (consumo da célula nos 3 cenários, 30 sementes)
o, pcs = run_serial(120, seeds=range(1,31))
def cell(sc): return sum(o[m][sc]['E'] for m in ORDER)
EA, EB, EC = cell('A'), cell('B'), cell('C')
with open('dados_consumo_por_replica.csv','w',newline='') as f:
    w = csv.writer(f)
    w.writerow(['semente','E_A_kWh','E_B_kWh','E_C_kWh'])
    for i,seed in enumerate(range(1,31)):
        w.writerow([seed, f'{EA[i]:.4f}', f'{EB[i]:.4f}', f'{EC[i]:.4f}'])
 
# 3) Resultados por máquina e cenário (médias)
with open('dados_por_maquina.csv','w',newline='') as f:
    w = csv.writer(f)
    w.writerow(['Maquina','Cenario','E_media_kWh','Comutacoes_media','pecas'])
    for m in ORDER:
        for sc in 'ABC':
            w.writerow([m, sc, f"{o[m][sc]['E'].mean():.4f}",
                        f"{o[m][sc]['comut'].mean():.1f}",
                        round(pcs[m].mean())])
 
print("CSVs gerados:")
import os
for fn in ['dados_parametros_maquinas.csv','dados_consumo_por_replica.csv','dados_por_maquina.csv']:
    print(f"  {fn}")
    print("   ", open(fn).readline().strip())