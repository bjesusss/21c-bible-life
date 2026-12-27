# 원고 낭독 만들기 (구글 Chirp 3 HD). 노트북이 이 파일을 받아 실행한다.
# 비용 보호: 보내기 전에 글자 수를 장부에 먼저 적고, 이번 달 합계가 CAP을 넘으면 보내지 않고 멈춘다.
import base64, concurrent.futures as cf, datetime, hashlib, io, json, os, re, shutil, subprocess, threading, time, wave
from zoneinfo import ZoneInfo

VOICE, RATE, SR = "ko-KR-Chirp3-HD-Charon", 0.95, 24000   # Chirp 3 HD의 원래 음질이 24kHz
CAP = 900_000          # 무료 100만 자 중 90만 자까지만 쓴다
MAX_BYTES = 4500       # 요청 하나의 한도는 5,000바이트
SEG = 6000             # 이만큼 만들 때마다 드라이브에 저장해, 끊겨도 이어서 만든다
WORKERS = 6
GAP = {"t": 1.0, "h": 0.7, "p": 0.5}

class CapReached(Exception): pass
class TooLong(Exception): pass

def month():           # 구글의 한 달은 미국 태평양 시각으로 바뀐다
    return datetime.datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m")

def put(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, path)

class Ledger:
    def __init__(self, path, cap=CAP):
        self.path, self.cap, self.lock = path, cap, threading.Lock()
        self.d = json.load(open(path)) if os.path.exists(path) else {}
    def used(self): return self.d.get(month(), 0)
    def reserve(self, n):
        with self.lock:
            if self.used() + n > self.cap: raise CapReached
            self.d[month()] = self.used() + n
            put(self.path, json.dumps(self.d).encode())

def split(text, limit=MAX_BYTES):
    out, cur = [], ""
    for s in re.split(r"(?<=[.!?…])\s+", text.strip()):
        while len(s.encode()) > limit:
            c = max(s.rfind(",", 0, limit // 3), s.rfind(" ", 0, limit // 3))
            c = c if c > 0 else limit // 3
            out += [cur] if cur else []; cur = ""
            out.append(s[:c + 1].strip()); s = s[c + 1:].strip()
        if cur and len((cur + " " + s).encode()) > limit: out.append(cur); cur = s
        else: cur = (cur + " " + s).strip()
    return [x for x in out + [cur] if x]

def halve(t):
    m = len(t) // 2
    cs = [i for i, ch in enumerate(t) if ch in ",. " and 0 < i < len(t) - 1]
    if not cs: raise RuntimeError("나눌 수 없는 문장: " + t[:60])
    c = min(cs, key=lambda i: abs(i - m) + (0 if t[i] in ",." else 20))
    return [t[:c + 1].strip(), t[c + 1:].strip()]

def google_sender(project):
    import google.auth, requests
    from google.auth.transport.requests import Request
    creds, _ = google.auth.default()
    lock, at = threading.Lock(), [0.0]
    def token():
        with lock:
            if time.time() - at[0] > 1800: creds.refresh(Request()); at[0] = time.time()
            return creds.token
    def send(text):
        r = requests.post("https://texttospeech.googleapis.com/v1/text:synthesize", timeout=180,
            headers={"Authorization": "Bearer " + token(), "x-goog-user-project": project},
            json={"input": {"text": text}, "voice": {"languageCode": "ko-KR", "name": VOICE},
                  "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": SR, "speakingRate": RATE}})
        if r.status_code == 200: return base64.b64decode(r.json()["audioContent"])
        if r.status_code == 400 and "too long" in r.text: raise TooLong
        if r.status_code in (429, 500, 502, 503, 504): raise ConnectionError(f"{r.status_code} {r.text[:200]}")
        raise RuntimeError(f"구글이 거절했어요 ({r.status_code}): {r.text[:500]}")
    return send

def speak(text, send, led):
    """글 하나를 PCM으로. 다시 보낼 때도 장부에 또 적는다."""
    for k in range(6):
        led.reserve(len(text))
        try: b = send(text); break
        except TooLong: return b"".join(speak(x, send, led) for x in halve(text))
        except (OSError, ConnectionError) as e:   # requests의 통신 오류도 OSError다
            if k == 5: raise
            print("  잠시 뒤 다시 시도:", str(e)[:120]); time.sleep(min(60, 4 * 2 ** k))
    with wave.open(io.BytesIO(b)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (SR, 1, 2), "예상과 다른 음성 형식"
        return w.readframes(w.getnframes())

def ff(args, data=None): return subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], input=data, check=True, stdout=subprocess.PIPE).stdout
RAW = ["-f", "s16le", "-ar", str(SR), "-ac", "1"]

