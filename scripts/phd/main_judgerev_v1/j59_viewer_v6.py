"""묶음 하4(덧붙임 9) 판단 결과 3D 뷰어 viewer_v6: 151동 판(설정 1 판단, 문서 표 t42·t49 와 같은 판)에서 점검 다섯 건물을 만듦.
viewer_v5(묶음 차, 10동 판)는 그대로 둠. 그 판의 '더한 건물' 두 동은 10동 판 사전 정보 판정 파일(column/judge_*.npz)에 사전 정보 패치가 없어 영상 경로 조각만 남았음(issues.md).
조각마다: 판단 분류, 잴 수 있는 목표 점 수(규칙 B: 관측·정답 있음·거리 있음), 0.15·0.30 m 안 점 수, 거리 평균, σ, 면 종류, 손실 지표 점 수.
넓이 = 잴 수 있는 목표 점 수 / 400(t42·t49 와 같은 셈). 패치 맞음·틀림 색 = 패치 규칙 B(잴 수 있는 점 4개 이상, τ 안 절반 이상).
좌표 = 지역 좌표(EPSG:25832 − [690953, 5336071, 604]), 조각 좌표는 lo 를 뺀 float32, 참값·사전 정보 점은 상자 안 16비트.
-> /docs/full/figures/하4/viewer_v6/. 사용: JR_STAGE=full run.sh j59_viewer_v6.py"""
from jr_common import *
import pandas as pd, base64
import j58a_ha2_select as J58A
SUB = '하4'; VD = FG/SUB/'viewer_v6'; VD.mkdir(parents=True, exist_ok=True); HD = JR/'ha2'; JUD = J58A.JUD
ORIGIN = [690953.0, 5336071.0, 604.0]
JNEW = {0: '두 자료', 1: '영상', 4: '영상(새 면)', 2: '사전 정보(영상 없음)', 3: '사전 정보(영상 틀림)'}; JORD = [0, 1, 4, 2, 3]
JCOL = {0: '#4C9F70', 1: '#E39B2B', 4: '#8E6BBF', 2: '#9BB7D4', 3: '#C2577A'}   # 덧붙임 7 그림(fig43·fig47)의 같은 이름 색
H2 = json.loads((CJ/'judgerev_v1_ha2_v1.json').read_text()); COL = H2['colors'][0]; RIGHT, WRONG = COL['right'], COL['wrong']; NOMEAS = '#E6E6E6'; STRONG_OTHER = '#BDBDBD'
PRIOR_C, GT_C, ALS_C = '#9A9894', '#2C2C2A', '#8C8C8C'
def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def tile_pts(tiles, name, box, cap, rng):
    out = []
    for tl in tiles:
        f = WI/'points'/tl/f'{name}_xyz.npy'
        if not f.exists(): continue
        X = np.load(f, mmap_mode='r'); x0, x1, y0, y1 = tile_core(tl)
        for s0 in range(0, len(X), 20_000_000):
            q = np.asarray(X[s0:s0 + 20_000_000], np.float64); m = (q[:, 0] >= max(x0, box[0])) & (q[:, 0] < min(x1, box[3])) & (q[:, 1] >= max(y0, box[1])) & (q[:, 1] < min(y1, box[4])) & (q[:, 2] >= box[2]) & (q[:, 2] < box[5]); out.append(q[m])
    X = np.concatenate(out) if out else np.empty((0, 3)); n0 = len(X)
    return (X[np.sort(rng.choice(n0, cap, replace=False))] if cap and n0 > cap else X), n0

def targets():
    t49 = pd.read_csv(TD/'하2'/'t49_figure_buildings.csv'); g = t49[t49.role.str.startswith('고름')]
    b46 = g[g.figure == 'fig46_overview'].building.iloc[0]
    return [  # (건물, 사전 정보, 문서에서의 쓰임, 손실 지표 키, t49 그림, t49 자료)
        (b46, 'LoD2', '판단 F 중앙값(fig46)', None, 'fig46_overview', 'LoD2'),
        ('DEBY_LOD2_108580336', 'LoD2', '참값 영상·판단 사전 정보(영상 틀림)·0.30 m 밖(fig43 LoD2 지붕)', 'fig43', 'fig43_change_reverted', 'LoD2 지붕'),
        ('DEBY_LOD2_4906975', 'LoD2', '참값 사전 정보(영상 틀림)·판단 영상·0.30 m 밖(fig47 LoD2 지붕)', 'fig47', 'fig47_misobs_passed', 'LoD2 지붕'),
        ('DEBY_LOD2_4906965', 'LoD2', '틀림(0.15 m 밖)·σ < 0.034 m(fig48 LoD2 지붕)', 'fig48', 'fig48_strength_map', 'LoD2 지붕'),
        ('DEBY_LOD2_60042', 'ALS', '항공 LiDAR 벽에서 판단이 버린 참값 벽(fig42)', None, 'fig42_als_wall', '항공 LiDAR 벽')]

