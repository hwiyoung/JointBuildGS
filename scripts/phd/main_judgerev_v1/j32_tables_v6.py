"""묶음 카 2·4절 표: 저장 거리(jr/eval_v2·eval_add_v2, 관측 jr/eval_v3)에서 셈만 바꿈(거리 다시 재지 않음). 참값은 채점에만.
정확성: 규칙 A(원통 안 참값 없음 = 틀림) / 규칙 B-점(잴 수 없음 뺌, 본) / 규칙 B-패치(조각마다 잴 수 있는 점 >= 4, 절반 이상 맞음 = 맞음).
완전성: 솎기 전(묶음 차) / 5 cm 솎은 점(본, jr/eval_v6/thin_<scope>.npz). F = 조화 평균.
판마다 한 번 읽고 bincount 로 (면 x 분류 x 문턱 칸) 셈을 한꺼번에 냄; 판을 여러 프로세스로 나눠 셈(J32_PROCS).
-> 표 카/t31_eval_decomp_015·030, t21_column_accuracy_v6(+_patch), t22_column_cf_v6, t25_column_move_v6, t26_column_places_v6, t29_column_newface_v6, 곡선 c_curves_v6, 점검 checks_tables_v6.json, 시간 timing_tables_v6.json.
사용: run.sh j32_tables_v6.py"""
from jc_col import *
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
import j11_tables as J11
import j23_pieces as J23
E6 = json.loads((CJ/'judgerev_v1_eval_v1.json').read_text()); assert sha(CJ/'judgerev_v1_eval_v1.json') == json.loads((CJ/'judgerev_v1_eval_v1.lock.json').read_text())['config_sha256'], 'eval v1 config changed after lock'
SUB = '카'; OLD = TD/'차'; PE = CC['patch_eval']; TAUS = E6['taus_m'][0]
CURVE = np.round(np.arange(E6['curve_m'][0]['from'], E6['curve_m'][0]['to'] + 1e-9, E6['curve_m'][0]['step']), 2); TL = np.array(sorted(set(CURVE.tolist()) | set(TAUS))); TL32 = TL.astype(np.float32); TI = {float(t): i for i, t in enumerate(TL)}
CASES = [(0, '일치'), (1, '변화'), (10, '신규'), (3, '미관측'), (2, '오관측'), (4, '둘 다 틀림')]
DATA = [('LoD2', 'LoD2 지붕', 1), ('LoD2', 'LoD2 벽', 2), ('ALS', '항공 LiDAR 지붕', 1), ('ALS', '항공 LiDAR 벽', 2)]
STG = J23.STAGES; COLS = [('영상 단독', '영상 단독'), ('사전 정보 단독', '사전 정보 단독')] + [(f'{s}·{st}', J23.plan_name(s, st)) for s in SETS for st in STG]
NC = 32; COFF = 16; NPL = 8  # 분류 코드 -16..15, 자리 코드 -2..5
THN = {'0050': 'keep_0050', '0025': 'keep_0025', '0100': 'keep_0100', 'dedup': 'keep_dedup'}
def cnt(code, ok_bin, n_codes, sel):
    """sel 안 점: code 마다 점 수, 그리고 문턱 j 마다 d <= TL[j] 인 점 수(누적)."""
    c = code[sel].astype(np.int64); b = ok_bin[sel].astype(np.int64); nb = len(TL) + 1
    h = np.bincount(c*nb + b, minlength=n_codes*nb).reshape(n_codes, nb); return h.sum(1), np.cumsum(h, 1)[:, :len(TL)]
