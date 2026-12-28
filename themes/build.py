"""base.html(기능이 모두 들어 있는 원본)에 theme.css와 theme.js를 얹어 앱(맨 위 index.html)을 만든다.
한 앱 안에서 노을(room)과 계절(bloom) 두 모양을 바꾸어 본다. seasons/index.html은 예전 계절 주소를 앱으로 이어 준다.
고칠 때는 base.html을 고치고 저장소 맨 위에서 `python3 themes/build.py`를 한 번 실행한다. 만들어진 index.html은 직접 고치지 않는다."""
import pathlib

from pastel import soften

here = pathlib.Path(__file__).parent
# 첫 화면이 그려지기 전에 고른 모양을 켠다. 고른 적이 없으면 주소의 ?look=bloom을 따르고, 그것도 없으면 노을이다
PICK = """<script>const setLook=k=>{document.documentElement.dataset.look=k;for(const n of['room','bloom'])document.getElementById('look-'+n).media=n===k?'all':'not all'};
{let k;try{k=localStorage.getItem('life21-look')}catch{}k=k||new URLSearchParams(location.search).get('look');setLook(k==='bloom'?k:'room')}</script>
"""
MOVED = """<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><title>21세기 말씀의 삶</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<script>location.replace('../?look=bloom'+location.hash)</script></head>
<body><p><a href="../?look=bloom">말씀의 삶 열기</a></p></body></html>
"""


def read(name):
    return (here / name).read_text(encoding='utf-8')


def swap(old, new):
    global page
    if page.count(old) != 1:
        raise SystemExit(f'base.html에서 한 곳만 있어야 할 글이 {page.count(old)}곳입니다: {old}')
    page = page.replace(old, new)


head, script = read('base.html').split('<script', 1)
page = head + '<script' + soften(script)  # 그림의 색은 파스텔톤으로
swap('<html lang="ko">', '<html lang="ko" data-theme="light">')  # 휴대폰이 어두운 화면이어도 파스텔톤으로 보인다
# 시리즈 고르기를 지도 안으로 옮긴 만큼 길을 아래에서 시작한다
swap('112+ST.length*42', '150+ST.length*33')
swap("V.kind==='lec'?104:68", "V.kind==='lec'?114:68")
swap('const top=38,', 'const top=86,')
swap("g0.style.top='7px'", "g0.style.top='56px'")
swap('d="M${P0[0]} 30L', 'd="M${P0[0]} 78L')
# 시리즈마다 다른 배경과 둥근 그림(places.js)을 여정 지도에 넣는다
a = page.index('${Array.from({length:26},(_,i)=>`<circle cx="${(i*71)%w}"')
b, c = page.index('<g transform="translate(${ex-34}', a), page.index('<path d="M${P0[0]} 78L', a)
page = page[:a] + "${look().bg==='home'?`" + page[b:c] + "`:''}" + page[c:]  # 하늘과 땅은 places.js의 drawSky()가 그리고 성만 남긴다
swap('<svg x="${p[0]-14*fr}" y="${p[1]-14*fr}"', '${look().ic?medal(look().ic[i],p[0],p[1],fr):`<svg x="${p[0]-14*fr}" y="${p[1]-14*fr}"')
swap("${FT[z[9]]('m'+i)}</g></svg>`", "${FT[z[9]]('m'+i)}</g></svg>`}`")
swap("mk('b','hm','본향')", "mk('b','hm',look().end)")
swap('/* 여정 지도 */', soften(read('places.js') + read('seasons.js')) + '/* 여정 지도 */')
swap('<div id="app">', '<div id="app"><div id="sky" aria-hidden="true"></div>')
# 원래 화면마다 붙은 <style>보다 뒤에 와야 이 모양이 이긴다
looks = ''.join(f'<style id="look-{n}">\n{read(n + ".css").replace("ART/", "art/")}</style>\n' for n in ('room', 'bloom'))
swap('<nav class="tb"', '<style>\n' + read('theme.css') + '</style>\n' + looks + PICK + '<nav class="tb"')
swap('/* 복사와 코드 */', read('theme.js') + '/* 복사와 코드 */')
root = here.parent
(root / 'index.html').write_text(page, encoding='utf-8')
(root / 'seasons').mkdir(exist_ok=True)
(root / 'seasons/index.html').write_text(MOVED, encoding='utf-8')
