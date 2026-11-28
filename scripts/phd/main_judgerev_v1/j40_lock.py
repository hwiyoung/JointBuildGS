"""묶음 타 설정 잠금(첫 계산 전): judgerev_v1_sens_v1.json sha256. 이미 잠겼으면 같은지 확인만."""
from jr_common import *
p = CJ/'judgerev_v1_sens_v1.json'; lk = CJ/'judgerev_v1_sens_v1.lock.json'; json.loads(p.read_text())
if lk.exists(): assert json.loads(lk.read_text())['config_sha256'] == sha(p), 'locked config changed'; print('locked', sha(p))
else:
    dump(lk, dict(at=now(), config='configs/phd/main_judgerev_v1/judgerev_v1_sens_v1.json', config_sha256=sha(p), column_v1_sha256=sha(CJ/'judgerev_v1_column_v1.json'), eval_v1_sha256=sha(CJ/'judgerev_v1_eval_v1.json'), add2_v4_sha256=sha(CJ/'judgerev_v1_add2_v4.json'), rescore_v3_sha256=sha(CJ/'judgerev_v1_rescore_v3.json'), base_config_sha256=sha(CJ/'judgerev_v1.json'), scientific_verdict=None))
    jprogress(f'묶음 타 설정 잠금 judgerev_v1_sens_v1.json sha256 {sha(p)}'); print('lock', sha(p))
