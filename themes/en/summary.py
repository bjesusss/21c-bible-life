"""영어 요약(한 편씩)을 en/notes/ 묶음 파일의 s에 넣는다. 강의안(o)은 그대로 둔다.
쓰는 법: python3 themes/en/summary.py 요약폴더   파일 이름은 en-<글 id>-s.json, 짜임은 한국어 요약과 같다(T, p 셋, q, c, w)."""
import json,pathlib,sys
root=pathlib.Path(__file__).parent.parent.parent;src=pathlib.Path(sys.argv[1]);n=0;no=[]
for f in sorted((root/'en/notes').glob('*.json')):
    L=json.loads(f.read_text(encoding='utf-8'));ko={x['id']:x['s'] for x in json.loads((root/'notes'/f.name).read_text(encoding='utf-8'))}
    for x in L:
        p=src/f"en-{x['id']}-s.json"
        if not p.exists():no.append(x['id']);continue
        s=json.loads(p.read_text(encoding='utf-8'))
        if [b[0] for b in s]!=[b[0] for b in ko[x['id']]]:raise SystemExit(f"{x['id']}: 한국어와 구조가 다릅니다")
        x['s']=s;n+=1
    f.write_text(json.dumps(L,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('요약',n,'없음',len(no),*no)
