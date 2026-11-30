"""5절 3단계 MVS 점군 이상치 제거(Rusu 외 2008 통계적 이상치 제거). 참값 읽지 않음.
건물마다: 범위 = 그 건물 LoD2 패치 중심 XY 5 m 안 MVS 점 전부(솎지 않음). d_i = 가장 가까운 이웃 k 개 평균 거리, μ·s(표본 표준편차) -> d_i > μ + α s 제거.
그 뒤 MVS 점이 4개 이상인 국소 표면의 원통 평균을 제거한 점 없이 다시 셈(같은 계산·같은 원통), '사전 정보가 없음' 표본점의 목표 위치도 다시 셈(표본점이 제거되면 그 조각 없음).
-> /out/jd/stage3_points/<건물>.npz (tile, local, d, removed), /out/jd/stage3_<prior>.npz (detect 차례: n_sor, m_sor; new_removed, new_off_sor, new_n_sor). 사용: run.sh d5_stage3.py [sor|recompute]"""
from jd_common import *
from scipy.spatial import cKDTree
import d3_stage1 as D3
C = cfg(); S3 = C['stage3']; K = S3['k'][0]; AL = S3['alpha'][0]; M = C['m3c2']; R = M['diameter_m'][0]/2; H1 = M['half_length_first_m'][0]
PD = JD/'stage3_points'; PD.mkdir(parents=True, exist_ok=True)
def tkey(t, l): return t.astype(np.int64)*(1 << 32) + l.astype(np.int64)
def sor():
    B, site = scope_buildings(); PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); rec = {}; T = Timer()
    for b in sorted(B):
        f = PD/f'{b}.npz'
        if f.exists(): continue
        t0 = T.s(); c = PL['centre'][PL['building'] == b][:, :2]; ct = cKDTree(c); lo = c.min(0) - 5.5; hi = c.max(0) + 5.5
        tiles = [t for t in D3.TILES if (lambda q: q[0] <= hi[0] and q[1] >= lo[0] and q[2] <= hi[1] and q[3] >= lo[1])(tile_core(t))]
        def keep(q):
            m = (q[:, 0] >= lo[0]) & (q[:, 0] <= hi[0]) & (q[:, 1] >= lo[1]) & (q[:, 1] <= hi[1]); out = np.zeros(len(q), bool)
            if m.any(): d, _ = ct.query(q[m, :2], distance_upper_bound=5.0, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
            return out
        X, Tt, Ll = D3.load_region(tiles, keep); tr = cKDTree(X); d = np.empty(len(X), np.float32)
        for s in range(0, len(X), 2_000_000): dd, _ = tr.query(X[s:s+2_000_000], k=K + 1, workers=24); d[s:s+len(dd)] = dd[:, 1:].mean(1)
        mu = float(d.mean()); sd = float(d.std(ddof=1)); rem = d > mu + AL*sd
        savez(f, tile=Tt, local=Ll, d=d, removed=rem, mu=np.array(mu), s=np.array(sd)); rec[b] = dict(points=int(len(X)), removed=int(rem.sum()), mu=mu, s=sd, threshold=mu + AL*sd, seconds=round(T.s() - t0, 1))
        print('SOR', b, rec[b], flush=True)
    old = json.loads((JD/'stage3_records.json').read_text()) if (JD/'stage3_records.json').exists() else {}; old.update(jsafe(rec)); dump(JD/'stage3_records.json', old); progress(f'5절 3단계 이상치 제거 끝: 건물 {len(rec)}, 제거 점 {sum(r["removed"] for r in rec.values()):,} / {sum(r["points"] for r in rec.values()):,}')
def recompute():
    B, site = scope_buildings(); HMAX = json.loads((OUT/'hmax.json').read_text())['hmax_m']; PL = loadz(inp('patches', prior='LoD2'), ['centre', 'building']); T = Timer()
    rem = {b: (lambda z: np.sort(tkey(z['tile'][z['removed']], z['local'][z['removed']])))(loadz(PD/f'{b}.npz', ['tile', 'local', 'removed'])) for b in B}
    for prior in PRIORS:
        Dz = loadz(JD/f'detect_{prior}.npz'); n_sor = np.full(len(Dz['patch']), np.nan); m_sor = np.full(len(Dz['patch']), np.nan)
        nn_ = len(Dz['new_xyz']) if 'new_xyz' in Dz else 0; new_rm = np.zeros(nn_, bool); new_off = np.full(nn_, np.nan); new_n = np.full(nn_, np.nan)
        for gname in sorted(set(Dz['group'].tolist())):
            t0 = T.s(); gm = Dz['group'] == gname; blds = sorted(set(Dz['building'][gm].tolist()))
            gL = np.isin(PL['building'], blds); P2 = loadz(inp('patches', prior=prior), ['centre', 'building']); gP = np.isin(P2['building'], blds); cen = np.r_[PL['centre'][gL, :2], P2['centre'][gP, :2]]; ct = cKDTree(cen); lo = cen.min(0) - 8; hi = cen.max(0) + 8
            tiles = [t for t in D3.TILES if (lambda q: q[0] <= hi[0] and q[1] >= lo[0] and q[2] <= hi[1] and q[3] >= lo[1])(tile_core(t))]
            def keep(q):
                m = (q[:, 0] >= lo[0]) & (q[:, 0] <= hi[0]) & (q[:, 1] >= lo[1]) & (q[:, 1] <= hi[1]); out = np.zeros(len(q), bool)
                if m.any(): d, _ = ct.query(q[m, :2], distance_upper_bound=7.5, workers=24); out[np.flatnonzero(m)] = np.isfinite(d)
                return out
            W, Wt, Wl = D3.load_region(tiles, keep); Wk = tkey(Wt, Wl)
            for b in blds:
                okW = ~np.isin(Wk, rem[b]); Wb = W[okW]
                ii = np.flatnonzero(gm & (Dz['building'] == b) & (Dz['calc'] == 1))
                if len(ii): o = jd('cyl', Wb, np.c_[Dz['core'][ii], Dz['normal'][ii], np.full(len(ii), R), np.full(len(ii), H1)]); n_sor[ii] = o[:, 0]; m_sor[ii] = o[:, 1]
                i2 = np.flatnonzero(gm & (Dz['building'] == b) & (Dz['calc'] == 2))
                if len(i2):   # 두 번째 계산 원통: W + 원통이 지나는 칸의 점(d3 와 같은 고름), 제거한 점 뺌
                    co = Dz['core'][i2]; nr = Dz['normal'][i2]; tt = np.linspace(-HMAX, HMAX, int(2*HMAX/0.25) + 1); foot = (co[:, None, :2] + tt[None, :, None]*nr[:, None, :2]).reshape(-1, 2)
                    cells = np.unique(np.floor(foot/0.5).astype(np.int64), axis=0); cells = np.unique((cells[:, None, :] + np.array([[a, c] for a in (-1, 0, 1) for c in (-1, 0, 1)])[None]).reshape(-1, 2), axis=0); ck = cells[:, 0]*(1 << 24) + cells[:, 1]
                    flo = cells.min(0)*0.5 - 1; fhi = cells.max(0)*0.5 + 1; t2 = [t for t in D3.TILES if (lambda q: q[0] <= fhi[0] and q[1] >= flo[0] and q[2] <= fhi[1] and q[3] >= flo[1])(tile_core(t))]
                    def keep2(q):
                        m = (q[:, 0] >= flo[0]) & (q[:, 0] <= fhi[0]) & (q[:, 1] >= flo[1]) & (q[:, 1] <= fhi[1]); out = np.zeros(len(q), bool)
                        if m.any():
                            g = np.floor(q[m, :2]/0.5).astype(np.int64); jj = np.flatnonzero(m); inc = np.isin(g[:, 0]*(1 << 24) + g[:, 1], ck); out[jj[inc]] = True; out[jj[inc]] &= ~keep(q[jj[inc]])
                        return out
                    E, Et, El = D3.load_region(t2, keep2); okE = ~np.isin(tkey(Et, El), rem[b])
                    o = jd('cyl', np.r_[Wb, E[okE]], np.c_[co, nr, np.full(len(i2), R), np.full(len(i2), HMAX)]); n_sor[i2] = o[:, 0]; m_sor[i2] = o[:, 1]
                if nn_:
                    jn = np.flatnonzero((Dz['new_group'] == gname) & (Dz['new_building'] == b))
                    if len(jn):
                        new_rm[jn] = np.isin(tkey(Dz['new_tile'][jn], Dz['new_local'][jn]), rem[b]); rad = np.where(Dz['new_kind'][jn] == 1, .075, .125)
                        o = jd('cyl', Wb, np.c_[Dz['new_xyz'][jn], Dz['new_normal'][jn], rad, np.full(len(jn), .15)]); new_off[jn] = o[:, 1]; new_n[jn] = o[:, 0]
            print('RC', prior, gname, round(T.s() - t0), flush=True)
        savez(JD/f'stage3_{prior}.npz', n_sor=n_sor, m_sor=m_sor, new_removed=new_rm, new_off_sor=new_off, new_n_sor=new_n)
        has = Dz['n'] >= M['min_points'][0]; progress(f"5절 3단계 다시 셈 {PN[prior]}: 점 4개 미만이 된 국소 표면 {int((has & (n_sor < 4)).sum()):,}, 표본점 제거 {int(new_rm.sum()):,}/{nn_:,}, {T.s():.0f} s")
if __name__ == '__main__':
    for a in (sys.argv[1:] or ['sor', 'recompute']): {'sor': sor, 'recompute': recompute}[a]()
