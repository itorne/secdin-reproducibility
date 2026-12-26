"""
Motor de simulação — célula SERIADA M1 (Corte) -> M2 (Solda) -> M3 (Acabamento).
A peça só entra em M(i) quando sai de M(i-1). M1 é alimentada por suprimento
externo com ociosidade ~Exp(idle_mean). Cenários A (standby), B (timer fixo),
C (limiar guiado pelo SECdin). Limiar do Cenário B parametrizável (p/ sensibilidade).
"""
import numpy as np
from secdin_sim import MACHINES, SHIFT, E_BUDGET, TAU_MIN, TAU_MAX

ORDER = ['M1 - Corte', 'M2 - Solda', 'M3 - Acabamento']
ECO_DEFAULT = 30

def serial_timelines(idle_mean, seed):
    rng = np.random.default_rng(seed)
    p1 = MACHINES[ORDER[0]]
    t = 0.0
    finish_prev = []
    intervals = {ORDER[0]: []}
    # M1 — suprimento externo
    while True:
        t += rng.exponential(idle_mean)
        if t >= SHIFT:
            break
        end = t + p1['cycle']
        if end > SHIFT:
            break
        intervals[ORDER[0]].append((t, end)); finish_prev.append(end); t = end
    # M2, M3 — encadeadas
    for m in ORDER[1:]:
        cyc = MACHINES[m]['cycle']; free = 0.0; iv = []; fin = []
        for arr in finish_prev:
            start = max(arr, free); end = start + cyc
            if end > SHIFT:
                break
            iv.append((start, end)); fin.append(end); free = end
        intervals[m] = iv; finish_prev = fin
    return intervals

def evaluate(intervals, p, scenario, eco_threshold=ECO_DEFAULT):
    Pop, Pstd, Peco = p['Pop'], p['Pstd'], p['Peco']
    E_op = sum(e - s for s, e in intervals) * Pop / 3600
    E_std = E_eco = std_time = 0.0; comut = 0
    prev = 0.0; gaps = []
    for s, e in intervals:
        gaps.append(s - prev); prev = e
    gaps.append(SHIFT - prev)
    for g in gaps:
        if g <= 0:
            continue
        if scenario == 'A':
            thr = np.inf
        elif scenario == 'B':
            thr = eco_threshold
        else:
            if std_time > 0:
                Phat = (E_std * 3600) / std_time
                thr = np.clip(E_BUDGET * 3600 / max(Phat - Peco, 0.1), TAU_MIN, TAU_MAX)
            else:
                thr = ECO_DEFAULT
        sd = min(g, thr); ed = max(0.0, g - thr)
        E_std += Pstd * sd / 3600; E_eco += Peco * ed / 3600; std_time += sd
        if ed > 0:
            comut += 1
    return dict(E=E_op + E_std + E_eco, E_op=E_op, E_std=E_std, E_eco=E_eco,
                comut=comut, pieces=len(intervals))

def power_series(intervals, p, scenario, eco_threshold=ECO_DEFAULT):
    Pop, Pstd, Peco = p['Pop'], p['Pstd'], p['Peco']
    s = np.zeros(SHIFT); E_std = std_time = 0.0; prev = 0
    for (a, b) in intervals:
        a, b = int(round(a)), int(round(b))
        # gap ocioso antes
        if a > prev:
            if scenario == 'A':
                thr = b - a if False else (a - prev)  # placeholder
                thr = np.inf
            elif scenario == 'B':
                thr = eco_threshold
            else:
                if std_time > 0:
                    Phat = (E_std * 3600) / std_time
                    thr = np.clip(E_BUDGET * 3600 / max(Phat - Peco, 0.1), TAU_MIN, TAU_MAX)
                else:
                    thr = ECO_DEFAULT
            gap = a - prev
            ts = gap if np.isinf(thr) else int(round(thr))
            send = min(prev + ts, a)
            s[prev:send] = Pstd; s[send:a] = Peco
            E_std += Pstd * (send - prev) / 3600; std_time += (send - prev)
        s[a:b] = Pop; prev = b
    # ocioso final
    if prev < SHIFT:
        if scenario == 'A':
            s[prev:SHIFT] = Pstd
        else:
            thr = eco_threshold if scenario == 'B' else (
                np.clip(E_BUDGET*3600/max((E_std*3600/std_time)-Peco,0.1),TAU_MIN,TAU_MAX)
                if std_time > 0 else ECO_DEFAULT)
            send = min(prev + int(round(thr)), SHIFT)
            s[prev:send] = Pstd; s[send:SHIFT] = Peco
    return s

def run_serial(idle_mean=120, seeds=range(1, 31), scenarios=('A', 'B', 'C'),
               eco_threshold=ECO_DEFAULT):
    res = {m: {sc: {'E': [], 'comut': [], 'E_std': []} for sc in scenarios} for m in ORDER}
    pcs = {m: [] for m in ORDER}
    for seed in seeds:
        tl = serial_timelines(idle_mean, seed)
        for m in ORDER:
            pcs[m].append(len(tl[m]))
            for sc in scenarios:
                r = evaluate(tl[m], MACHINES[m], sc, eco_threshold)
                res[m][sc]['E'].append(r['E'])
                res[m][sc]['comut'].append(r['comut'])
                res[m][sc]['E_std'].append(r['E_std'])
    for m in ORDER:
        for sc in scenarios:
            for k in res[m][sc]:
                res[m][sc][k] = np.array(res[m][sc][k])
        pcs[m] = np.array(pcs[m])
    return res, pcs
