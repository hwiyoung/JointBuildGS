"""묶음 타 표 t34·t35·t36(참값 = 채점·무리 나누기에만). 채점 = 묶음 카 새 정의(j32_tables_v6.work: 정확성 규칙 B-점, 완전성 5 cm 솎은 점), 거리 = jr/eval_v2·eval_add_v2(j5f), 관측 = jr/eval_v3(j10).
 본값 판 = 설정 1 판(묶음 차·카). ⓑ 변형의 1+2+3단계 판 = 설정 1 1+2+3단계.
-> 표 타/t34_sens_overall, t35_sens_newface, t36_sens_categories, 점검 타/checks_sens_tables.json. 사용: run.sh j45_sens_tables.py"""
from jc_col import *
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
import j11_tables as J11
import j32_tables_v6 as K32
import j44_sens_pieces as J44
SUB = '타'; TAUS = K32.TAUS; TI = K32.TI; NC = K32.NC; COFF = K32.COFF; PD = JR/'pieces'
DATA = K32.DATA; CASES = K32.CASES; JUDG = {0: '일치(두 자료)', 1: '영상', 2: '미관측', 3: '오관측', 4: '신규'}
def pname(var, st): return f'설정 1 {st}' if var == '본값' or (st == '1+2+3단계' and not J44.is3(var)) else f'민감도 {var} {st}'
def work2(item):
    scope, prior, var, st, plan = item; it, out, tm = K32.work((scope, prior, f'{var}|{st}', plan))
    if out is None: return item, None
    z = np.load(J11.SC[scope]/f'{prior}__{plan}.npz', mmap_mode='r'); jg = np.asarray(z['t_judg']); kd = np.asarray(z['t_kind']); br = np.asarray(z['t_branch']); pc = np.asarray(z['t_piece'])
    out['judg_area'] = np.bincount(kd.astype(np.int64)*8 + jg.astype(np.int64), minlength=24)/400
    if st == '판단':
        pcs = loadz(PD/f'{prior}__{plan}.npz', ['c', 'building']); up = np.unique(pc[br == 1]); out['new_groups'] = {}
        if len(up):
            B = dict(buildings(JS)); Bf = buildings('full'); B.update({b: Bf[b] for b in json.loads((JR/'cases_added.json').read_text())['added']})
            H0 = J11.R3['new_face_groups']['small_face']['horizontal_m'][0]; gr, _, _ = J11.groups_of({k: pcs[k][up] for k in ['c', 'building']}, prior, B, [H0]); lut = -np.ones(len(pcs['c']), np.int8); lut[up] = gr[H0]; gp = lut[pc[br == 1]]
            out['new_groups'] = {gn: float((gp == gi).sum())/400 for gi, gn in {0: '건물 아님', 1: '작은 면', 2: '실제 신축·증축'}.items()}
    return item, out
