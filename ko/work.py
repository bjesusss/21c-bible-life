"""잠근 강의 음성을 받아 배경음이 있는 곳만 배경음을 빼고, 원고와 맞춰 문단 시각을 만든다. work.py 번호 분 (다 하거나 시간이 되면 끝)"""
import sys, os, json, time, subprocess, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import align, clean2
from faster_whisper import WhisperModel
N, MIN = sys.argv[1], float(sys.argv[2]); BR = os.environ['BR']; OUT = '/tmp/out'; KEY = '/tmp/lock/key'; T0 = time.time(); os.makedirs(OUT, exist_ok=True)
def sh(*a, **k): return subprocess.run(a, check=True, capture_output=True, **k).stdout
def grams(s, n=6): return {s[i:i+n] for i in range(len(s) - n + 1)}
L = json.load(open('tts/script.json'))['lec']; G = {i: grams(align.norm(' '.join(align.spoken(x) for x in align.texts('.', i)))) for i in L}
def find(w):
    h = grams(align.norm(''.join(x[0] for x in w)))
    if len(h) < 50: return None, 0, 0
    r = sorted(((len(h & g) / len(h), i) for i, g in G.items()), reverse=True); return (r[0][1] if r[0][0] >= .15 and r[0][0] > 1.5 * r[1][0] else None), round(r[0][0], 3), round(r[1][0], 3)
M = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=os.cpu_count())
def one(key):
    t = time.time(); sh('git', 'fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', BR)
    d = sh('git', 'show', f'FETCH_HEAD:ko/in/{N}/{key}.enc'); open('/tmp/i.enc', 'wb').write(d)
    sh('openssl', 'enc', '-d', '-aes-256-cbc', '-pbkdf2', '-iter', '300000', '-pass', f'file:{KEY}', '-in', '/tmp/i.enc', '-out', '/tmp/i.ogg')
    mus, dur, used, n = clean2.Lec('/tmp/i.ogg', '/tmp/voc.onnx').run('/tmp/v.wav', key[:2] == 'os'); t1 = time.time()
    w, d2 = align.hear('/tmp/v.wav', M); cid, s1, s2 = find(w); rep = {'키': key, 'id': cid, '점수': [s1, s2], '길이': round(dur, 1), '배경음': mus}
    want = key_id(key); i = want or cid
    if i: r, q = align.align(align.texts('.', i), w, dur); rep.update(q); rep['시각'] = {'s': [round(float(x), 2) for x in r['s']], 'd': r['d']}; rep['맞춘 강의'] = i
    rep['받아쓰기'] = [[a, round(float(b), 2), round(float(c), 2)] for a, b, c in w]; rep['걸린 초'] = [round(t1-t), round(time.time()-t1)]
    sh('ffmpeg', '-v', 'error', '-y', '-i', '/tmp/v.wav', '-ac', '1', '-c:a', 'aac', '-b:a', '80k', '-movflags', '+faststart', f'{OUT}/{key}.m4a'); json.dump(rep, open(f'{OUT}/{key}.json', 'w'), ensure_ascii=False)
def key_id(k):
    s, n = k.split('-'); n = int(n)
    if s != 'os': return f'{s}{n:03d}'
    return f'os{n:03d}' if n <= 105 else None if n == 106 else f'in{n-106:03d}'
while time.time() - T0 < MIN * 60:
    try:
        sh('git', 'fetch', '-q', '--depth', '1', '--filter=blob:none', 'origin', BR); ls = sh('git', 'ls-tree', '-r', '--name-only', 'FETCH_HEAD', 'ko/').decode().split()
    except subprocess.CalledProcessError: time.sleep(20); continue
    todo = [x.split('/')[-1][:-4] for x in ls if x.startswith(f'ko/in/{N}/')]; seen = set(open('/tmp/seen').read().split()) if os.path.exists('/tmp/seen') else set(); todo = [k for k in todo if k not in seen]
    if not todo:
        if 'ko/end' in ls: break
        time.sleep(20); continue
    k = todo[0]
    try: one(k); print(k, '끝', round(time.time() - T0), flush=True)
    except Exception as e: print(k, '실패', type(e).__name__, flush=True); json.dump({'키': k, '오류': traceback.format_exc()[-800:]}, open(f'{OUT}/{k}.err.json', 'w'))
    open('/tmp/seen', 'a').write(k + '\n')
