# 파일 이름 -> 강의 id. 확실하지 않으면 id를 정하지 않고 후보만 적는다.
import re, sys, json, unicodedata, os
from difflib import SequenceMatcher
VID = re.compile(r'(?<![\w-])([\w-]{11})(?![\w-])')
SER = [('in', r'서론|intro'), ('kn', r'아는\s*지식|know(?:ing|ledge\s*of)\s*god'), ('wk', r'동행|walking\s*with'), ('pr', r'기도|prayer'),
       ('os', r'원\s*스토리|one\s*story|(?<![a-z])os(?![a-z])')]
def norm(s): return re.sub(r'[^0-9a-z가-힣]', '', unicodedata.normalize('NFC', s).lower())
def load(repo):
    lec = json.load(open(f'{repo}/tts/script.json'))['lec']
    yid = {y: i for i, y in json.load(open(f'{repo}/tools/audio-list.json'))}
    return {k: v['t'] for k, v in lec.items()}, yid
def match(name, titles, yid):
    name = unicodedata.normalize('NFC', os.path.splitext(os.path.basename(name))[0]); low = name.lower()
    for v in VID.findall(name):
        if v in yid: return yid[v], 'youtube', []
    n = norm(name)
    sc = sorted(((1.0 if len(norm(t)) > 5 and norm(t) in n else
                  SequenceMatcher(None, norm(t), re.sub(r'^.*?\d+강', '', n) or n, autojunk=False).ratio(), i) for i, t in titles.items()), reverse=True)
    num = None
    if '특별판' in name or 'special' in low:
        num = [i for i in titles if i == ('prsp' if re.search('기도|prayer', low) else 'ossp')]
        num = num[0] if num else None
    else:
        # 제목 속 낱말(예: 서론 5강 "…성경과의 동행")에 속지 않게 맨 앞에 나온 시리즈 이름을 쓴다
        hit = sorted((m.start(), s, m.end()) for s, p in SER for m in [re.search(p, low)] if m)
        if hit:
            m = re.search(r'(\d+)\s*강', name) or re.search(r'(?:lecture|lesson|part|episode|ep)\.?\s*(\d+)', low) or re.match(r'[\s_.\-/|]*(\d+)', name[hit[0][2]:]) or re.match(r'\s*(\d+)', name)
            if m and f'{hit[0][1]}{int(m[1]):03d}' in titles: num = f'{hit[0][1]}{int(m[1]):03d}'
    top = sc[0]; clear = top[0] >= .8 and top[0] - sc[1][0] > .05
    cand = [(i, round(s, 2)) for s, i in sc[:3]]
    ts = {i: s for s, i in sc}
    if num and clear and num != top[1]: return None, '번호와 제목이 다름', [(num, '번호')] + cand
    if num: return num, '번호+제목' if ts[num] >= .6 else '번호만', cand
    if clear: return top[1], '제목만', cand
    return None, '모름', cand
if __name__ == '__main__':
    t, y = load(sys.argv[1]); used = {}
    for l in sys.stdin:
        l = l.rstrip('\n')
        if not l: continue
        i, how, c = match(l, t, y); used.setdefault(i, []).append(l); print(i, how, l, '' if i else c, sep='\t')
    print('짝 맞음', len([k for k in used if k]), '/', len(t), '| 겹침', {k: v for k, v in used.items() if k and len(v) > 1})
    print('빠짐', [k for k in t if k not in used])
