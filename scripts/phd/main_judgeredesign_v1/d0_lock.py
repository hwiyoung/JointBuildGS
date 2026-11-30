"""설정 잠금: 첫 계산 전 sha256·시각. 잠근 뒤 바꾸면 changes 에 시각·까닭·앞 sha 를 덧붙임. 사용: run.sh d0_lock.py <묶음> [까닭]"""
import sys, json
from pathlib import Path
sys.path.insert(0, '/repo/scripts/phd/main_judgeeval_v1')
import common as EC
EC.C = Path('/evcfg')
from common import sha, now, dump
C = Path('/cfg')/'judgeredesign_v1.json'; L = Path('/cfg')/'judgeredesign_v1.lock.json'; s = sha(C)
lock = json.loads(L.read_text()) if L.exists() else dict(task_id='PHD-MAIN-JUDGEREDESIGN-v1', scientific_verdict=None, locks=[], changes=[])
if lock.get('config_sha256') and lock['config_sha256'] != s:
    lock['changes'].append(dict(at=now(), previous_sha256=lock['config_sha256'], new_sha256=s, bundle=sys.argv[1], reason=sys.argv[2] if len(sys.argv) > 2 else '(까닭 없음)'))
lock['config_sha256'] = s; lock['locks'].append(dict(at=now(), bundle=sys.argv[1], sha256=s)); dump(L, lock); print(json.dumps(lock, ensure_ascii=False))
