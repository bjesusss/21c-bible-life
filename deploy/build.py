"""클라우드플레어에 올릴 폴더를 만든다: python3 deploy/build.py <결과 폴더> [녹음 폴더]
앱에 필요한 파일만 담고(tts, tools, themes 같은 제작용 폴더는 뺀다), 녹음 폴더(*.m4a, audio/voice.json, audio/*.json)는 voice/와 audio/에 넣는다.
manifest.json(주소→지문)과 files.json(지문→파일)을 결과 폴더 옆에 쓴다."""
import concurrent.futures, hashlib, json, os, pathlib, re, shutil, subprocess, sys

root = pathlib.Path(__file__).resolve().parent.parent
out = pathlib.Path(sys.argv[1])
voice = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else None
DIRS = ['art', 'audio', 'fw', 'ms', 'notes', 'seasons'] + (['en'] if (root / 'en').is_dir() else [])  # en: 영어판
FILES = ['index.html', 'version.txt', 'nk.json']
LIMIT, MAXN = 25 * 1024 * 1024, 20000
# 조각 길이(초). 40: 지금 쓰는 것. 80: 첫 조각만 10초로 두어 빨리 시작하고 나머지는 80초로 묶는다(파일 수가 약 60%로 줄어 한글과 영어, 원고까지 한 사이트에 들어감)
SEG = int(os.environ.get('SEG', '40'))
TYPES = {'html': 'text/html; charset=utf-8', 'txt': 'text/plain; charset=utf-8', 'json': 'application/json', 'webp': 'image/webp',
         'png': 'image/png', 'jpg': 'image/jpeg', 'svg': 'image/svg+xml', 'm4a': 'audio/mp4', 'js': 'text/javascript; charset=utf-8',
         'css': 'text/css; charset=utf-8', 'm3u8': 'application/vnd.apple.mpegurl', 'm4s': 'audio/mp4', 'mp4': 'audio/mp4'}
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
for f in FILES:
    shutil.copy(root / f, out / f)
for d in DIRS:
    shutil.copytree(root / d, out / d)
# 이 파일이 없으면 Pages가 없는 주소에도 첫 화면을 200으로 보내, 앱이 없는 녹음을 있는 것으로 여긴다
(out / '404.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>말씀의 삶</title><p>찾는 화면이 없습니다. <a href="/">말씀의 삶 열기</a>', encoding='utf-8')
(out.parent / '_headers').write_text('/*\n  X-Robots-Tag: noindex\n/*.m4s\n  Cache-Control: public, max-age=31536000, immutable\n')  # 널리 알릴 때 noindex를 뺀다
shutil.copy(root / 'deploy/hls.js', out / 'audio/hls.js')
for f in ['index.html', 'seasons/index.html'] + [str(x.relative_to(out)) for x in sorted((out / 'en').rglob('index.html'))]:
    s = (out / f).read_text(encoding='utf-8')
    if s.count('const HL=0;') != 1:
        raise SystemExit(f'{f}에 const HL=0; 이 한 곳 있어야 합니다')
    (out / f).write_text(s.replace('const HL=0;', 'const HL=1;'), encoding='utf-8')


