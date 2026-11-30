"""묶음 하4 1절 뷰어 점검 t51_viewer_check: 다섯 건물 x 항목 0~6. 기대값은 뷰어 만들기와 다른 길(채점 파일 eval_v2 를 다시 읽어 t42 정의로 건물마다 셈, 모든 건물 합 = t42 대조, t49·bmetrics),
뷰어 값은 viewer_v6 HTML 에 박힌 자료를 풀어 뷰어 스크립트와 같은 셈으로 냄. 더불어 viewer_v5(10동 판) '더한 건물' 두 동의 판단 분류 넓이도 적음.
-> /docs/full/tables/하4/t51_viewer_check.csv·md, t51_building_classes.csv·md, t51_t42_sum_check.json. 사용: JR_STAGE=full run.sh j59b_viewer_check.py"""
from jr_common import *
import pandas as pd, base64, re
from scipy.spatial import cKDTree
import j11_tables as J11
import j59_viewer_v6 as V6
SUB = '하4'; JUD = V6.JUD; HD = JR/'ha2'; VD = V6.VD; TOL_A = .1; TOL_D = .01
OLD = ['일치', '변화', '신규', '미관측', '오관측', '옛 면']; NEW = ['두 자료', '영상', '영상(새 면)', '사전 정보(영상 없음)', '사전 정보(영상 틀림)']
JN = {0: '두 자료', 1: '영상', 4: '영상(새 면)', 2: '사전 정보(영상 없음)', 3: '사전 정보(영상 틀림)'}; J42 = {0: '일치', 1: '변화', 4: '신규', 2: '미관측', 3: '오관측'}
def dec(s, dt): return np.frombuffer(base64.b64decode(s), dtype=dt)
def viewer(name):
    h = (VD/f'{name}.html').read_text(); meta = json.loads(re.search(r'<script type="application/json" id="meta">(.*?)</script>', h, re.S).group(1)); data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', h, re.S).group(1))
    X = dict(c=dec(data['c'], '<f4').reshape(-1, 3), j=dec(data['j'], np.uint8), k=dec(data['k'], np.uint8), nm=dec(data['nm'], '<u2'), o15=dec(data['o15'], '<u2'), o30=dec(data['o30'], '<u2'), dm=dec(data['dm'], '<f4'), sg=dec(data['sg'], '<f4'), nl=dec(data['nl'], '<u2'),
             pc=dec(data['pc'], '<f4').reshape(-1, 3), gt=dec(data['gt'], '<u2').reshape(-1, 3))
    if 'als' in data: X['als'] = dec(data['als'], '<u2').reshape(-1, 3)
    text = re.sub(r'<script type="(text/plain|application/json)" id="(threesrc|data)">.*?</script>', '', h, flags=re.S); return meta, X, text
