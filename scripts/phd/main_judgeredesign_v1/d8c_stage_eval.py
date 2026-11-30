"""7.2 t8(2단계)·t9(3단계) 평가. 참값은 여기 평가에만.
t8: '사전 정보가 없음' 표본점 가운데 건물로 분류한 것의 정밀도·재현율. 실제 건물의 점 = 3차원 0.15 m 안에 참값 건물 점(앞 작업 채점의 참값 건물 점 v1)이 있는 MVS 표본점.
t9: 1~3단계 판정이 MVS 점군인 곳의 MVS 점(유의한 변화 있음 국소 표면 원통(첫 계산) 안 점 + 건물로 남은 표본점의 목표 원통 안 점) 가운데 제거한 점의 정밀도·재현율.
    실제로 틀린 점 = 참값 점(gt_xyz 솎지 않음)까지 3차원 거리 > τ.
-> tables/<나|다>/t8_new_building, t9_outlier, /out/jd/stage_eval_<prior>.npz. 사용: run.sh d8c_stage_eval.py"""
from jd_common import *
import pandas as pd
from scipy.spatial import cKDTree
import d7_score as D7
import d3_stage1 as D3
C = cfg(); M = C['m3c2']; R = M['diameter_m'][0]/2; H1 = M['half_length_first_m'][0]; SUB = '나' if JS == 'ga3' else '다'
def tkey(t, l): return t.astype(np.int64)*(1 << 32) + l.astype(np.int64)
def main():
    T = Timer(); SB, B = D7.sites_of_scope(); r8, r9 = [], []; MV = {}
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz'); S2 = loadz(JD/f'stage2_{prior}.npz'); VZ = loadz(JD/f'verdicts_{prior}.npz'); nw = len(Dz.get('new_xyz', [])); actual = np.zeros(nw, bool); hasgt = np.zeros(nw, bool)
        cnt = {tau: dict(rm_wrong=0, rm=0, wrong=0, pts=0) for tau in (0.15, 0.30)}
        for s, blds in SB.items():
            G = D7.gt_site(blds, B); Xb = G['xyz'][G['bpt']].astype(np.float64); tb = cKDTree(Xb)
            j = np.flatnonzero(np.isin(Dz['new_building'], blds)) if nw else np.zeros(0, int)
            if len(j): d, _ = tb.query(Dz['new_xyz'][j], distance_upper_bound=.15, workers=24); actual[j] = np.isfinite(d); hasgt[j] = True
            tiles = sorted({t for b in blds for t in B[b]['tiles']}); Gr = np.concatenate([np.load(WI/'points'/t/'gt_xyz.npy') for t in tiles]).astype(np.float64); tg = cKDTree(Gr); del G
            for b in blds:
                z = loadz(JD/'stage3_points'/f'{b}.npz'); X = np.empty((len(z['tile']), 3))
                for ti in np.unique(z['tile']):
                    mm = np.flatnonzero(z['tile'] == ti); loc = z['local'][mm]; o = np.argsort(loc); Xm = np.load(WI/'points'/D3.TILES[ti]/'mvs_a_xyz.npy', mmap_mode='r'); X[mm[o]] = np.asarray(Xm[loc[o]], np.float64)
                ii = np.flatnonzero((Dz['building'] == b) & (VZ['verdict|1~3단계'] == 1) & (Dz['calc'] == 1)); sel = np.zeros(len(X), bool)
                if len(ii): pr = jd('ids', X, np.c_[Dz['core'][ii], Dz['normal'][ii], np.full(len(ii), R), np.full(len(ii), H1)]); sel[np.unique(pr[:, 1])] = True
                if nw:
                    jn = np.flatnonzero((Dz['new_building'] == b) & VZ['new_in|1~3단계'])
                    if len(jn): pr = jd('ids', X, np.c_[Dz['new_xyz'][jn], Dz['new_normal'][jn], np.where(Dz['new_kind'][jn] == 1, .075, .125), np.full(len(jn), .15)]); sel[np.unique(pr[:, 1])] = True
                if not sel.any(): continue
                dg, _ = tg.query(X[sel], workers=24); rm = z['removed'][sel]
                for tau in (0.15, 0.30): w = dg > tau; c_ = cnt[tau]; c_['rm_wrong'] += int((rm & w).sum()); c_['rm'] += int(rm.sum()); c_['wrong'] += int(w.sum()); c_['pts'] += int(len(w))
            print('SE', prior, s, round(T.s()), flush=True)
        if nw:
            pred = S2['cls'] == 1; ev = hasgt & (S2['cls'] >= 0)
            for kn, km in [('지붕', Dz['new_kind'] == 1), ('벽', Dz['new_kind'] == 2), ('모두', np.ones(nw, bool))]:
                m = ev & km; tp = (pred & actual & m).sum()
                r8.append(dict(data=f'{PN[prior]} {kn}', samples=int(m.sum()), area_m2=0.0625*m.sum(), predicted_building=int((pred & m).sum()), actual_building=int((actual & m).sum()), true_positive=int(tp),
                               precision_pct=100*tp/max((pred & m).sum(), 1), recall_pct=100*tp/max((actual & m).sum(), 1), not_computed=int(((S2['cls'] < 0) & km).sum())))
        for tau, c_ in cnt.items(): r9.append(dict(data=PN[prior], tau_m=tau, points=c_['pts'], removed=c_['rm'], wrong=c_['wrong'], removed_and_wrong=c_['rm_wrong'], precision_pct=100*c_['rm_wrong']/max(c_['rm'], 1), recall_pct=100*c_['rm_wrong']/max(c_['wrong'], 1)))
        MV[prior] = dict(actual=actual)
        savez(JD/f'stage_eval_{prior}.npz', new_actual_building=actual, new_has_truth_site=hasgt)
    write('t8_new_building', pd.DataFrame(r8), "7.2 t8: 2단계. '사전 정보가 없음' 표본점(한 점 = 0.0625 m²) 가운데 건물로 분류한 것의 정밀도·재현율. 실제 건물 = 0.15 m 안 참값 건물 점", sub=SUB)
    write('t9_outlier', pd.DataFrame(r9), '7.2 t9: 3단계. 1~3단계 MVS 점군 판정 자리의 MVS 점(유의한 변화 있음 원통(첫 계산) + 건물 표본점 목표 원통) 가운데 제거한 점의 정밀도·재현율. 실제로 틀린 점 = 참값까지 3차원 거리 > τ', sub=SUB)
    progress(f'7.2 t8·t9 끝: {T.s():.0f} s')
if __name__ == '__main__': main()