def main():
    T = Timer(); Bf = buildings('full'); smed = json.loads((HD/'bmetrics.json').read_text())['sigma_right_median_LoD2_roof_015']; tpl = (Path(__file__).resolve().parent/'viewer_v6.html').read_text()
    three = Path('/repo/src/apps/gs3d_4way_viewer/build/three.module.min.js').read_text(); idx_ = []; TG = targets(); cache = {}
    for prior in PRIORS:
        todo = [x for x in TG if x[1] == prior]
        if not todo: continue
        pj = loadz(JR/'pieces'/f'{prior}__{JUD}.npz'); t, _ = J58A.tl(prior, JUD, ['dist', 'case', 'judg', 'kind', 'piece']); meas = t['meas']; d = t['d']; pc_n = len(pj['c'])
        P = loadz(inp('patches', prior=prior), ['centre', 'normal', 'tangent1', 'prior_height_m', 'building']); jprogress(f'묶음 하4 viewer_v6 {prior} 읽기 {T.s():.0f} s')
        for bid, _, why, lk, f49, d49 in todo:
            mb = pj['building'] == bid; ii = np.flatnonzero(mb); pos = -np.ones(pc_n, np.int64); pos[ii] = np.arange(len(ii))
            tp = pos[t['piece']]; tm = meas & (tp >= 0); k = tp[tm]; nP = len(ii)
            cnt = lambda w: np.bincount(k, weights=w.astype(np.float64), minlength=nP)
            nm = cnt(np.ones(tm.sum())); o15 = cnt(d[tm] <= .15); o30 = cnt(d[tm] <= .30); dsum = np.bincount(k, weights=np.where(np.isfinite(t['dist'][tm]), t['dist'][tm], 0.), minlength=nP)
            dm = np.where(nm > 0, dsum/np.maximum(nm, 1), np.nan); kind = pj['kind'][ii]; sg = pj['sigma'][ii].astype(np.float64); jg = pj['judg'][ii]
            if lk == 'fig43': fl = (t['case'][tm] == 1) & (t['judg'][tm] == 3) & (t['kind'][tm] == 1) & (d[tm] > .30)
            elif lk == 'fig47': fl = (t['case'][tm] == 2) & (t['judg'][tm] == 1) & (t['kind'][tm] == 1) & (d[tm] > .30)
            elif lk == 'fig48': fl = (t['kind'][tm] == 1) & (d[tm] > .15) & (np.nan_to_num(sg[k], nan=np.inf) < smed)
            else: fl = np.zeros(tm.sum(), bool)
            nloss = cnt(fl)
            c = pj['c'][ii].astype(np.float64); lo = np.floor(c.min(0)) - 1; hi = c.max(0) + 1
            pm = (P['building'] == bid) & np.isfinite(P['prior_height_m']) & np.isfinite(P['normal']).all(1); pb = P['centre'][pm] + P['prior_height_m'][pm][:, None]*P['normal'][pm]
            box = np.r_[lo - 2, hi + 2]; rng = np.random.default_rng([20261130, PRIORS.index(prior), nP]); tiles = Bf[bid]['tiles']
            gt, ngt = tile_pts(tiles, 'gt', box, 400000, rng); ext = np.maximum(hi - lo + 4, 1e-3); ql = lo - 2; q16 = lambda X: np.clip(np.round((X - ql)/ext*65535), 0, 65535).astype('<u2')
            if prior == 'ALS': als, nals = tile_pts(tiles, 'als', box, 300000, rng)
            # 손실 자리: 손실 점이 가장 많은 2 m 칸의 가운데(덧붙임 7 그림과 같은 고르기)
            spot = None
            if nloss.sum() > 0:
                kk = np.floor(c[:, :2]/2.).astype(np.int64); uq, inv = np.unique(kk, axis=0, return_inverse=True); s = np.bincount(inv.ravel(), weights=nloss, minlength=len(uq)); j = int(np.argmax(s)); spot = (c[inv.ravel() == j]*nloss[inv.ravel() == j, None]).sum(0)/s[j]
            data = dict(c=b64((c - lo).astype('<f4')), n=b64(np.round(pj['n'][ii]*127).astype('i1')), t1=b64(np.round(np.nan_to_num(pj['t1'][ii])*127).astype('i1')),
                        j=b64(np.array([JORD.index(int(x)) for x in jg], np.uint8)), k=b64(kind.astype(np.uint8)), nm=b64(nm.astype('<u2')), o15=b64(o15.astype('<u2')), o30=b64(o30.astype('<u2')),
                        dm=b64(np.nan_to_num(dm, nan=-1).astype('<f4')), sg=b64(np.nan_to_num(sg, nan=-1).astype('<f4')), nl=b64(nloss.astype('<u2')),
                        pc=b64((pb - lo).astype('<f4')), pn=b64(np.round(P['normal'][pm]*127).astype('i1')), pt1=b64(np.round(np.nan_to_num(P['tangent1'][pm])*127).astype('i1')), gt=b64(q16(gt)))
            if prior == 'ALS': data['als'] = b64(q16(als))
            name = f"{bid.replace('DEBY_LOD2_', '')}_{PN[prior].replace(' ', '')}"
            meta = dict(title=f"{bid.replace('DEBY_LOD2_', '')} · {PN[prior]} · 판단(설정 1)", building=bid, prior=prior, prior_name=PN[prior], why=why, plan=JUD, crs='EPSG:25832', local_origin_epsg25832=ORIGIN,
                        lo_local=lo.tolist(), qlo=(ql - lo).tolist(), ext=ext.tolist(), bbox=np.r_[c.min(0) - lo, c.max(0) - lo].tolist(), sigma_strong_m=smed, area_per_point_m2=1/400, patch_half_m=.125,
                        judg_colours=[dict(name=JNEW[q], c=JCOL[q]) for q in JORD], right=RIGHT, wrong=WRONG, nomeas=NOMEAS, strong_other=STRONG_OTHER, prior_colour=PRIOR_C, truth_colour=GT_C, als_colour=ALS_C,
                        loss=dict(key=lk, rule={'fig43': '참값 영상·판단 사전 정보(영상 틀림)·지붕·0.30 m 밖', 'fig47': '참값 사전 정보(영상 틀림)·판단 영상·지붕·0.30 m 밖', 'fig48': '지붕·0.15 m 밖·σ < 중앙값'}.get(lk), spot=(spot - lo).tolist() if spot is not None else None),
                        t49=dict(figure=f49, data=d49), points=dict(truth_total=ngt, truth_shown=len(gt), **(dict(als_total=nals, als_shown=len(als)) if prior == 'ALS' else {})), prior_patches=int(pm.sum()), pieces=nP)
            html = tpl.replace('/*THREE*/', three).replace('/*META*/', json.dumps(meta, ensure_ascii=False)).replace('/*DATA*/', json.dumps(data)); (VD/f'{name}.html').write_text(html)
            dump(VD/f'{name}.json', dict(at=now(), file=f'{name}.html', mb=(VD/f'{name}.html').stat().st_size/1e6, **{k_: v for k_, v in meta.items()}, scientific_verdict=None))
            idx_.append(dict(file=f'{name}.html', building=bid, prior=PN[prior], why=why, pieces=nP)); print('VIEW', name, nP, round(T.s()), flush=True)
        del t, pj
    dump(VD/'index.json', dict(at=now(), files=idx_, scientific_verdict=None))
    rows = ''.join(f"<li><a href='{e['file']}'>{e['building'].replace('DEBY_LOD2_', '')} · {e['prior']}</a> — {e['why']}</li>" for e in idx_)
    (VD/'index.html').write_text(f"<!doctype html><meta charset=utf-8><title>viewer_v6</title><body style='font:14px sans-serif'><h3>판단 결과 3D 뷰어 v6(151동 판, 설정 1 판단)</h3><ul>{rows}</ul></body>")
    jprogress(f'묶음 하4 viewer_v6 {len(idx_)}개 끝, {T.s():.0f} s')
if __name__ == '__main__': main()
