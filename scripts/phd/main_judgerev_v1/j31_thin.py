"""묶음 카 1.2: 참값 건물 점 솎기(5 cm 정육면체 칸마다 칸 중심에 가장 가까운 점 하나, 같으면 앞 차례)와 밀도(솎기 전·후).
참값 건물 점은 평가 파일(g_*)과 같은 차례로 다시 펼침(j5_eval.gt_site 의 bpt, 지역 차례 = 평가 차례): 점 수·면 종류·지역이 평가 파일과 같은지 확인.
솎기 간격 = 본 5 cm(S), 민감도 2.5·10 cm(S). -> /out/jr/eval_v6/thin_<scope>.npz(xyz f4, kind, site, keep_0050·0025·0100), 표 카/t34_gt_density. 사용: run.sh j31_thin.py"""
from jr_common import *
from scipy.spatial import cKDTree
import pandas as pd
import j5_eval as J5
import j11_tables as J11
E6 = json.loads((CJ/'judgerev_v1_eval_v1.json').read_text()); assert sha(CJ/'judgerev_v1_eval_v1.json') == json.loads((CJ/'judgerev_v1_eval_v1.lock.json').read_text())['config_sha256'], 'eval v1 config changed after lock'
OD = JR/'eval_v6'; OD.mkdir(parents=True, exist_ok=True); SUB = '카'
SP = [E6['thin_spacing_m'][0]] + list(E6['sensitivity']['thin_spacing_m'][0]); RD = E6['density_radius_m'][0]; NS = E6['density_sample'][0]
def tag(s): return f'{int(round(s*1000)):04d}'
def thin(X, s):
    k = np.floor(X/s).astype(np.int64); c = (k + .5)*s; d2 = ((X - c)**2).sum(1)
    kk = (k[:, 0] - k[:, 0].min())*(1 << 42) + (k[:, 1] - k[:, 1].min())*(1 << 21) + (k[:, 2] - k[:, 2].min())
    o = np.lexsort((np.arange(len(X)), d2, kk)); first = np.r_[True, kk[o][1:] != kk[o][:-1]]; keep = np.zeros(len(X), bool); keep[o[first]] = True
    return keep, kk
def density(X, centres):
    t = cKDTree(X); n = t.query_ball_point(centres, RD, return_length=True, workers=24); return n/(np.pi*RD**2)
def main():
    T = Timer(); chk = dict(at=now(), scientific_verdict=None, config_sha256=sha(CJ/'judgerev_v1_eval_v1.json'), spacings_m=SP); rows = []; rng = np.random.default_rng(E6['seed'][0])
    Bf = buildings('full')
    for scope in J11.SC:
        if scope == '10': SB, B = J5.sites_of_scope()
        else: add = json.loads((JR/'cases_added.json').read_text())['added']; B = {b: Bf[b] for b in add}; SB = {b.replace('DEBY_LOD2_', ''): [b] for b in add}
        XS, KS, SS, keeps, dups = [], [], [], {s: [] for s in SP}, []
        for site, blds in SB.items():
            t0 = T.s(); G = J5.gt_site(blds, B); b = G['bpt']; X = G['xyz'][b].astype(np.float64); kind = np.where(G['normal'][b][:, 2] > .5, 1, 2).astype(np.int8); del G
            _, fi = np.unique(X, axis=0, return_index=True); kd = np.zeros(len(X), bool); kd[fi] = True; dups.append(kd)
            for s in SP:
                keep, kk = thin(X, s); keeps[s].append(keep)
                if s == SP[0]: chk[f'{scope}|{site}|one_per_cell_{tag(s)}'] = bool(len(np.unique(kk[keep])) == keep.sum() == len(np.unique(kk)))
            ci = rng.choice(len(X), min(NS, len(X)), replace=False); dens_b = density(X, X[ci]); k0 = keeps[SP[0]][-1]; Xk = X[k0]; cj = rng.choice(len(Xk), min(NS, len(Xk)), replace=False); dens_a = density(Xk, Xk[cj])
            for kk_, sn in [(1, '지붕'), (2, '벽')]:
                mb = kind[ci] == kk_; ma = kind[k0][cj] == kk_; r = dict(scope=J11.SCN[scope], site=site, surface=sn, points_before=int((kind == kk_).sum()), points_after=int((kind[k0] == kk_).sum()))
                for nm, d in [('before', dens_b[mb]), ('after', dens_a[ma])]:
                    q = np.percentile(d, [5, 50, 95]) if len(d) else [np.nan]*3; r.update({f'{nm}_p05': q[0], f'{nm}_median': q[1], f'{nm}_p95': q[2], f'{nm}_p95_over_p05': q[2]/q[0] if len(d) and q[0] > 0 else np.nan})
                for s in SP[1:]: r[f'points_after_{tag(s)}'] = int((kind[keeps[s][-1]] == kk_).sum())
                r['points_unique'] = int((kind[kd] == kk_).sum()); r['duplicate_pct'] = 100*(1 - r['points_unique']/max(r['points_before'], 1)); r['thin_kept_but_duplicate'] = int((kind[k0 & ~kd] == kk_).sum())
                rows.append(r)
            XS.append(X.astype(np.float32)); KS.append(kind); SS.append(np.full(len(X), site)); print('THIN', scope, site, len(X), int(k0.sum()), round(T.s() - t0), flush=True)
        X = np.concatenate(XS); kind = np.concatenate(KS); site = np.concatenate(SS)
        for prior in PRIORS:  # 평가 파일과 같은 차례인지
            for f in sorted(J11.SC[scope].glob(f'{prior}__*.npz'))[:3]:
                z = np.load(f, mmap_mode='r'); gk = np.asarray(z['g_kind']); gs = np.asarray(z['g_site'])
                chk[f'{scope}|{f.name}|order_same'] = bool(len(gk) == len(X) and np.array_equal(gk, kind) and np.array_equal(gs.astype(str), site.astype(str)))
        savez(OD/f'thin_{scope}.npz', xyz=X, kind=kind, site=site, **{f'keep_{tag(s)}': np.concatenate(keeps[s]) for s in SP}, keep_dedup=np.concatenate(dups))
        # 솎은 점이 원래 점의 부분 = 마스크이므로 늘 참; 칸마다 하나 이하 = 위 one_per_cell
    d = pd.DataFrame(rows); write(SUB, 't34_gt_density', d, f'1.2 참값 건물 점 밀도(1 m²당 = 반지름 {RD} m 공 안 점 수 ÷ π{RD}², 지역마다 표본 {NS:,}점), 솎기 전(before)·5 cm 솎은 뒤(after). 5·50·95 백분위, p95/p05 = 흩어짐. points_after_0025·0100 = 민감도 간격 남은 점 수. points_unique = 좌표가 같은 점을 하나로 친 수(구역 파일 가장자리 겹침으로 같은 점이 두 번 이상 들어감), duplicate_pct = 겹친 점 %, thin_kept_but_duplicate = 5 cm 솎은 점 가운데 앞 차례에 같은 좌표가 있는 점')
    chk['seconds'] = T.s(); dump(TD/SUB/'checks_thin.json', chk); jprogress(f"묶음 카 1.2 솎기·밀도 끝: 차례 같음 {all(v for k, v in chk.items() if k.endswith('order_same'))}, 칸마다 하나 {all(v for k, v in chk.items() if 'one_per_cell' in k)}, {T.s():.0f} s"); print(json.dumps(jsafe(chk), ensure_ascii=False)[:1500])
if __name__ == '__main__': main()
