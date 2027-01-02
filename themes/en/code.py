# 영어판에서만 다르게 움직이는 곳
B = ['Exodus 1', 'Psalms 18', 'Matthew 39', 'Proverbs 19', '1Peter 59', 'Ezekiel 25', 'Colossians 50', 'Philemon 56', '2Peter 60', 'Galatians 47',
     'Habakkuk 34', 'John 42', 'Luke 41', 'Isaiah 22', 'Ephesians 48', 'Philippians 49', 'Hebrews 57', 'Joel 28']
K = dict(zip('출 시 마 잠 벧전 겔 골 몬 벧후 갈 합 요 눅 사 엡 빌 히 욜'.split(), [x.split()[0] for x in B]))
one('const QB={마:39,시:18,출:1,잠:19,벧전:59,겔:25,골:50,몬:56,벧후:60,갈:47,합:34,요:42,눅:41,사:22,엡:48,빌:49,히:57,욜:28}',
    'const QB=' + '{' + ','.join(f"'{a}':{b}" for a, b in (x.split() for x in B)) + '}')
sub(r'(?<=[ ;])(' + '|'.join(sorted(K, key=len, reverse=True)) + r')(?= \d+:)', lambda m: K[m[1]])
# 성경은 BSB(Berean Standard Bible)로 연다
one('`https://bible.bskorea.or.kr/bible/NKRV/${BC[q.a[0]].toUpperCase()}.${q.a[1]}`', '`https://www.bible.com/bible/3034/${YV(q.a[0])}.${q.a[1]}.BSB`')
one('`https://bible.bskorea.or.kr/bible/NKRV/${BC[q.b].toUpperCase()}.${q.c}`', '`https://www.bible.com/bible/3034/${YV(q.b)}.${q.c}.BSB`')
one('const bible=q=>', 'const YV=i=>BC[i].toUpperCase(),bible=q=>')
# 한국어 해설과 한국어 성경 낭독은 뺀다
sub(r",hear=k=>\{const\[y,m,d\]=k\.split\('-'\)\.map\(Number\);return.*?\)\};(?=\n)", lambda m: ';')
sub(r"ln\(hear\(qk\),'해설 듣기','n'\);", lambda m: '')
sub(r"for\(const\[u,t\]of\[\[SU,'매일성경 홈페이지'\],\[SUL,'해설 모아 듣기'\]\]\)\{.*?\}h\.append\(hl\);", lambda m: '')
sub(r"go\.className='go1';go\.replaceChildren\(next1\(read\?.*?\$\('qgo'\)\.replaceChildren\(go,ac\);",
    lambda m: "if(go){go.className='go1';go.replaceChildren(next1('Read the passage',t));$('qgo').replaceChildren(go)}else $('qgo').replaceChildren();")
one('const nk=nkLinks(p,sd);', 'const nk=[];')
sub(r"^function nkBooks\(v\)\{.*?(?=^// 읽을수록|^const |^function (?!nkBooks))", lambda m: 'function nkBooks(){}\n', re.M | re.S)
# 소리로 읽기: 영어 녹음이 있으면 그것을, 없으면 휴대폰의 미국 영어 목소리를 쓴다
sub(r'^const BK1=Object.*\n', lambda m: '', re.M)
sub(r'^const RF=new RegExp.*\n', lambda m: '', re.M)
sub(r'^const say1=.*$', lambda m: r"""const say1=t=>readClean(t.replace(/\([^()]*\d+\s?:[^()]*\)/g,m=>/[\/;]/.test(m)||(m.match(/:/g)||[]).length>1||/,\s*\d+.*,/.test(m)?' ':m).replace(/\b(\d+)\s?:\s?(\d+)(?:\s?[-–]\s?(\d+))?/g,(m,c,v,w)=>` ${c}, verse${w?'s':''} ${v}${w?' to '+w:''}`).replace(/[()]/g,', ').replace(/\s*,(\s*,)+/g,',').replace(/,\s*([.!?]|$)/g,'$1'));""", re.M)
one('/[가-힣a-z0-9]/i', '/[a-z0-9]/i')
one('/^ko/i.test(v.lang)', '/^en/i.test(v.lang)')
one('return a.find(v=>v.default)||a[0]}', "return a.find(v=>/^en[-_]US/i.test(v.lang))||a.find(v=>v.default)||a[0]}")
one("u.lang='ko-KR'", "u.lang='en-US'")
one("AU=new Set(['in001'])", 'AU=new Set([])')
one("else if(navigator.onLine!==false){auto=false;playFile(v)}else{auto=true", 'else{auto=true')
one("if(navigator.onLine!==false)return playFile(bv)}startReading()", '}startReading()')
# 원고에서 성경을 그대로 옮긴 문단은 verses.json에 문단 번호로 적어 두었다
sub(r'^const VREF=.*\n', lambda m: '', re.M)
sub(r'^const isVerse=.*$', lambda m: 'const isVerse=()=>false;', re.M)
sub(r'^const SCX=\{.*?\};', lambda m: 'const SCX=' + VERSES + ';', re.M)
one("FWI='fw/img/'", "FWI='../fw/img/'")

# 요약은 한 화면으로 줄인 한국어가 정해진 뒤에 넣는다. 그때 이 두 줄과 ui.txt의 KN2를 고친다
one("SHK=['v','s','o','t','f']", "SHK=['v','o','t','f']")
one("let bv=null,bk='s'", "let bv=null,bk='o'")
one("SH.s&&nb(v,'s'),", "")
# 쓴 성경 이름
one("q.append(h,b);f.append(q)}});return f}", "q.append(h,b);f.append(q)}});f.append(mk('p','m','Scripture quotations are from the Berean Standard Bible (BSB), public domain, unless noted otherwise.'));return f}")
one("function openBook(v,k){bv=v;bk=k;", "function openBook(v,k){if(k==='s')k='o';bv=v;bk=k;")

# 녹음: 한국어와 같은 목록(voice.json)에 en-kn001-f 처럼 en-을 붙여 둔다
one("const AD='audio/'", "const AD='../audio/'")
one("VCU='voice/'", "VCU='../voice/'")
one("k&&VL?.[id+'-'+k])return recTap(id+'-'+k)", "k&&VL?.['en-'+id+'-'+k])return recTap('en-'+id+'-'+k)")
one("VL?.[b.dataset.v]", "VL?.['en-'+b.dataset.v]")
one("document.documentElement.lang!=='ko'?'':bk==='t'", "bk==='t'")
one("VL?.[nid(bv)+'-'+bk]?nid(bv)+'-'+bk:''", "VL?.['en-'+nid(bv)+'-'+bk]?'en-'+nid(bv)+'-'+bk:''")
one("&&bk!=='t'&&document.documentElement.lang==='ko'", "&&bk!=='t'")
one("!bv||document.documentElement.lang!=='ko'||recId()", "!bv||recId()")
# 언어 단추: 영어판에서는 한국어판으로 간다. 화면에 한글이 남았는지 보는 검사에 걸리지 않게 글자 번호로 적는다
one("[/\\/seasons\\//.test(location.pathname)?'../en/':'en/','English','en']", "['../','\\ud55c\\uad6d\\uc5b4','ko']")
# 첫 화면 지도의 긴 이름은 두 줄로 보인다
one('#map button b{min-width:0;overflow:hidden;text-overflow:ellipsis;letter-spacing:-.05em}', '#map button b{min-width:0;overflow:hidden;white-space:normal;line-height:1.2;text-align:left;letter-spacing:-.05em}')
