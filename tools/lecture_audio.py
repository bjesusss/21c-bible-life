# 강의 영상(21세기 말씀의 삶 채널)의 소리만 받아 릴리스 'audio'에 올린다. 이미 올라간 것은 건너뛴다.
import json, os, subprocess, sys, glob
REL = 'audio'
def sh(*a, **k): return subprocess.run(a, text=True, capture_output=True, **k)
have = set()
r = sh('gh', 'release', 'view', REL, '--json', 'assets', '--jq', '.assets[].name')
if r.returncode: sh('gh', 'release', 'create', REL, '--title', '강의 소리', '--notes', '21세기 말씀의 삶 강의 영상의 소리 파일 (앱 듣기용)')
else: have = set(r.stdout.split())
todo = [x for x in json.load(open('tools/audio-list.json')) if f'{x[0]}.m4a' not in have]
print(f'already {len(have)}, todo {len(todo)}')
ok = bad = 0
errs = []
CLIENTS = ['', 'youtube:player_client=web_safari', 'youtube:player_client=ios', 'youtube:player_client=tv', 'youtube:player_client=mweb']
for nid, yid in todo:
    for f in glob.glob(f'{nid}.*'): os.remove(f)
    f = f'{nid}.m4a'
    for cl in CLIENTS:
        ex = ['--extractor-args', cl] if cl else []
        d = sh('yt-dlp', '-q', '--no-playlist', '--no-progress', *ex, '-f', 'bestaudio[ext=m4a]/bestaudio', '-x', '--audio-format', 'm4a',
               '--audio-quality', '0', '-o', f'{nid}.%(ext)s', '--retries', '3', f'https://www.youtube.com/watch?v={yid}')
        if not d.returncode and os.path.exists(f): break
        errs.append(f'{nid} [{cl or "default"}] ' + (d.stderr or d.stdout).strip().splitlines()[-1][:220] if (d.stderr or d.stdout).strip() else f'{nid} [{cl}] no output')
    if not os.path.exists(f):
        bad += 1; print(f'FAIL {nid} {yid}')
        if bad >= 3 and ok == 0: break
        continue
    u = sh('gh', 'release', 'upload', REL, f, '--clobber')
    if u.returncode: bad += 1; print(f'UPLOAD FAIL {nid}: {u.stderr[-200:]}')
    else: ok += 1; print(f'ok {nid} {os.path.getsize(f)//1024}KB')
    os.remove(f)
print(f'done ok={ok} fail={bad}')
notes = f'21세기 말씀의 삶 강의 영상의 소리 파일 (앱 듣기용)\n\n최근 실행: 성공 {ok}, 실패 {bad}\n' + '\n'.join('- ' + e for e in errs[:15])
sh('gh', 'release', 'edit', REL, '--notes', notes)
