"""묶음 차 표 t21~t30(참값 = 채점·무리 나누기에만). 거리·관측 = 저장값(jr/eval_v2·eval_add_v2, jr/eval_v3), 설정 0 = 묶음 아·자 판 파일.
-> 표 docs/.../tables/차/, 패치 단위 채점 /out/jr/column/patchscore_<prior>.npz(그림·뷰어용). 사용: run.sh j24_tables.py"""
from jc_col import *
import pandas as pd
import j11_tables as J11
import j23_pieces as J23
SUB = '차'; TDc = TD/SUB; CD = JR/'column'; PD = JR/'pieces'
CASES = [(0, '일치'), (1, '변화'), (10, '신규'), (3, '미관측'), (2, '오관측'), (4, '둘 다 틀림')]
DATA = [('LoD2', 'LoD2 지붕', 1), ('LoD2', 'LoD2 벽', 2), ('ALS', '항공 LiDAR 지붕', 1), ('ALS', '항공 LiDAR 벽', 2)]
STG = J23.STAGES; COLS = [('영상 단독', '영상 단독'), ('사전 정보 단독', '사전 정보 단독')] + [(f'{s}·{st}', J23.plan_name(s, st)) for s in SETS for st in STG]
JN = {0: '두 자료', 1: '영상', 2: '사전 정보(영상 없음)', 3: '사전 정보(영상 틀림)', -1: '목표 없음'}
pct = J11.pct; F_ = J11.F_; PE = CC['patch_eval']
def main():
    T = Timer(); chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_column_v1.json')); R = {'B': [], 'A': []}; r22 = []; r26 = []; r29 = []; ps = {}; grp = {}
    t12 = pd.read_csv(TD/'아'/'t12_cases_v3.csv'); v3 = json.loads((TD/'아'/'checks_v3_main.json').read_text())['target_points_same_as_사']
    Bsc = dict(buildings(JS)); Bf = buildings('full'); Bsc.update({b: Bf[b] for b in json.loads((JR/'cases_added.json').read_text())['added']})
    for scope in J11.SC:
        for prior in PRIORS:
            cache = {}
            for col_, plan in COLS:
                L_ = J11.load(scope, prior, plan)
                if L_ is None: continue
                t, g = L_; key = f'{scope}|{prior}|{plan}'
                if key in v3: chk.setdefault('target_points_equal_아', {})[key] = bool(v3[key] == len(t['dist']))
                cache[col_] = ({k: t[k] for k in ['d', 'dist', 'obs05', 'case', 'kind', 'place', 'branch', 'piece']}, {k: g[k] for k in ['d', 'kind']}); del t, g
                print('L', key, round(T.s()), flush=True)
            if not cache: continue
            ref = cache.get('설정 0·판단')
            for (pr, dn, kk) in [x for x in DATA if x[0] == prior]:
                for rule in ('B', 'A'):
                    for tau in (.15, .30):
                        for c, cn in CASES + [(None, '전체')]:
                            r = dict(scope=J11.SCN[scope], data=dn, case=cn, tau=tau)
                            if ref is not None: tk_ = (ref[0]['kind'] == kk) & ((ref[0]['case'] == c) if c is not None else (ref[0]['case'] != 5)); r['area_m2'] = float(tk_.sum())/400
                            for col_, _ in COLS:
                                if col_ not in cache: r[col_] = np.nan; continue
                                t, g = cache[col_]; m = t['obs05'] & (t['case'] != 5) & (t['kind'] == kk) & ((t['case'] == c) if c is not None else True)
                                if rule == 'B': m &= np.isfinite(t['dist'])
                                r[col_] = pct(t['d'] <= tau, m)
                            R[rule].append(r)
                        if ref is not None: R[rule].append(dict(scope=J11.SCN[scope], data=dn, case='정답 없음(넓이만)', tau=tau, area_m2=float(((ref[0]['kind'] == kk) & (ref[0]['case'] == 5)).sum())/400))
                for col_, _ in COLS:
                    if col_ not in cache: continue
                    t, g = cache[col_]; r = dict(scope=J11.SCN[scope], data=dn, plan=col_)
                    for tau in (.15, .30):
                        tt = f'{int(round(tau*100)):03d}'; m = t['obs05'] & (t['case'] != 5) & (t['kind'] == kk) & np.isfinite(t['dist']); p_ = pct(t['d'] <= tau, m); rc = pct(g['d'] <= tau, g['kind'] == kk); r.update({f'P_{tt}': p_, f'R_{tt}': rc, f'F_{tt}': F_(p_, rc)})
                    r22.append(r)
                    if col_.split('·')[0] in ('설정 0', '설정 1', '설정 1-원') and col_.endswith('판단'):
                        for pl, pn in PLACE.items():
                            m = t['obs05'] & (t['case'] != 5) & (t['kind'] == kk) & np.isfinite(t['dist']) & (t['place'] == pl)
                            if m.any(): r26.append(dict(scope=J11.SCN[scope], data=dn, place=pn, setting=col_.split('·')[0], points=int(m.sum()), area_m2=float(m.sum())/400, P_015=pct(t['d'] <= .15, m), P_030=pct(t['d'] <= .30, m)))
            # 신규 면(t29): 설정마다 판단 판의 신규 조각
            for s in SETS:
                a = cache.get(f'{s}·판단'); b = cache.get(f'{s}·1+2+3단계')
                if a is None: continue
                t, g = a; mb = t['branch'] == 1; m = mb & t['obs05'] & (t['case'] != 5) & np.isfinite(t['dist']); r = dict(scope=J11.SCN[scope], prior=PN[prior], setting=s, new_area_m2=float(mb.sum())/400, P_015=pct(t['d'] <= .15, m), P_030=pct(t['d'] <= .30, m))
                for tau in (.15, .30):
                    tt = f'{int(round(tau*100)):03d}'; r[f'R_judgment_{tt}'] = pct(g['d'] <= tau, np.ones(len(g['d']), bool)); r[f'R_123_{tt}'] = pct(b[1]['d'] <= tau, np.ones(len(b[1]['d']), bool)) if b is not None else np.nan
                    r[f'R_added_{tt}'] = r[f'R_judgment_{tt}'] - r[f'R_123_{tt}']
                pcs = loadz(PD/f'{prior}__{J23.plan_name(s, "판단")}.npz', ['c', 'building']); up = np.unique(t['piece'][mb])
                if len(up):
                    H0 = J11.R3['new_face_groups']['small_face']['horizontal_m'][0]; gr, _, _ = J11.groups_of({k: pcs[k][up] for k in ['c', 'building']}, prior, Bsc, [H0]); lut = -np.ones(len(pcs['c']), np.int8); lut[up] = gr[H0]; gp = lut[t['piece'][mb]]
                    for gi, gn in {0: '건물 아님', 1: '작은 면', 2: '실제 신축·증축'}.items(): r[f'{gn}_m2'] = float((gp == gi).sum())/400
                    grp[f'{scope}|{prior}|{s}|piece'] = up; grp[f'{scope}|{prior}|{s}|group'] = gr[H0]
                r29.append(r)
            # 패치 단위 채점(10동, 설정마다 판단 판): 잴 수 있는 목표 점(규칙 B), 0.15 m 안 점 -> 맞음(≥ 절반)/틀림/잴 수 없음(< 4)
            if scope == '10':
                for s in SETS:
                    a = cache.get(f'{s}·판단')
                    if a is None: continue
                    t, _ = a; pcs = loadz(PD/f'{prior}__{J23.plan_name(s, "판단")}.npz', ['patch', 'branch']); npc = len(pcs['patch']); mm = t['obs05'] & (t['case'] != 5) & np.isfinite(t['dist'])
                    meas = np.bincount(t['piece'], weights=mm, minlength=npc); ok = np.bincount(t['piece'], weights=mm & (t['d'] <= PE['tau_m'][0]), minlength=npc); tot = np.bincount(t['piece'], minlength=npc)
                    stt = np.where(meas < PE['min_measurable_points'][0], 2, np.where(ok >= PE['fraction_correct_ge'][0]*meas, 0, 1)).astype(np.int8)
                    ps[f'{prior}|{s}'] = dict(patch=pcs['patch'], branch=pcs['branch'], meas=meas, ok=ok, tot=tot, status=stt)
            del cache
    write(SUB, 't21_column_accuracy', pd.DataFrame(R['B']), '정확성 %(규칙 B: 관측된 목표 점 가운데 법선 원통 안 참값 없음 = 잴 수 없음, 뺌; 정답 없음 뺌). 줄 = 참값 분류 x 자료, 넓이 = 설정 0 판단 판 목표 넓이(m²). 열 = 영상 단독·사전 정보 단독(한 번), 설정 x 판(1+2+3단계 = 판단에서 신규 면을 뺀 판). 설정 0 판단·1+2+3단계 = 묶음 아 새 판·판 4 + C(③ 새)')
    write(SUB, 't21_column_accuracy_ruleA', pd.DataFrame(R['A']), '부록: 같은 표, 규칙 A(원통 안 참값 없음 = 틀림, 묶음 아)')
    write(SUB, 't22_column_cf', pd.DataFrame(r22), "'전체' 줄: 설정 x 판마다 정확성 P(규칙 B)·완전성 R(건물 참값 점 가운데 목표 조각 0.15·0.30 m 안)·F = 2PR/(P+R), %")
    write(SUB, 't26_column_places', pd.DataFrame(r26), '자리별(면 안쪽·면 경계·건물 가장자리, 덧붙임 1 t13 정의 = 패치 place) 정확성 %, 판단 판, 규칙 B. 신규 조각 자리 = 1 m 안 가장 가까운 사전 정보 패치의 자리(없으면 빠짐)')
    write(SUB, 't29_column_newface', pd.DataFrame(r29), "설정마다 판단 판 신규 조각: 넓이(목표 점/400, m²), 정확성(규칙 B), 완전성 R(판단 판, 1+2+3단계 판)과 신규 면이 더한 완전성 R_added = 판단 − 1+2+3단계(%p), 덧붙임 1 세 무리 넓이(m²)")
    # 규칙 A 대조: 설정 0 의 1+2+3단계·판단·두 단독 열 = 묶음 아 t12_cases_v3
    dA = pd.DataFrame(R['A']); eq = []; col_of = {'영상 단독': '영상 단독', '사전 정보 단독': '사전 정보 단독', '설정 0·1+2+3단계': '판 4 + C(③ 새)', '설정 0·판단': '새 판'}
    for _, r in dA.iterrows():
        if r.case in ('전체', '정답 없음(넓이만)'): continue
        pr, sn = r.data.rsplit(' ', 1)
        for col_, plan in col_of.items():
            o = t12[(t12.scope == r.scope) & (t12.prior == pr) & (t12.surface == sn) & (t12.plan == plan) & (t12.case == r.case)]; col_t = 'P_015' if r.tau == .15 else 'P_030'
            if len(o) and np.isfinite(r[col_]): eq.append(bool(np.isclose(r[col_], float(o[col_t].iloc[0]))))
    chk['ruleA_setting0_equal_t12'] = dict(cells=len(eq), equal=all(eq) if eq else None); savez(CD/'newgroups.npz', **grp); savez(CD/'patchscore.npz', **{f'{k}|{kk}': v for k, d in ps.items() for kk, v in d.items()})
    chk['seconds_main'] = T.s(); dump(TDc/'checks_tables.json', chk); jprogress(f"묶음 차 표 t21·t22·t26·t29 끝: 규칙 A 대조 {chk['ruleA_setting0_equal_t12']}, 목표 점 수 같음 {all(chk.get('target_points_equal_아', {}).values())}, {T.s():.0f} s"); print(json.dumps(jsafe(chk), ensure_ascii=False)[:2000])
if __name__ == '__main__': main()