def P_(o, rows, j, key='B'): n = o[f'n{key}'][rows].sum(); return 100*o[f'ok{key}'][rows, j].sum()/n if n else np.nan
def R_(o, kk, j): return 100*o['g_0050'][1][kk, j]/o['g_0050'][0][kk] if o['g_0050'][0][kk] else np.nan
def Rall(o, j): return 100*o['g_0050'][1][:, j].sum()/o['g_0050'][0].sum()
def main():
    T = Timer(); chk = dict(at=now(), scientific_verdict=None); items = []
    for scope in J11.SC:
        for prior in PRIORS:
            for var, _ in J44.VARS:
                for st in ['1+2+3단계', '판단']:
                    pl = pname(var, st)
                    if (J11.SC[scope]/f'{prior}__{pl}.npz').exists(): items.append((scope, prior, var, st, pl))
                    elif not (scope == 'add' and st == '1+2+3단계'): chk.setdefault('missing', []).append(f'{scope} {prior} {pl}')
    R = {}
    with ProcessPoolExecutor(int(os.environ.get('J32_PROCS') or 6)) as ex:
        for item, out in ex.map(work2, items):
            if out is not None: R[item[:4]] = out; print('W', item, round(T.s()), flush=True)
    rowsK = lambda kk, c=None: [kk*NC + (cc + COFF) for cc in range(-COFF, NC - COFF) if (c is None and cc != 5) or cc == c]
    r34 = []; r35 = []; r36 = []
    for scope in J11.SC:
        for prior, dn, kk in DATA:
            b = R.get((scope, prior, '본값', '판단'))
            for var, _ in J44.VARS:
                o = R.get((scope, prior, var, '판단'))
                if o is None or b is None: continue
                param, val = (var.rsplit(' ', 1) + [''])[:2] if var != '본값' else ('본값', '')
                r = dict(scope=J11.SCN[scope], data=dn, variant=var)
                for tau in TAUS:
                    j = TI[tau]; tt = f'{int(round(tau*100)):03d}'; p, rr = P_(o, rowsK(kk), j), R_(o, kk, j); f = J11.F_(p, rr); pb, rb = P_(b, rowsK(kk), j), R_(b, kk, j); fb = J11.F_(pb, rb)
                    r.update({f'P_{tt}': p, f'R_{tt}': rr, f'F_{tt}': f, f'dP_{tt}': p - pb, f'dR_{tt}': rr - rb, f'dF_{tt}': f - fb})
                r34.append(r)
                if J44.is3(var) or var == '본값':
                    for st in ['1+2+3단계', '판단']:
                        o2 = R.get((scope, prior, var, st))
                        if o2 is None: continue
                        r = dict(scope=J11.SCN[scope], data=dn, variant=var, plan=st)
                        for c, cn in CASES:
                            for tau in TAUS: r[f'P_{cn}_{int(round(tau*100)):03d}'] = P_(o2, rowsK(kk, c), TI[tau])
                        for jj, jn in JUDG.items(): r[f'area_{jn}_m2'] = float(o2['judg_area'][kk*8 + jj])
                        r36.append(r)
        for prior in PRIORS:
            for var, _ in J44.VARS:
                a = R.get((scope, prior, var, '판단')); b3 = R.get((scope, prior, var, '1+2+3단계'))
                if a is None: continue
                r = dict(scope=J11.SCN[scope], prior=PN[prior], variant=var, new_area_m2=a['new_all']/400)
                for tau in TAUS:
                    j = TI[tau]; tt = f'{int(round(tau*100)):03d}'; r[f'P_new_{tt}'] = 100*a['okNew'][0, j]/a['nNew'][0] if a['nNew'][0] else np.nan
                    r[f'R_judgment_{tt}'] = Rall(a, j); r[f'R_123_{tt}'] = Rall(b3, j) if b3 is not None else np.nan; r[f'R_added_{tt}'] = r[f'R_judgment_{tt}'] - r[f'R_123_{tt}']
                for gn, v in a.get('new_groups', {}).items(): r[f'{gn}_m2'] = v
                r35.append(r)
    # 점검: 본값 줄 = 묶음 카 t22_v6(설정 1 판단)
    k22 = pd.read_csv(TD/'카'/'t22_column_cf_v6.csv'); eq = []
    for r in r34:
        if r['variant'] != '본값': continue
        o = k22[(k22.scope == r['scope']) & (k22.data == r['data']) & (k22.plan == '설정 1·판단')]
        if len(o): eq.append(bool(np.isclose(r['P_015'], o.P_015.iloc[0], equal_nan=True) and np.isclose(r['R_015'], o.R_015.iloc[0], equal_nan=True) and np.isclose(r['F_030'], o.F_030.iloc[0], equal_nan=True)))
    chk['base_equals_카_t22_v6'] = dict(rows=len(eq), equal=all(eq) if eq else None)
    write(SUB, 't34_sens_overall', pd.DataFrame(r34), 't34 판단 판(설정 1)의 정확성 P(규칙 B-점)·완전성 R(5 cm 솎은 점)·F, %, 파라미터 하나씩 바꿈. d* = 본값과의 차이(%p). 줄 = 자료 x 변형')
    write(SUB, 't35_sens_newface', pd.DataFrame(r35), 't35 변형마다 판단 판 신규 조각: 넓이(목표 점 ÷ 400, m²), 정확성 P_new(규칙 B-점), 완전성 판단 판·1+2+3단계 판(솎은 점, 모든 면), 신규가 더한 완전성 R_added(%p), 덧붙임 1 세 무리 넓이(m²). 단계 넓이는 t35_sens_stages')
    write(SUB, 't36_sens_categories', pd.DataFrame(r36), 't36 ③ 파라미터: 참값 분류별 정확성(규칙 B-점, %)과 판단 분류(판정 코드)별 목표 넓이(m², 목표 점 ÷ 400), 1+2+3단계·판단 판')
    chk['seconds'] = T.s(); dump(TD/SUB/'checks_sens_tables.json', chk); jprogress(f"묶음 타 표 t34·t35·t36 끝: 본값 = 카 {chk['base_equals_카_t22_v6']}, 빠진 판 {len(chk.get('missing', []))}, {T.s():.0f} s"); print(json.dumps(jsafe(chk), ensure_ascii=False)[:2000])
if __name__ == '__main__': main()
