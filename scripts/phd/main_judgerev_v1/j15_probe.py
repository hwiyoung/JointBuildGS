"""묶음 자 사전 점검(값 안 바꿈): judgeC·judgeD 열."""
from jr_common import *
for p in PRIORS:
    for n in ['judgeC', 'judgeD']:
        z = np.load(f'/out/jr/{n}_{p}.npz'); print(n, p, {k: (z[k].dtype.str, z[k].shape) for k in z.files})
