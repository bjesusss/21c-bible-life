"""영어 강의안(한 편씩)을 en/notes/ 의 묶음 파일로 만든다. 이름과 순서는 한국어 notes/ 와 같다.
쓰는 법: python3 themes/en/notes.py 강의안폴더   요약(s)은 아직 없어 빈 목록으로 둔다."""
import json,pathlib,sys
root=pathlib.Path(__file__).parent.parent.parent;src=pathlib.Path(sys.argv[1]);out=root/'en/notes';out.mkdir(exist_ok=True);n=0
for f in sorted((root/'notes').glob('*.json')):
    L=[]
    for x in json.loads(f.read_text(encoding='utf-8')):
        o=json.loads((src/f"{x['id']}-o.json").read_text(encoding='utf-8'))
        if [b[0] for b in o]!=[b[0] for b in x['o']]:raise SystemExit(f"{x['id']}: 한국어와 구조가 다릅니다")
        for a,b in zip(o,x['o']):
            if isinstance(a[1],list) and len(a[1])!=len(b[1]):raise SystemExit(f"{x['id']}: 줄 수가 다릅니다")
        L.append({'id':x['id'],'s':[],'o':o});n+=1
    (out/f.name).write_text(json.dumps(L,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('강의안',n)
