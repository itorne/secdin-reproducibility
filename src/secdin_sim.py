"""
Simulador de Eventos Discretos — célula de manufatura (SECdin)
Reconstruído a partir dos parâmetros do artigo (Tabelas 2 e 3).

Cenários:
  A — Baseline: standby durante toda a ociosidade (sem Eco).
  B — Timer fixo: comuta para Eco após 30 s de inatividade (regra cega, uniforme).
  C — Guiado pelo indicador: o controlador estima, em tempo real, a potência de
      standby de CADA máquina a partir da decomposição do SECdin (sub-indicador
      SEC_std) e ajusta o limiar de comutação de modo que a energia recuperável
      acumulada em standby atinja um orçamento de ciclo térmico fixo.
      => limiar_i = E_budget*3600 / (Phat_std_i - Peco), com Phat_std estimado
         online pelo indicador. Sem a decomposição do SECdin, o controlador não
         tem essa estimativa por máquina e recai no timer uniforme (= Cenário B).
"""
import numpy as np
from scipy import stats

SHIFT = 28800           # s (turno de 8 h)
ECO_THRESHOLD_B = 30    # s (limiar fixo do Cenário B)
TAU_MIN, TAU_MAX = 5.0, 120.0   # limites do limiar adaptativo (Cenário C)
# Orçamento de energia por ciclo térmico, ancorado em 40 s para M1 (ΔP=4.5 kW).
# Prioriza a redução de ciclos térmicos: -29% de comutações ao custo de +1,76%
# de energia frente ao timer fixo, no modelo seriado.
E_BUDGET = 4.5 * 40 / 3600     # kWh  (= 0.0500)

MACHINES = {
    'M1 - Corte':       dict(Pop=15.0, Pstd=5.0, Peco=0.5, cycle=120),
    'M2 - Solda':       dict(Pop=22.0, Pstd=8.0, Peco=0.5, cycle=180),
    'M3 - Acabamento':  dict(Pop=10.0, Pstd=2.0, Peco=0.5, cycle=90),
}

def generate_timeline(p, idle_mean, seed):
    """Gera a sequência de demanda (proc/idle) — independente do cenário (pareado)."""
    rng = np.random.default_rng(seed)
    events, t, pieces = [], 0, 0
    while t < SHIFT:
        proc = min(p['cycle'], SHIFT - t)
        events.append(('proc', proc))
        if proc == p['cycle']:
            pieces += 1
        t += proc
        if t >= SHIFT:
            break
        idle = min(rng.exponential(idle_mean), SHIFT - t)
        events.append(('idle', idle))
        t += idle
    return events, pieces

def evaluate(events, p, scenario):
    Pop, Pstd, Peco = p['Pop'], p['Pstd'], p['Peco']
    E_op = E_std = E_eco = 0.0
    std_time = 0.0           # tempo total em standby (para estimar Phat_std)
    comut = 0
    for kind, dur in events:
        if kind == 'proc':
            E_op += Pop * dur / 3600
            continue
        # ---- fase ociosa ----
        if scenario == 'A':
            thr = np.inf
        elif scenario == 'B':
            thr = ECO_THRESHOLD_B
        else:  # C — limiar adaptativo guiado pelo indicador
            if std_time > 0:
                Phat_std = (E_std * 3600) / std_time          # kW, estimado online
                denom = max(Phat_std - Peco, 0.1)
                thr = np.clip(E_BUDGET * 3600 / denom, TAU_MIN, TAU_MAX)
            else:
                thr = ECO_THRESHOLD_B                          # warmup 1ª ociosidade
        std_dur = min(dur, thr)
        eco_dur = max(0.0, dur - thr)
        E_std += Pstd * std_dur / 3600
        E_eco += Peco * eco_dur / 3600
        std_time += std_dur
        if eco_dur > 0:
            comut += 1
    E = E_op + E_std + E_eco
    return dict(E=E, E_op=E_op, E_std=E_std, E_eco=E_eco, comut=comut)

def run(idle_mean=120, seeds=range(1, 31), scenarios=('A', 'B', 'C')):
    """Retorna, por máquina e por cenário, arrays (n_seeds,) de E e comutações,
    além de peças (idênticas entre cenários)."""
    out = {m: {s: dict(E=[], comut=[], E_std=[]) for s in scenarios} for m in MACHINES}
    pieces = {m: [] for m in MACHINES}
    for seed in seeds:
        for mi, (m, p) in enumerate(MACHINES.items()):
            ev, pc = generate_timeline(p, idle_mean, seed * 10 + mi)
            pieces[m].append(pc)
            for s in scenarios:
                r = evaluate(ev, p, s)
                out[m][s]['E'].append(r['E'])
                out[m][s]['comut'].append(r['comut'])
                out[m][s]['E_std'].append(r['E_std'])
    # converte para arrays
    for m in MACHINES:
        for s in scenarios:
            for k in out[m][s]:
                out[m][s][k] = np.array(out[m][s][k])
        pieces[m] = np.array(pieces[m])
    return out, pieces