def split(job):
    """m4a를 다시 압축하지 않고(음질 그대로) 40초 조각으로 나눈다. 조각 이름에 지문을 넣어 오래 저장해 두어도 옛 녹음과 섞이지 않게 한다"""
    src, to = job
    h = hashlib.sha256(src.read_bytes()).hexdigest()
    v, goal, keep = h[:8] + ('' if SEG == 40 else f'-{SEG}'), to, out.parent / 'parts' / (h[:32] + ('' if SEG == 40 else f'-{SEG}'))  # 한 번 나눈 것은 parts에 두고 다시 쓴다
    if keep.exists():
        return shutil.copytree(keep, goal, copy_function=os.link)
    to = keep.with_suffix('.tmp')
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-threads', '1', '-i', src, '-map', '0:a', '-c', 'copy', '-f', 'hls', '-hls_time', '40' if SEG == 40 else '10',
                    '-hls_playlist_type', 'vod', '-hls_segment_type', 'fmp4', '-hls_fmp4_init_filename', f'{v}-i.mp4',
                    '-hls_segment_filename', to / f'{v}-%d.m4s', to / 'i.m3u8'], check=True)

    if SEG != 40:  # 10초 조각을 이어 붙인다(fMP4 조각은 그대로 이어도 된다)
        t = (to / 'i.m3u8').read_text()
        part = re.findall(r'#EXTINF:([\d.]+),\n(\S+)', t)
        k = SEG // 10
        groups = [part[:1]] + [part[i:i + k] for i in range(1, len(part), k)]
        lines = []
        for n, g in enumerate(groups):
            b = b''.join((to / x).read_bytes() for _, x in g)
            for _, x in g:
                (to / x).unlink()
            (to / f'{v}-p{n}.m4s').write_bytes(b)
            lines.append(f'#EXTINF:{sum(float(d) for d, _ in g):.6f},\n{v}-p{n}.m4s\n')
        head = re.sub(r'(#EXT-X-TARGETDURATION:)\d+', rf'\g<1>{SEG + 1}', t[:t.index('#EXTINF')])
        (to / 'i.m3u8').write_text(head + ''.join(lines) + '#EXT-X-ENDLIST\n')

    def length(p):
        return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]))
    whole, parts = length(src), sum(map(float, re.findall(r'#EXTINF:([\d.]+)', (to / 'i.m3u8').read_text())))
    if abs(whole - parts) > .3:
        raise SystemExit(f'나눈 길이가 다름: {src} {whole} {parts}')
    to.rename(keep)
    shutil.copytree(keep, goal, copy_function=os.link)


jobs = [(f, out / 'audio' / f.stem) for f in sorted((root / 'audio').glob('*.m4a'))]
if voice:
    jobs += [(f, out / 'voice' / f.stem) for f in sorted(voice.glob('*.m4a'))]
    # 녹음 목록(voice.json)과 문단 시각은 소리와 늘 함께 올린다: 소리가 없는 글은 목록에서 뺀다
    names = {f.stem for f in voice.glob('*.m4a')}
    table = json.loads((voice / 'audio/voice.json').read_text())
    if names - table.keys():
        raise SystemExit(f'voice.json에 없는 소리: {sorted(names - table.keys())}')
    print('소리가 없어 목록에서 뺀 글', len(table.keys() - names))
    (out / 'audio/voice.json').write_text(json.dumps({k: v for k, v in table.items() if k in names}))
    for n in names:
        shutil.copy(voice / 'audio' / f'{n}.json', out / 'audio' / f'{n}.json')
with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as ex:
    list(ex.map(split, jobs))
for f in (out / 'audio').glob('*.m4a'):
    f.unlink()
man, files = {}, {}
for p in sorted(out.rglob('*')):
    if not p.is_file():
        continue
    b, ext = p.read_bytes(), p.suffix[1:]
    if len(b) > LIMIT:
        raise SystemExit(f'25MiB를 넘는 파일: {p}')
    if ext not in TYPES:
        raise SystemExit(f'모르는 형식: {p}')
    h = hashlib.sha256(b + ext.encode()).hexdigest()[:32]
    man['/' + p.relative_to(out).as_posix()] = h
    files[h] = [str(p), TYPES[ext], len(b)]
if len(man) > MAXN:
    raise SystemExit(f'파일이 {len(man)}개로 무료 한도 {MAXN}개를 넘음')
(out.parent / 'manifest.json').write_text(json.dumps(man))
(out.parent / 'files.json').write_text(json.dumps(files))
print(len(man), '개', round(sum(v[2] for v in files.values()) / 1e6, 1), 'MB')