def segments(blocks):
    out, cur, n = [], [], 0
    for i, (_, t) in enumerate(blocks):
        if cur and n + len(t) > SEG: out.append(cur); cur, n = [], 0
        cur.append(i); n += len(t)
    return out + [cur]

# 앱용은 28k: 193강 약 61시간이 0.8GB쯤 되어 GitHub Pages 한도(1GB) 안에 든다. 96k는 보관용.
def lecture(id, L, out, send, led):
    app, master = f"{out}/app/{id}", f"{out}/master/{id}.m4a"
    if os.path.exists(app + ".json") and json.load(open(app + ".json"))["h"] == L["h"]: return False
    segs, pcm, lens = segments(L["b"]), [], []
    for n, idx in enumerate(segs):
        base = f"{out}/parts/{id}-{L['h']}-{n:03d}"
        if os.path.exists(base + ".json"):
            meta = json.load(open(base + ".json"))
            data = ff(["-i", base + ".flac", *RAW, "-"])
        else:
            jobs = [(i, c) for i in idx if L["b"][i][1] for c in split(L["b"][i][1])]
            with cf.ThreadPoolExecutor(WORKERS) as ex:
                fs = [ex.submit(speak, c, send, led) for _, c in jobs]
                try: got = [f.result() for f in fs]
                except BaseException: ex.shutdown(cancel_futures=True); raise
            by = {i: b"" for i in idx}
            for (i, _), g in zip(jobs, got): by[i] += g
            for i in idx:
                if by[i]: by[i] += b"\0\0" * int(SR * GAP[L["b"][i][0]])
            meta, data = [len(by[i]) for i in idx], b"".join(by[i] for i in idx)
            tmp = f"/tmp/{os.path.basename(base)}.flac"
            ff([*RAW, "-i", "-", tmp], data); shutil.copyfile(tmp, base + ".flac"); os.remove(tmp)
            put(base + ".json", json.dumps(meta).encode())
        assert abs(len(data) - sum(meta)) < 2000, "저장된 조각이 깨졌어요: " + base
        pcm.append(data); lens += meta
    pcm, s, at = b"".join(pcm), [], 0
    for x in lens: s.append(round(at / 2 / SR, 2)); at += x
    for br, dst in (("28k", app + ".m4a"), ("96k", master)):
        tmp = f"/tmp/{br}-{id}.m4a"
        ff([*RAW, "-i", "-", "-c:a", "aac", "-b:a", br, "-movflags", "+faststart", tmp], pcm)
        shutil.copyfile(tmp, dst); os.remove(tmp)
    put(app + ".json", json.dumps({"h": L["h"], "d": round(len(pcm) / 2 / SR, 2), "s": s}).encode())   # s: 제목과 문단이 시작하는 초
    for f in os.listdir(f"{out}/parts"):
        if f.startswith(id + "-"): os.remove(f"{out}/parts/{f}")
    return True

def run(script, out, send, only=None, cap=CAP):
    for d in ("app", "master", "parts"): os.makedirs(f"{out}/{d}", exist_ok=True)
    led = Ledger(f"{out}/장부.json", cap)
    ids = [i for i in script["order"] if not only or i in only]
    print(f"이번 달에 이미 만든 글자: {led.used():,}자 (멈추는 선 {cap:,}자)")
    for k, i in enumerate(ids, 1):
        L, t0 = script["lec"][i], time.time()
        try: made = lecture(i, L, out, send, led)
        except CapReached:
            print(f"\n■ 이번 달에 쓰기로 한 무료분을 다 채워서, 무료 한도를 넘기 전에 멈췄어요. ({k - 1}/{len(ids)}강 완료)")
            return "cap"
        if made: print(f"✅ {k}/{len(ids)} {L['t']} ({time.time() - t0:.0f}초, 이번 달 {led.used():,}자)", flush=True)
    return "done"
