"""files.json의 파일을 클라우드플레어 Pages에 올린다: python3 deploy/upload.py <files.json> <업로드 열쇠 파일>
이미 있는 파일은 건너뛴다. 열쇠(JWT)는 짧게만 쓰이며 저장소에 넣지 않는다."""
import base64, concurrent.futures as cf, json, pathlib, sys, time, urllib.request

files = json.loads(pathlib.Path(sys.argv[1]).read_text())
jwt = pathlib.Path(sys.argv[2]).read_text().strip()


def call(path, body):
    for t in range(5):
        try:
            r = urllib.request.Request('https://api.cloudflare.com/client/v4/pages/assets/' + path, json.dumps(body).encode(),
                                       {'Authorization': 'Bearer ' + jwt, 'Content-Type': 'application/json', 'User-Agent': 'site-upload/1'})
            return json.load(urllib.request.urlopen(r, timeout=300))
        except Exception as e:
            if t == 4 or getattr(e, 'code', 0) in (401, 403):
                raise
            wait = getattr(e, 'headers', None) and e.headers.get('Retry-After')  # 너무 잦다(429)고 하면 말한 만큼 기다린다
            time.sleep(int(wait) + 2 if wait and wait.isdigit() else 5 * 2 ** t)


miss = call('check-missing', {'hashes': list(files)})['result']
print('올릴 파일', len(miss), '/', len(files), flush=True)
groups, cur, size = [], [], 0
for h in sorted(miss, key=lambda h: -files[h][2]):
    n = files[h][2]
    if cur and (size + n > 25e6 or len(cur) >= 500):
        groups.append(cur); cur, size = [], 0
    cur.append(h); size += n
if cur:
    groups.append(cur)


def send(g):
    call('upload', [{'key': h, 'value': base64.b64encode(pathlib.Path(files[h][0]).read_bytes()).decode(),
                     'metadata': {'contentType': files[h][1]}, 'base64': True} for h in g])


with cf.ThreadPoolExecutor(2) as ex:
    for i, _ in enumerate(ex.map(send, groups), 1):
        print(i, '/', len(groups), flush=True)
call('upsert-hashes', {'hashes': list(files)})
left = call('check-missing', {'hashes': list(files)})['result']
print('끝. 빠진 파일', len(left))
sys.exit(bool(left))
