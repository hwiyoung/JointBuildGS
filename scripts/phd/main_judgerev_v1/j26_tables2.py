"""묶음 차 표 t23(기둥 안 점 수), t24(① 결과 넓이), t25(판단 분류 옮김), t27(길이 아래 한계), t28(길이 위 한계), t30(밑면). 참값은 경우 코드(표 나누기)·패치 채점(t25 정확성)에만.
사용: run.sh j26_tables2.py (j21·j22·j23·j24·j25 뒤)"""
from jc_col import *
import pandas as pd
import judge_lib as JL
SUB = '차'; TDc = TD/SUB; CD = JR/'column'
CASEC = {0: '일치', 1: '변화', 3: '미관측', 2: '오관측', 4: '둘 다 틀림', 5: '정답 없음'}
JN = {0: '두 자료', 1: '영상', 2: '사전 정보(영상 없음)', 3: '사전 정보(영상 틀림)', -1: '목표 없음'}
def q(a, w=None):
    a = np.asarray(a, float); return np.nanpercentile(a, [25, 50, 75]) if np.isfinite(a).any() else [np.nan]*3
def main():
    T = Timer(); B = buildings(JS); r23 = []; r24 = []; r25 = []; r27 = []; r28 = []; r30 = []; chk = dict(at=now(), scientific_verdict=None)
    PS = loadz(CD/'patchscore.npz'); OV = json.loads((TDc/'checks_overlap.json').read_text())
    NF = {}
    for f in sorted((CD/'newface').glob('*.npz')): z = loadz(f, ['OUT', 'kind', 'bidx', 'buildings']); NF[f.stem] = z
    for prior in PRIORS:
        G = loadz(CD/f'judge_{prior}.npz'); idx = G['patch_index']; Z = loadz(JR/f'judgeC_{prior}.npz'); case = Z['answer']; P = loadz(inp('patches', prior=prior), ['area', 'kind', 'normal']); area = P['area'][idx]; kind = P['kind'][idx]; OUT = G['OUT']
        Rh = loadz(CD/f'reach_{prior}.npz'); NS = loadz(CD/f'newstate_{prior}.npz')
        for sn, sm in [('지붕', kind == 1), ('벽', kind == 2)]:
            if not sm.any(): continue
            for s in SETS:
                st = stats(OUT, s); n = st['n'][sm]; a = area[sm]; qq = q(n)
                r23.append(dict(prior=PN[prior], surface=sn, unit='사전 정보 패치', setting=s, patches=int(sm.sum()), area_m2=a.sum(), n_q1=qq[0], n_median=qq[1], n_q3=qq[2], lt4_pct=100*(n < 4).mean(), lt20_pct=100*(n < 20).mean(), lt4_area_m2=a[n < 4].sum(), lt20_area_m2=a[n < 20].sum()))
                res = G[f'{s}|res']; src = G[f'{s}|uM_src']; w = area
                r24.append(dict(prior=PN[prior], surface=sn, setting=s, same_m2=w[sm & (res == SAME_)].sum(), diff_m2=w[sm & (res == DIFF_)].sum(), none_lt4_m2=w[sm & (res == CMP_NONE)].sum(), none_no_precision_m2=w[sm & (res == L_NONE)].sum(),
                                none_no_prior_height_m2=w[sm & (res == REF_NONE)].sum(), C_fill_m2=w[sm & (src == 1)].sum(), total_m2=w[sm].sum()))
            # t27 (설정 3)
            o = np.nan_to_num(OUT[sm]); n3 = o[:, 6*4]
            for lab, m in [('모두', np.ones(sm.sum(), bool)), ('변화', case[sm] == 1)]:
                r = dict(prior=PN[prior], surface=sn, unit=f'사전 정보 패치({lab})', patches=int(m.sum()), points=int(n3[m].sum()))
                for k, b in enumerate(CC['reach_bins_m'][0]): r[f'gt{b}_pts_pct'] = 100*o[m, 30 + k].sum()/max(n3[m].sum(), 1); r[f'gt{b}_ge4_area_m2'] = float(area[sm][m][o[m, 30 + k] >= 4].sum())
                r27.append(r)
            # t28
            if prior == 'LoD2' and sn == '벽': items = [('바깥', Rh['other_out'][sm]), ('안쪽', Rh['other_in'][sm])]
            elif sn == '지붕': items = [('아래(지면, 법선 방향)', Rh['ground_along_normal'][sm])]
            else: items = []
            for lab, dv in items:
                f_ = np.isfinite(dv); r = dict(prior=PN[prior], surface=sn, direction=lab, other_face='같은 건물·이웃 건물 LoD2 면' if '지면' not in lab else '1 m 지면 모델', patches=int(sm.sum()), found_pct=100*f_.mean(),
                                               p5=np.nanpercentile(dv, 5) if f_.any() else np.nan, p25=np.nanpercentile(dv, 25) if f_.any() else np.nan, p50=np.nanpercentile(dv, 50) if f_.any() else np.nan, min=np.nanmin(dv) if f_.any() else np.nan)
                for s in ['설정 2', '설정 1', '설정 3']:
                    H = set_length(s, kind[sm]); r[f'reach_{s}_area_pct'] = 100*float(area[sm][f_ & (np.nan_to_num(dv, nan=1e9) <= H)].sum())/area[sm].sum()
                r28.append(r)
        # 신규 조각 줄(t23·t27): 그 사전 정보 범위 건물의 표본점 가운데 설정 0 판단 신규 조각과 모든 표본점
        for sn, kk in [('지붕', 1), ('벽', 2)]:
            for s in (SETS if prior == 'LoD2' else []):
                arr = []
                for t_, z in NF.items():
                    m = z['kind'] == kk; arr.append(z['OUT'][m, 6*SKEY[s]])
                n = np.concatenate(arr); qq = q(n)
                r23.append(dict(prior='(공통)', surface=sn, unit='신규 면 표본점(모두)', setting=s, patches=int(len(n)), area_m2=len(n)*.0625, n_q1=qq[0], n_median=qq[1], n_q3=qq[2], lt4_pct=100*(n < 4).mean(), lt20_pct=100*(n < 20).mean()))
            fin = (NS['state|설정 3'] == 4) & (NS['kind'] == kk)
            if fin.any():
                tv = Rh['sample_t_new'][Rh['sample_t_new_kind'] == kk]; r = dict(prior=PN[prior], surface=sn, unit='신규 조각(설정 3 판단, 표본 점)', patches=int(fin.sum()), points=int(len(tv)))
                for b in CC['reach_bins_m'][0]: r[f'gt{b}_pts_pct'] = 100*float((np.abs(tv) > b).mean()) if len(tv) else np.nan
                r27.append(r)
        # t25 옮김(판단 분류: 패치 판정 코드, 목표 없음 = 높이 없음)
        for (sa, sb) in [('설정 0', '설정 1'), ('설정 1', '설정 2'), ('설정 1', '설정 3')]:
            ja = np.where(np.isfinite(G[f'{sa}|hT|1+2+3단계']), G[f'{sa}|J|1+2+3단계'], -1); jb = np.where(np.isfinite(G[f'{sb}|hT|1+2+3단계']), G[f'{sb}|J|1+2+3단계'], -1)
            sc = {}
            for s in (sa, sb):
                pp = PS[f'{prior}|{s}|patch']; br = PS[f'{prior}|{s}|branch']; ok = PS[f'{prior}|{s}|ok']; me = PS[f'{prior}|{s}|meas']; m0 = br == 0
                pos = np.full(int(idx.max()) + 1, -1); pos[idx] = np.arange(len(idx)); j = pos[pp[m0]]; o_ = np.zeros(len(idx)); m_ = np.zeros(len(idx)); np.add.at(o_, j, ok[m0]); np.add.at(m_, j, me[m0]); sc[s] = (o_, m_)
            for sn, sm in [('지붕', kind == 1), ('벽', kind == 2)]:
                if not sm.any(): continue
                for a_ in JN:
                    for b_ in JN:
                        m = sm & (ja == a_) & (jb == b_)
                        if not m.any(): continue
                        pa = 100*sc[sa][0][m].sum()/max(sc[sa][1][m].sum(), 1) if sc[sa][1][m].sum() else np.nan; pb = 100*sc[sb][0][m].sum()/max(sc[sb][1][m].sum(), 1) if sc[sb][1][m].sum() else np.nan
                        r25.append(dict(prior=PN[prior], surface=sn, pair=f'{sa} → {sb}', from_=JN[a_], to=JN[b_], area_m2=area[m].sum(), moved=a_ != b_, P015_from=pa, P015_to=pb, change_pp=pb - pa if np.isfinite(pa) and np.isfinite(pb) else np.nan,
                                        direction=('오름' if pb > pa else ('내림' if pb < pa else '같음')) if np.isfinite(pa) and np.isfinite(pb) else '잴 수 없음'))
                d25 = pd.DataFrame([r for r in r25 if r['prior'] == PN[prior] and r['surface'] == sn and r['pair'] == f'{sa} → {sb}'])
                rows_ok = all(np.isclose(d25[d25.from_ == JN[a_]].area_m2.sum(), area[sm & (ja == a_)].sum()) for a_ in JN); cols_ok = all(np.isclose(d25[d25.to == JN[b_]].area_m2.sum(), area[sm & (jb == b_)].sum()) for b_ in JN)
                chk.setdefault('t25_sums', {})[f'{PN[prior]} {sn} {sa}→{sb}'] = dict(rows=bool(rows_ok), cols=bool(cols_ok))
        # t30 밑면
        ba = G['base_area']; og = G['off_grid']; nz = np.abs(np.nan_to_num(P['normal'][idx][:, 2]))
        for sn, sm in [('지붕', kind == 1), ('벽', kind == 2)]:
            if not sm.any(): continue
            dif = ba[sm] - area[sm]; ov = OV['overlap_random_points'][PN[prior]]
            r30.append(dict(prior=PN[prior], surface=sn, method=CC['base'][prior][0][:60], patches=int(sm.sum()), off_grid_patches=int(og[sm].sum()), base_p1=np.percentile(ba[sm], 1), base_p50=np.median(ba[sm]), base_p99=np.percentile(ba[sm], 99),
                            patch_area_p50=np.median(area[sm]), same_as_patch_area_pct=100*float(np.isclose(ba[sm], area[sm], rtol=1e-6).mean()), within1pct_pct=100*float((np.abs(dif) <= .01*area[sm]).mean()), within10pct_pct=100*float((np.abs(dif) <= .1*area[sm]).mean()), diff_abs_p99=np.percentile(np.abs(dif), 99), base_max=float(ba[sm].max()), nz_lt_0_1_patches=int((nz[sm] < .1).sum()), base_sum_m2=ba[sm].sum(), base_sum_nz_ge_0_1_m2=ba[sm][nz[sm] >= .1].sum(), patch_sum_m2=area[sm].sum(), patch_sum_nz_ge_0_1_m2=area[sm][nz[sm] >= .1].sum(),
                            grid_gap_overlap='0(같은 면 격자 칸이 겹침·빈 곳 없이 잇닿음; 격자 밖 패치만 예외)' if prior == 'LoD2' else '수평 칸은 0, 패치 평면마다 법선이 달라 이웃 밑면이 공간에서 어긋남',
                            random_points=ov['points'], same_face_two_columns=ov['same_face_patches'], same_face_two_columns_pct=100*ov['same_face_patches']/max(ov['points'], 1), patch_and_new=ov['patch_and_new'], new_and_new=ov['new_and_new']))
    r30.append(dict(prior='신규 조각', surface='모두', method=CC['base']['new_piece'][0][:60], base_p50=.0625, same_as_patch_area_pct=100.0, grid_gap_overlap='조각이 평면 격자 위에 있지 않음(0.25 m 3차원 칸 표본점): 겹침은 무작위 점 셈(신규 둘·패치와 신규)으로만 적음, 빈 곳 확인 불가'))
    for nm, rows, note in [('t23_column_counts', r23, '설정마다 기둥 안 영상 점 수(사분위·중앙값), 4개 미만·20개 미만 패치 비율(%)과 넓이(m²). 신규 면 표본점 줄 = 10동+더한 두 동 모든 표본점(넓이 = 표본점 x 0.0625)'),
                           ('t24_column_step1', r24, '설정마다 ① 결과 넓이(m²): 같다, 다르다, 판정 못함(점 4개 미만 / 정밀도 없음 = 한계 없음 / 사전 정보 높이 없음), C 채움(고리 u_M 없어 그 설정 기둥 표준편차를 쓴) 넓이'),
                           ('t25_column_move', r25, '1+2+3단계 판정(사전 정보 패치) 옮김 넓이(m²), 줄 = 앞 설정 분류, 열 = 뒤 설정 분류. P015 = 그 칸 패치의 판단 판 목표 점 정확성(규칙 B, 0.15 m), 앞·뒤 설정. 목표 없음 = 목표 높이 없는 패치. 신규 조각은 t29'),
                           ('t27_length_reach', r27, '설정 3(지붕 ±20, 벽 ±10 m) 기둥 안 영상 점 가운데 |법선 거리| > 2.5·5·10·20 m 인 점 비율(%)과 그런 점이 4개 이상인 패치 넓이(m²). 변화 = 참값 분류 변화 패치. 신규 조각 = 설정 3 판단 신규 조각 무작위 2만 개의 기둥 안 점'),
                           ('t28_length_otherface', r28, '패치 자리(사전 정보 면 위)에서 법선 축이 다른 면에 닿는 거리 분포(m): 벽 = 같은 건물·이웃 건물 LoD2 패치 사각형(같은 면 제외), 바깥(+)·안쪽(−); 지붕 아래 = 지면 모델까지 법선 방향. reach_* = 그 설정 길이 안에 다른 면이 있는 넓이 비율(%). 항공 LiDAR 는 벽이 없어 지붕 아래만(빌릴 면 필요 없음)'),
                           ('t30_column_base', r30, '밑면을 만든 방법, 밑면 넓이(m², 패치 평면 위) 분포, 패치 넓이와 같은 비율, within1/10pct = 패치 넓이와 1·10 % 안, 항공 LiDAR 밑면 넓이 = 0.0625/|패치 법선 n_z|(패치 넓이는 TIN 삼각형 n_z) 라 다르고 n_z < 0.1 인 패치에서 매우 커짐, 이웃 밑면 빈 곳·겹침, 무작위 영상 점 10만 개 가운데 같은 면 두 패치 기둥에 함께 든 점 수(항공 LiDAR 는 법선 10° 안을 같은 면으로 봄), 패치와 신규 조각·신규 조각 둘')]:
        write(SUB, nm, pd.DataFrame(rows), note)
    chk['seconds'] = T.s(); dump(TDc/'checks_tables2.json', chk); jprogress(f"묶음 차 표 t23·t24·t25·t27·t28·t30 끝: t25 합 {all(v['rows'] and v['cols'] for v in chk['t25_sums'].values())}, {T.s():.0f} s")
if __name__ == '__main__': main()