def main():
    T = Timer(); Bsc = sorted(buildings(JS)); bpos = {b: i for i, b in enumerate(Bsc)}; nb = len(Bsc); TG = V6.targets(); rows = []; cls_rows = []; sumchk = {}
    t49 = pd.read_csv(TD/'하2'/'t49_figure_buildings.csv'); g49 = t49[t49.role.str.startswith('고름')]; B = json.loads((HD/'bmetrics.json').read_text()); smed = B['sigma_right_median_LoD2_roof_015']
    t42 = pd.read_csv(TD/'하'/'t42_error_source.csv'); metas = {}
    for prior in PRIORS:
        todo = [x for x in TG if x[1] == prior]
        if not todo: continue
        pj = loadz(JR/'pieces'/f'{prior}__{JUD}.npz', ['building', 'sigma', 'c']); pbi = pd.Series(pj['building']).map(bpos).fillna(-1).astype(int).to_numpy()
        z = np.load(JR/'eval_v2'/f'{prior}__{JUD}.npz', mmap_mode='r'); t = {k: np.asarray(z['t_' + k]) for k in ['dist', 'case', 'judg', 'kind', 'piece']}; obs = np.load(J11.OD/f'10__{prior}__{JUD}.npz')['obs05']
        bi = pbi[t['piece']]; m = obs & (t['case'] != 5) & np.isfinite(t['dist']) & (bi >= 0); d = np.nan_to_num(t['dist'], nan=np.inf)
        # 모든 건물 합 = t42(0.15 m, 판단 분류 넓이)
        for kk, sn in [(1, '지붕'), (2, '벽')]:
            dn = f'{PN[prior]} {sn}'; r = t42[(t42.data == dn) & np.isclose(t42.tau, .15)]
            for q, nm_ in J42.items():
                mine = float((m & (t['kind'] == kk) & (t['judg'] == q)).sum()/400); ref = float(r[f'{nm_}_m2'].sum()); sumchk[f'{dn}|{JN[q]}'] = dict(all_buildings_m2=mine, t42_m2=ref, equal=bool(abs(mine - ref) < TOL_A))
        for bid, _, why, lk, f49, d49 in todo:
            name = f"{bid.replace('DEBY_LOD2_', '')}_{PN[prior].replace(' ', '')}"; meta, X, text = viewer(name); metas[bid] = meta; mb = m & (bi == bpos[bid])
            E = {}; V = {}
            for kk, sn in [(1, '지붕'), (2, '벽'), (0, '모두')]:
                km = mb & ((t['kind'] == kk) if kk else True)
                for q in JN: E[f'{sn}|{JN[q]}'] = float((km & (t['judg'] == q)).sum()/400)
                for tau in (.15, .30): E[f'{sn}|맞음{tau}'] = float((km & (d <= tau)).sum()/400); E[f'{sn}|틀림{tau}'] = float((km & (d > tau)).sum()/400)
                for cs, cn in [(0, '일치'), (1, '변화'), (10, '신규'), (3, '미관측'), (2, '오관측'), (4, '둘 다 틀림')]:
                    for q in JN:
                        a = float((km & (t['case'] == cs) & (t['judg'] == q)).sum()/400)
                        if a > 0 and kk: cls_rows.append(dict(building=bid, prior=PN[prior], surface=sn, truth_case=cn, judgement=JN[q], area_m2=a))
            vk = X['k']; vj = np.array([V6.JORD[x] for x in X['j']]); nmv = X['nm'].astype(float)
            for kk, sn in [(1, '지붕'), (2, '벽'), (0, '모두')]:
                sel = (vk == kk) if kk else np.ones(len(vk), bool)
                for q in JN: V[f'{sn}|{JN[q]}'] = float(nmv[sel & (vj == q)].sum()/400)
                for tau, o in ((.15, X['o15']), (.30, X['o30'])): V[f'{sn}|맞음{tau}'] = float(o[sel].sum()/400); V[f'{sn}|틀림{tau}'] = float((nmv - o)[sel].sum()/400)
            # 0·2 분류 구성과 넓이(지붕·벽 따로)
            kinds_e = sorted(k_ for k_, v in E.items() if v > 0 and k_.split('|')[1] in NEW and not k_.startswith('모두')); kinds_v = sorted(k_ for k_, v in V.items() if v > 0 and k_.split('|')[1] in NEW and not k_.startswith('모두'))
            rows.append(dict(building=bid, prior=PN[prior], item='0 분류 구성', expected='; '.join(kinds_e), viewer='; '.join(kinds_v), match=kinds_e == kinds_v, note='기대 = 채점 파일에서 t42 정의로 그 건물만 셈'))
            dif = {k_: abs(E[k_] - V[k_]) for k_ in E if k_.split('|')[1] in NEW}; mx = max(dif.values())
            rows.append(dict(building=bid, prior=PN[prior], item='2 분류 넓이', expected='; '.join(f"{k_} {E[k_]:,.2f}" for k_ in E if k_.split('|')[1] in NEW and E[k_] > 0 and not k_.startswith('모두')),
                             viewer='; '.join(f"{k_} {V[k_]:,.2f}" for k_ in V if k_.split('|')[1] in NEW and V[k_] > 0 and not k_.startswith('모두')), match=mx <= TOL_A, note=f'최대 차이 {mx:.4f} m²'))
            # 1 이름
            names = [x['name'] for x in meta['judg_colours']]; old_in = [w for w in OLD if w in text.replace('사전 정보 면', '').replace('LoD2 면', '')]
            rows.append(dict(building=bid, prior=PN[prior], item='1 분류 이름', expected=', '.join(NEW), viewer=', '.join(names), match=(names == [JN[q] for q in V6.JORD]) and not old_in, note=f"뷰어 글에 남은 이전 이름: {', '.join(old_in) or '없음'}"))
            # 3 맞음·틀림
            mx3 = max(abs(E[k_] - V[k_]) for k_ in E if '맞음' in k_ or '틀림' in k_); exp3 = f"모두 0.15 m 맞음 {E['모두|맞음0.15']:,.2f}·틀림 {E['모두|틀림0.15']:,.2f}, 0.30 m 맞음 {E['모두|맞음0.3']:,.2f}·틀림 {E['모두|틀림0.3']:,.2f}"
            vw3 = f"모두 0.15 m 맞음 {V['모두|맞음0.15']:,.2f}·틀림 {V['모두|틀림0.15']:,.2f}, 0.30 m 맞음 {V['모두|맞음0.3']:,.2f}·틀림 {V['모두|틀림0.3']:,.2f}"; ok3 = mx3 <= TOL_A; note3 = f'지붕·벽·모두 최대 차이 {mx3:.4f} m²'
            if lk in ('fig43', 'fig47'):
                v49 = float(g49[(g49.figure == f49) & (g49.data == d49) & (g49.building == bid)].value.iloc[0]); vl = float(X['nl'].astype(float).sum()/400)
                exp3 += f"; 손실(t49) {v49:,.4f}"; vw3 += f"; 손실 {vl:,.4f}"; ok3 &= abs(v49 - vl) <= TOL_A; note3 += f", 손실 = {meta['loss']['rule']}"
            if bid in B['buildings'] and prior == 'LoD2':
                i_ = B['buildings'].index(bid); bn, bo = B['metrics']['LoD2|모두|P015_n'][i_]/400, B['metrics']['LoD2|모두|P015_ok'][i_]/400; ok3 &= abs(bn - (E['모두|맞음0.15'] + E['모두|틀림0.15'])) <= TOL_A and abs(bo - E['모두|맞음0.15']) <= TOL_A; note3 += f'; bmetrics(묶음 하2) 잴 수 있는 {bn:,.2f}·맞음 {bo:,.2f} 와도 대조'
            if f49 == 'fig46_overview':
                v46 = float(g49[(g49.figure == f49) & (g49.building == bid)].value.iloc[0]); ok_c = E['모두|맞음0.15']; note3 += f'; t49 판단 F {v46:.2f} %(이 점검은 넓이만)'
            rows.append(dict(building=bid, prior=PN[prior], item='3 맞음·틀림 넓이', expected=exp3, viewer=vw3, match=bool(ok3), note=note3))
            # 4 세기
            stv = (X['k'] == 1) & (X['sg'] >= 0) & (X['sg'] < meta['sigma_strong_m']) & (X['nm'].astype(int) - X['o15'].astype(int) > 0); sva = float((X['nm'].astype(float) - X['o15'])[stv].sum()/400)
            if lk == 'fig48':
                v49 = float(g49[(g49.figure == f49) & (g49.building == bid)].value.iloc[0]); rows.append(dict(building=bid, prior=PN[prior], item='4 세기', expected=f'{v49:,.2f} m²(t49), 임계 {smed:.4f} m', viewer=f'{sva:,.2f} m², 임계 {meta["sigma_strong_m"]:.4f} m', match=abs(v49 - sva) <= TOL_A and meta['sigma_strong_m'] == smed, note='세기 층 = 지붕에서 틀림 점이 있고 σ < 임계인 패치(덧붙임 8 fig48b 와 같음)'))
            else:
                rows.append(dict(building=bid, prior=PN[prior], item='4 세기', expected=f'임계 {smed:.4f} m(모든 건물 같음)', viewer=f'임계 {meta["sigma_strong_m"]:.4f} m, 이 건물 {sva:,.2f} m²', match=meta['sigma_strong_m'] == smed, note='이 건물은 세기 기준값 없음, 같은 임계만 확인. 뷰어 세기 층은 색 띠 대신 임계 하나'))
            # 5 좌표
            lo = np.array(meta['lo_local']); ii = np.flatnonzero(pj['building'] == bid); csrc = pj['c'][ii].astype(np.float64); cv = X['c'].astype(np.float64) + lo; dpos = float(np.abs(cv - csrc).max())
            gtv = X['gt']/65535.*np.array(meta['ext']) + np.array(meta['qlo']) + lo; ok5 = dpos <= TOL_D
            mz = X['nm'] >= 4; dg = cKDTree(gtv).query(cv[mz])[0]; dpr = cKDTree(X['pc'].astype(np.float64) + lo).query(cv[mz])[0]; ov = f'잴 수 있는 패치 중앙 → 가장 가까운 참값 점(뷰어에 실은 점) {np.median(dg):.3f} m, → 사전 정보 패치 {np.median(dpr):.3f} m'
            if 'als' in X: da = cKDTree(X['als']/65535.*np.array(meta['ext']) + np.array(meta['qlo']) + lo).query(cv[mz])[0]; ov += f', → 항공 LiDAR 점 {np.median(da):.3f} m'
            # 패치 세 개: 거리 평균 = 채점 파일(잴 수 있는 목표 점의 거리 평균)
            meas_i = np.flatnonzero(X['nm'] >= 4); rg = np.random.default_rng(20261130); pick3 = [int(meas_i[np.argmax(X['dm'][meas_i])]), int(meas_i[np.argmin(X['dm'][meas_i])]), int(rg.choice(meas_i))]
            pp = ii[pick3]; mm_ = m & np.isin(t['piece'], pp); sd = {int(p): float(t['dist'][mm_ & (t['piece'] == p)].mean()) for p in pp}
            d3 = [(int(i), float(X['dm'][i]), sd[int(ii[i])]) for i in pick3]; ok5 &= all(abs(a - b) <= TOL_D for _, a, b in d3)
            ep = (cv[pick3] + np.array(meta['local_origin_epsg25832']))
            rows.append(dict(building=bid, prior=PN[prior], item='5 좌표', expected=f"위치 차이 ≤ 0.01 m; 거리(채점 파일) {', '.join(f'{b:.4f}' for _, _, b in d3)} m", viewer=f"위치 최대 차이 {dpos:.5f} m; 거리(뷰어) {', '.join(f'{a:.4f}' for _, a, _ in d3)} m; 패치 {[i for i, _, _ in d3]} EPSG:25832 {np.round(ep, 2).tolist()}",
                             match=bool(ok5), note=f'모든 층 같은 지역 좌표(EPSG:25832 − {meta["local_origin_epsg25832"]}); {ov}'))
            # 6 색
            jc = [x['c'] for x in meta['judg_colours']]; ok6 = meta['right'].upper() == '#3FC1D9' and meta['wrong'].upper() == '#A8202E' and len(set(jc)) == 5
            rows.append(dict(building=bid, prior=PN[prior], item='6 색', expected='맞음 #3FC1D9, 틀림 #A8202E, 다섯 분류 서로 다른 색', viewer=f"맞음 {meta['right']}, 틀림 {meta['wrong']}, " + ', '.join(f"{x['name']} {x['c']}" for x in meta['judg_colours']), match=bool(ok6), note='분류 색 = 덧붙임 7·8 그림(fig43·fig47)의 같은 이름 색'))
            jprogress(f'묶음 하4 t51 {bid} {PN[prior]} 점검 {T.s():.0f} s')
        del t, z
    df = pd.DataFrame(rows); df['item_no'] = df.item.str[0].astype(int); df = df.sort_values(['building', 'item_no'], kind='stable').drop(columns='item_no')
    write(SUB, 't51_viewer_check', df, '판단 결과 3D 뷰어 viewer_v6(151동 판, 설정 1 판단) 점검: 다섯 건물 x 항목 0~6. 기대 = 채점 파일(eval_v2)에서 t42 정의(잴 수 있는 목표 점/400)로 건물마다 셈·t49·bmetrics, 뷰어 = HTML 에 박힌 자료를 풀어 뷰어와 같은 셈. 넓이 허용 0.1 m², 좌표·거리 1 cm')
    write(SUB, 't51_building_classes', pd.DataFrame(cls_rows), '점검 다섯 건물의 t42 정의 분류 구성: 참값 분류 x 판단 분류 잴 수 있는 넓이(목표 점/400, 지붕·벽)')
    v5 = {}
    for b in ['4906965', '60042']:
        for pn in ['LoD2', '항공LiDAR']:
            j5 = json.loads((FG.parent.parent/'figures'/'차'/'viewer_v5'/f'더한건물_{b}_{pn}.json').read_text()) if (FG.parent.parent/'figures'/'차'/'viewer_v5'/f'더한건물_{b}_{pn}.json').exists() else None
            if j5: v5[f'{b}|{pn}'] = dict(zip(['일치', '변화', '신규', '미관측', '오관측'], j5['areas']['1']['judg']))
    dump(TD/SUB/'t51_t42_sum_check.json', dict(at=now(), all_buildings_vs_t42=sumchk, all_equal=all(v['equal'] for v in sumchk.values()), viewer_v5_added_judg_m2=v5, all_items_pass={b: bool(df[df.building == b].match.all()) for b in df.building.unique()}, scientific_verdict=None))
    print(df[['building', 'prior', 'item', 'match']].to_string()); print('t42 합', all(v['equal'] for v in sumchk.values())); jprogress(f'묶음 하4 t51 끝 {T.s():.0f} s')
if __name__ == '__main__': main()
