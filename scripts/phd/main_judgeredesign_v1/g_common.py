"""덧붙임 2 공통: 폴더(10동 /out/jdcc2, 151동 /out/jdcc2_full), 임시 자리 /shm(= 호스트 /dev/shm/jdcc2), 정제된 MVS 점군(지운 점 합집합)."""
from jd_common import *
JC2 = OUT/('jdcc2' if JS == 'ga3' else f'jdcc2_{JS}'); CC2 = OUT/('cc2' if JS == 'ga3' else f'cc2_{JS}'); SHM = Path('/shm')/JS
for _d in (JC2, CC2, SHM): _d.mkdir(parents=True, exist_ok=True)
SUB2 = '사' if JS == 'ga3' else '아'
def tkey(t, l): return np.asarray(t).astype(np.int64)*(1 << 32) + np.asarray(l).astype(np.int64)
_REM = [None]
def removed_union():
    """범위 안 모든 건물의 SOR 이 지운 점(정렬된 키). 정제된 MVS 점군 = 이 키가 아닌 점."""
    if _REM[0] is None:
        B, _ = scope_buildings(); ks = []
        for b in sorted(B):
            f = JC2/'sor'/f'{b}.npz'; assert f.exists(), f'SOR 결과 없음 {b}'; z = loadz(f, ['removed_tile', 'removed_local']); ks.append(tkey(z['removed_tile'], z['removed_local']))
        _REM[0] = np.unique(np.concatenate(ks)) if ks else np.zeros(0, np.int64)
    return _REM[0]
def is_removed(keys): return np.isin(keys, removed_union())
def savezc(p, **v):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True); t = p.with_name(p.name + '.tmp.npz'); np.savez_compressed(t, **v); os.replace(t, p)
