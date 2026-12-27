# 앱이 읽는 글(say1을 거친 원고)을 녹음용 대본 script.json으로 만든다.
# 입력: 앱에서 뽑은 {강의: {t: 제목, k: 시리즈, b: [[t|h|p, 글], ...]}}.  b[0]은 제목, b[i]는 ms/<강의>.json의 i-1번째 문단.
import hashlib, json, re, sys
o = json.load(open(sys.argv[1]))
def fix(t):
    t = re.sub(r"(\d+)\s?[-–~]\s?(\d+)", r"\1에서 \2", t)
    t = re.sub(r"(?<=[가-힣])[~–](?=[가-힣])", "", t)
    t = re.sub(r"\s*[/=]\s*|\s+:\s+|:\s", ", ", t).replace("&", "and").replace("[", "").replace("]", "")
    t = re.sub(r"\s+", " ", t).strip(" ,")
    return t if re.search(r"[가-힣a-zA-Z0-9]", t) else ""
lec = {}
for i, d in o.items():
    b = [[k, fix(t)] for k, t in d["b"]]
    lec[i] = {"t": fix(d["t"]), "h": hashlib.sha1(json.dumps(b, ensure_ascii=False).encode()).hexdigest()[:10], "b": b}
rank = {"in": 0, "os": 1, "kn": 2, "wk": 3, "pr": 4}
order = sorted(lec, key=lambda i: (rank[i[:2]], i))
json.dump({"order": order, "lec": lec}, open(sys.argv[2], "w"), ensure_ascii=False, separators=(",", ":"))
n = {i: sum(len(t) for _, t in lec[i]["b"]) for i in order}
print(len(order), "강", sum(n.values()), "자", {s: sum(v for i, v in n.items() if i[:2] == s) for s in rank})