def work(item):
    scope, prior, col_, plan = item; t0 = time.time(); L_ = J11.load(scope, prior, plan, gkeys=('dist', 'kind'))
    if L_ is None: return item, None, {}
    t, g = L_; tl = time.time() - t0; t1 = time.time(); out = {}
    mA = t['obs05'] & (t['case'] != 5); fin = np.isfinite(t['dist']); bin_t = np.searchsorted(TL32, t['d'].astype(np.float32), side='left')
    code = t['kind'].astype(np.int64)*NC + (t['case'].astype(np.int64) + COFF)
    out['nAll'] = np.bincount(code, minlength=3*NC); out['nA'], out['okA'] = cnt(code, bin_t, 3*NC, mA); out['nB'], out['okB'] = cnt(code, bin_t, 3*NC, mA & fin)
    pc_ = t['place'].astype(np.int64) + 2; codep = t['kind'].astype(np.int64)*NPL + pc_; out['nP'], out['okP'] = cnt(codep, bin_t, 3*NPL, mA & fin)
    nb_ = t['branch'] == 1; out['new_all'] = int(nb_.sum()); out['nNew'], out['okNew'] = cnt(np.zeros(len(code), np.int64), bin_t, 1, mA & fin & nb_)
    # 규칙 B-패치: 조각마다(문턱마다) 잴 수 있는 점·맞은 점
    pid = t['piece'].astype(np.int64); npc = int(pid.max()) + 1; mm = mA & fin; meas = np.bincount(pid, weights=mm, minlength=npc); tot = np.bincount(pid, minlength=npc)
    pcode = np.zeros(npc, np.int64); pcode[pid] = code; pmeas = meas >= PE['min_measurable_points'][0]
    out['patch_n'] = np.bincount(pcode[pmeas], minlength=3*NC); out['patch_ok'] = {}; out['patch_status'] = {}
    for tau in TAUS:
        okp = np.bincount(pid, weights=mm & (t['d'] <= tau), minlength=npc); corr = pmeas & (okp >= PE['fraction_correct_ge'][0]*meas)
        out['patch_ok'][tau] = np.bincount(pcode[corr], minlength=3*NC)
        if abs(tau - PE['tau_m'][0]) < 1e-9: out['patch_status'] = dict(meas=meas[tot > 0], ok=okp[tot > 0], piece=np.flatnonzero(tot > 0))
    # 완전성: 솎기 전·솎은 뒤(간격 셋)
    th = np.load(JR/'eval_v6'/f'thin_{scope}.npz'); assert len(th['kind']) == len(g['d']) and np.array_equal(th['kind'], g['kind']), ('솎기 차례 다름', item)
    bin_g = np.searchsorted(TL32, g['d'].astype(np.float32), side='left'); gk = g['kind'].astype(np.int64)
    out['g_before'] = cnt(gk, bin_g, 3, np.ones(len(gk), bool))
    for k_, f_ in THN.items(): out[f'g_{k_}'] = cnt(gk, bin_g, 3, th[f_])
    return item, out, dict(load_s=round(tl, 2), count_s=round(time.time() - t1, 2), points=int(len(code)), truth=int(len(gk)))
