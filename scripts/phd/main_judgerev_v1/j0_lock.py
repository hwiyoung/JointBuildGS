"""설정 잠금(첫 계산 전): judgerev_v1.json 의 sha256 을 judgerev_v1.lock.json 에 남긴다. 이미 잠겼으면 같은지 확인만."""
from jr_common import *
p = CJ/'judgerev_v1.json'; lk = CJ/'judgerev_v1.lock.json'; json.loads(p.read_text())
if lk.exists(): assert json.loads(lk.read_text())['config_sha256'] == sha(p), 'locked config changed'; print('locked', sha(p))
else:
    dump(lk, dict(at=now(), config='configs/phd/main_judgerev_v1/judgerev_v1.json', config_sha256=sha(p), evconfig_sha256={f.name: sha(f) for f in sorted(Path('/evcfg').glob('*.json'))}, scientific_verdict=None))
    jprogress(f'설정 잠금 judgerev_v1.json sha256 {sha(p)}'); print('lock', sha(p))
