# 받아쓰기한 낱말 시각을 원고와 견주어 문단마다 시작 시각을 찾는다. 결과 모양은 앱의 다른 녹음 json과 같다: {"s":[...],"d":...}
import re, sys, json
from rapidfuzz.distance import Levenshtein
def norm(s): return re.sub(r'[^0-9a-z가-힣]', '', s.lower())
def spoken(t): return re.sub(r'\([^)]*\d+:\d[^)]*\)', '', t)   # (요 3:3) 같은 성경 표시는 견줄 때 뺀다
def hear(wav, model='small', device='auto'):
    import subprocess, numpy as np
    from faster_whisper import WhisperModel
    x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', wav, '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], check=True, stdout=subprocess.PIPE).stdout, 'f4')
    m = model if not isinstance(model, str) else WhisperModel(model, device=device, compute_type='int8' if device == 'cpu' else 'default')
    seg, inf = m.transcribe(x, language='ko', word_timestamps=True, vad_filter=True, condition_on_previous_text=False, beam_size=1)
    return [(w.word, w.start, w.end) for g in seg for w in g.words], inf.duration
def align(blocks, words, dur):
    a, own = '', []
    for i, b in enumerate(blocks):
        n = norm(spoken(b)); a += n; own += [i] * len(n)
    h, tm = '', []
    for w, s, e in words:
        n = norm(w); h += n; tm += [s + (e - s) * k / max(1, len(n)) for k in range(len(n))]
    hit = [None] * len(a)
    # 처음부터 끝까지 한꺼번에 맞춘다. 가장 긴 조각부터 맞추면 되풀이되는 글에서 짝을 놓친다
    for m in Levenshtein.opcodes(a, h):
        if m.tag == 'equal' and m.src_end - m.src_start >= 2:
            for k in range(m.src_end - m.src_start): hit[m.src_start + k] = m.dest_start + k
    start, cov = [], []
    for i in range(len(blocks)):
        ix = [k for k, o in enumerate(own) if o == i]; got = [k for k in ix if hit[k] is not None]
        cov.append(round(len(got) / len(ix), 2) if ix else None)
        near = [k for k in got if k - ix[0] <= 12] if ix else []
        start.append(round(tm[hit[near[0]]], 2) if near else None)
    s, last = [], 0.0
    for i, v in enumerate(start):     # 못 찾은 문단은 다음에 찾은 시각까지 비율로 채우고, 아래 miss에 적는다
        if v is None:
            j = next((j for j in range(i, len(start)) if start[j] is not None), None)
            nx = start[j] if j is not None else dur; v = last + (nx - last) / ((j if j is not None else len(start)) - i + 1)
        last = max(last, v); s.append(round(last, 2))
    used = {hit[k] for k in range(len(a)) if hit[k] is not None}
    return {'s': s, 'd': round(dur, 2)}, {'원고 가운데 들린 비율': round(sum(x is not None for x in hit) / max(1, len(a)), 3),
        '들린 말 가운데 원고에 있는 비율': round(len(used) / max(1, len(h)), 3), '문단별': cov, 'miss': [i for i, v in enumerate(start) if v is None]}
def texts(repo, id):
    def flat(x): return x if isinstance(x, str) else ' '.join(flat(y) for y in x) if isinstance(x, list) else ''
    b = json.load(open(f'{repo}/tts/script.json'))['lec'][id]['b']; return [flat(x[1:]) for x in b]