def P(n, ok, rows, j): n_ = n[rows].sum(); return 100*ok[rows, j].sum()/n_ if n_ else np.nan
def main():
    T = Timer(); chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_eval_v1.json')); TM = []
    items = [(scope, prior, col_, plan) for scope in J11.SC for prior in PRIORS for col_, plan in COLS]
    NPROC = int(os.environ.get('J32_PROCS') or 6); R = {}
    with ProcessPoolExecutor(NPROC) as ex:
        for item, out, tm in ex.map(work, items):
            if out is None: continue
            R[item[:3]] = out; TM.append(dict(scope=item[0], prior=item[1], plan=item[2], **tm)); print('W', item[:3], tm, round(T.s()), flush=True)
    t_tab = time.time()
    rowsK = lambda kk, c=None: [kk*NC + (cc + COFF) for cc in range(-COFF, NC - COFF) if (c is None and cc != 5) or cc == c]
    ref = lambda scope, prior: R.get((scope, prior, '설정 0·판단'))
    r21 = {'B': [], 'A': [], 'Bp': []}; r22 = []; r31 = []; r26 = []; r29 = []; rc = []
    for scope in J11.SC:
        for (prior, dn, kk) in DATA:
            rf = ref(scope, prior)
            for tau in TAUS:
                j = TI[tau]
                for c, cn in CASES + [(None, '전체')]:
                    rows = rowsK(kk, c); base = dict(scope=J11.SCN[scope], data=dn, case=cn, tau=tau)
                    if rf is not None: base['area_m2'] = float(rf['nAll'][rows].sum())/400
                    for rule, key in [('B', 'B'), ('A', 'A')]:
                        r = dict(base)
                        for col_, _ in COLS:
                            o = R.get((scope, prior, col_)); r[col_] = P(o[f'n{key}'], o[f'ok{key}'], rows, j) if o is not None else np.nan
                        r21[rule].append(r)
                    r = dict(base)
                    for col_, _ in COLS:
                        o = R.get((scope, prior, col_)); n_ = o['patch_n'][rows].sum() if o is not None else 0; r[col_] = 100*o['patch_ok'][tau][rows].sum()/n_ if n_ else np.nan
                    r21['Bp'].append(r)
                if rf is not None:
                    for k_ in r21: r21[k_].append(dict(scope=J11.SCN[scope], data=dn, case='정답 없음(넓이만)', tau=tau, area_m2=float(rf['nAll'][[kk*NC + 5 + COFF]].sum())/400))
            for col_, _ in COLS:
                o = R.get((scope, prior, col_))
                if o is None: continue
                rows = rowsK(kk); r = dict(scope=J11.SCN[scope], data=dn, plan=col_)
                for tau in TAUS:
                    j = TI[tau]; tt = f'{int(round(tau*100)):03d}'; p_ = P(o['nB'], o['okB'], rows, j); rb = 100*o['g_before'][1][kk, j]/o['g_before'][0][kk]; rn = 100*o['g_0050'][1][kk, j]/o['g_0050'][0][kk]
                    r.update({f'P_{tt}': p_, f'R_{tt}': rn, f'F_{tt}': J11.F_(p_, rn), f'R_old_{tt}': rb, f'F_old_{tt}': J11.F_(p_, rb)})
                    n_ = o['patch_n'][rows].sum(); pp = 100*o['patch_ok'][tau][rows].sum()/n_ if n_ else np.nan; pa = P(o['nA'], o['okA'], rows, j)
                    nA = o['nA'][rows].sum(); drop = 100*(nA - o['nB'][rows].sum())/nA if nA else np.nan
                    st, stg = (col_.split('·') + ['—'])[:2] if '·' in col_ else ('—', col_)
                    r31.append(dict(scope=J11.SCN[scope], setting=st, plan=stg, data=dn, tau=tau, dropped_pct=drop, P_A=pa, P_Bpoint=p_, P_Bpatch=pp, B_minus_A=p_ - pa, Bpatch_minus_Bpoint=pp - p_, R_before=rb, R_dedup=100*o['g_dedup'][1][kk, j]/o['g_dedup'][0][kk], R_thin=rn, R_thin_minus_before=rn - rb,
                                    F_old=J11.F_(p_, rb), F_new=J11.F_(p_, rn), truth_points_before=int(o['g_before'][0][kk]), truth_points_thin=int(o['g_0050'][0][kk])))
                r22.append(r)
                if col_.split('·')[0] in ('설정 0', '설정 1', '설정 1-원') and col_.endswith('판단'):
                    for pl, pn in PLACE.items():
                        rr = [kk*NPL + pl + 2]; n_ = o['nP'][rr].sum()
                        if n_: r26.append(dict(scope=J11.SCN[scope], data=dn, place=pn, setting=col_.split('·')[0], points=int(n_), area_m2=float(n_)/400, P_015=P(o['nP'], o['okP'], rr, TI[.15]), P_030=P(o['nP'], o['okP'], rr, TI[.30])))
                if (col_.endswith('판단') and col_.split('·')[0] in ('설정 0', '설정 1')) or col_ in ('영상 단독', '사전 정보 단독'):
                    for x in CURVE:
                        j = TI[float(x)]; p_ = P(o['nB'], o['okB'], rows, j); rb = 100*o['g_before'][1][kk, j]/o['g_before'][0][kk]; rn = 100*o['g_0050'][1][kk, j]/o['g_0050'][0][kk]
                        rc.append(dict(scope=J11.SCN[scope], data=dn, plan=col_, tau=float(x), P=p_, R_before=rb, R_thin=rn, F_old=J11.F_(p_, rb), F_new=J11.F_(p_, rn)))
        for prior in PRIORS:
            for s in SETS:
                a = R.get((scope, prior, f'{s}·판단')); b = R.get((scope, prior, f'{s}·1+2+3단계'))
                if a is None: continue
                r = dict(scope=J11.SCN[scope], prior=PN[prior], setting=s, new_area_m2=a['new_all']/400)
                for tau in TAUS:
                    j = TI[tau]; tt = f'{int(round(tau*100)):03d}'; r[f'P_{tt}'] = 100*a['okNew'][0, j]/a['nNew'][0] if a['nNew'][0] else np.nan
                    for nm, o in [('judgment', a), ('123', b)]:
                        r[f'R_{nm}_{tt}'] = 100*o['g_0050'][1][:, j].sum()/o['g_0050'][0].sum() if o is not None else np.nan; r[f'R_{nm}_old_{tt}'] = 100*o['g_before'][1][:, j].sum()/o['g_before'][0].sum() if o is not None else np.nan
                    r[f'R_added_{tt}'] = r[f'R_judgment_{tt}'] - r[f'R_123_{tt}']; r[f'R_added_old_{tt}'] = r[f'R_judgment_old_{tt}'] - r[f'R_123_old_{tt}']
                r29.append(r)
    # ---- 점검: 묶음 차와 같은지
    if JS == 'ga3':   # 151동(full)에는 묶음 차 표가 없어 대조하지 않음
        def same(new, old_csv, keys, cols):
            o = pd.read_csv(OLD/old_csv); n = pd.DataFrame(new); m = n.merge(o, on=keys, suffixes=('', '_old')); bad = 0; cells = 0
            for c in cols:
                if c in o.columns and c + '_old' in m.columns:
                    a_, b_ = m[c].to_numpy(float), m[c + '_old'].to_numpy(float); ok = np.isclose(a_, b_, equal_nan=True); cells += len(ok); bad += int((~ok).sum())
            return dict(rows_new=len(n), rows_old=len(o), rows_matched=len(m), cells=cells, different=bad)
        cols21 = [c for c, _ in COLS]
        chk['Bpoint_equals_차_t21'] = same(r21['B'], 't21_column_accuracy.csv', ['scope', 'data', 'case', 'tau'], cols21 + ['area_m2'])
        chk['A_equals_차_t21_ruleA'] = same(r21['A'], 't21_column_accuracy_ruleA.csv', ['scope', 'data', 'case', 'tau'], cols21)
        chk['P_R_old_equals_차_t22'] = same([{**r, 'R_015': r['R_old_015'], 'R_030': r['R_old_030'], 'F_015': r['F_old_015'], 'F_030': r['F_old_030']} for r in r22], 't22_column_cf.csv', ['scope', 'data', 'plan'], ['P_015', 'R_015', 'F_015', 'P_030', 'R_030', 'F_030'])
        chk['t26_equals_차'] = same(r26, 't26_column_places.csv', ['scope', 'data', 'place', 'setting'], ['points', 'P_015', 'P_030'])
        chk['t29_old_equals_차'] = same([{**r, 'R_judgment_015': r['R_judgment_old_015'], 'R_123_015': r['R_123_old_015'], 'R_judgment_030': r['R_judgment_old_030'], 'R_123_030': r['R_123_old_030']} for r in r29], 't29_column_newface.csv', ['scope', 'prior', 'setting'], ['new_area_m2', 'P_015', 'P_030', 'R_judgment_015', 'R_123_015', 'R_judgment_030', 'R_123_030'])
        PS = loadz(JR/'column'/'patchscore.npz'); pe = []
        for prior in PRIORS:
            for s in SETS:
                o = R.get(('10', prior, f'{s}·판단'))
                if o is None or f'{prior}|{s}|meas' not in PS: continue
                st = o['patch_status']; pm = PS[f'{prior}|{s}|meas']; po = PS[f'{prior}|{s}|ok']; full_m = np.zeros(len(pm)); full_o = np.zeros(len(pm)); full_m[st['piece']] = st['meas']; full_o[st['piece']] = st['ok']
                pe.append(bool(np.array_equal(full_m, pm) and np.array_equal(full_o, po)))
        chk['Bpatch_piece_counts_equal_차_patchscore'] = dict(plans=len(pe), equal=all(pe) if pe else None)
        t29o = pd.read_csv(OLD/'t29_column_newface.csv'); gcols = [c for c in t29o.columns if c.endswith('_m2') and c != 'new_area_m2']
        d29 = pd.DataFrame(r29).merge(t29o[['scope', 'prior', 'setting'] + gcols], on=['scope', 'prior', 'setting'], how='left')
    else: d29 = pd.DataFrame(r29); chk['compare_차'] = '151동: 묶음 차 표 없음, 대조 안 함'
    # ---- 쓰기
    d31 = pd.DataFrame(r31)
    for tau in TAUS:
        tt = f'{int(round(tau*100)):03d}'; write(SUB, f't31_eval_decomp_{tt}', d31[d31.tau == tau], f'2절 나누어 보기(τ = {tau} m): 정확성 규칙 A(원통 안 참값 없음 = 틀림) / 규칙 B-점(잴 수 없음 뺌, 본) / 규칙 B-패치(조각마다 잴 수 있는 점 >= 4, 절반 이상 맞음 = 맞음, 조각 넓이 같음). dropped_pct = 잴 수 없어 뺀 목표 점 %. 완전성 솎기 전(묶음 차) / 5 cm 솎은 뒤(본). F_old = B-점·솎기 전(묶음 차 정의), F_new = B-점·솎은 뒤. R_dedup = 참고: 좌표가 같은 겹친 점만 하나로 친 완전성(구역 파일 가장자리 겹침). 설정 0 1+2+3단계·판단 = 묶음 아 판 4 + C(③ 새)·새 판. 묶음 차 정확성 표는 이미 B-점이다')
    write(SUB, 't21_column_accuracy_v6', pd.DataFrame(r21['B']), '정확성 %, 규칙 B-점(본, 묶음 차 t21 과 같은 정의·같은 값: 묶음 차 표는 이미 점 단위). 줄 = 참값 분류 x 자료, 열 = 판')
    write(SUB, 't21_column_accuracy_v6_patch', pd.DataFrame(r21['Bp']), '부록: 같은 표, 규칙 B-패치(조각마다 잴 수 있는 점 >= 4, 절반 이상 맞음 = 맞음; 맞음 조각 ÷ 잴 수 있는 조각, 조각 넓이 같음). 분류 = 조각의 참값 분류')
    write(SUB, 't21_column_accuracy_v6_ruleA', pd.DataFrame(r21['A']), '부록: 같은 표, 규칙 A(원통 안 참값 없음 = 틀림)')
    write(SUB, 't22_column_cf_v6', pd.DataFrame(r22), "'전체' 줄: 판마다 정확성 P(규칙 B-점)·완전성 R(5 cm 솎은 참값 건물 점 가운데 0.15·0.30 m 안)·F = 2PR/(P+R), %. R_old·F_old = 묶음 차(솎기 전)")
    write(SUB, 't26_column_places_v6', pd.DataFrame(r26), '자리별 정확성 %, 판단 판, 규칙 B-점(묶음 차 t26 과 같은 정의·같은 값). 완전성 칸 없음')
    write(SUB, 't29_column_newface_v6', d29, '설정마다 판단 판 신규 조각: 넓이, 정확성(규칙 B-점), 완전성 R(5 cm 솎은 점; 판단 판·1+2+3단계 판), 신규 면이 더한 완전성 R_added(%p). _old = 묶음 차(솎기 전). 무리 넓이 = 묶음 차 그대로')
    if JS == 'ga3': o25 = pd.read_csv(OLD/'t25_column_move.csv'); write(SUB, 't25_column_move_v6', o25, '판단 분류 옮김 넓이(m²)와 칸 정확성(P015, 규칙 B-점). 묶음 차 t25 의 정확성이 이미 점 단위(잴 수 있는 점 합 ÷ 맞은 점 합)라 값이 묶음 차와 같다(다시 셈하지 않고 옮겨 적음)')
    write(SUB, 'c_curves_v6', pd.DataFrame(rc), '곡선(fig11_curves_v6): 문턱 0.05~1.00 m 마다 P(규칙 B-점), R 솎기 전·후, F 앞·새')
    TM.append(dict(scope='-', prior='-', plan='표 만들기', load_s=0, count_s=round(time.time() - t_tab, 2), points=0, truth=0))
    chk['processes'] = NPROC; chk['seconds'] = T.s(); dump(TD/SUB/'checks_tables_v6.json', chk); dump(JR/'eval_v6'/'timing_tables_v6.json', TM)
    jprogress(f"묶음 카 표 t21·t22·t26·t29·t31 끝: {jsafe({k: v for k, v in chk.items() if k.endswith(('차_t21', 't21_ruleA', '차_t22', '차', 'patchscore'))})}, {T.s():.0f} s"); print(json.dumps(jsafe(chk), ensure_ascii=False)[:3000])
if __name__ == '__main__': main()
