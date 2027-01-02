"""base.html(기능이 모두 들어 있는 원본)에 theme.css와 theme.js를 얹어 두 버전을 만든다.
맨 위 index.html은 노을 버전(성경의 네 장소), seasons/index.html은 계절 버전이다.
고칠 때는 base.html을 고치고 저장소 맨 위에서 `python3 themes/build.py`를 한 번 실행한다. 만들어진 index.html은 직접 고치지 않는다.
강의 자료(notes, ms, audio)와 휴대폰에 저장된 기록은 두 버전이 함께 쓴다."""
import pathlib

from pastel import soften

here = pathlib.Path(__file__).parent
page = ''
# 화면을 넘길 때 그림이 늦게 뜨지 않도록 미리 받아 둔다
PRELOAD = "setTimeout(()=>{for(const k of['read','qt','lec'])new Image().src=`%s/%s-${k}.webp`},300);\n"


def read(name):
    return (here / name).read_text(encoding='utf-8')


def swap(old, new):
    global page
    if page.count(old) != 1:
        raise SystemExit(f'base.html에서 한 곳만 있어야 할 글이 {page.count(old)}곳입니다: {old}')
    page = page.replace(old, new)


def build(folder, look, more=''):
    """folder: 저장소 안에서 만들 곳. look: 통독, 큐티, 강의의 모양. more: places.js 뒤에 더할 그림과 배경"""
    art = '../art' if folder else 'art'
    global page
    head, script = read('base.html').split('<script', 1)
    page = head + '<script' + soften(script)  # 그림의 색은 파스텔톤으로
    swap('<html lang="ko">', '<html lang="ko" data-theme="light">')  # 휴대폰이 어두운 화면이어도 파스텔톤으로 보인다
    if folder:  # 한 칸 아래 폴더에서도 같은 자료를 읽는다
        swap("fetch('notes/", "fetch('../notes/")
        swap('fetch(`notes/', 'fetch(`../notes/')
        swap('fetch(`ms/', 'fetch(`../ms/')
        swap('fetch(`fw/', 'fetch(`../fw/')
        swap("FWI='fw/img/'", "FWI='../fw/img/'")
        swap("const AD='audio/'", "const AD='../audio/'")
        swap("VCU='voice/'", "VCU='../voice/'")
    # 시리즈 고르기를 지도 안으로 옮긴 만큼 길을 아래에서 시작한다
    swap('112+ST.length*52', 'SHM()?36+ST.length*46:116+ST.length*31')
    swap("V.kind==='lec'?104:68", "V.kind==='lec'?114:68")
    swap('const top=38,', 'const top=SHM()?6:92,')
    swap("g0.style.top='7px'", "g0.style.top=SHM()?'-99px':'62px'")
    swap('d="M${P0[0]} 30L', 'd="M${P0[0]} ${SHM()?P0[1]:84}L')
    # 시리즈마다 다른 배경과 둥근 그림(places.js)을 여정 지도에 넣는다
    a, b = page.index('${Array.from({length:26},(_,i)=>`<circle cx="${(i*71)%w}"'), page.index('<path d="M${P0[0]} ${SHM()?P0[1]:84}L')
    page = page[:a] + '${look()?scape(w,h,look()):`' + page[a:b] + '`}' + page[b:]
    swap('<svg x="${p[0]-14*fr}" y="${p[1]-14*fr}"', '${look()?medal(look().ic[i],p[0],p[1],fr):`<svg x="${p[0]-14*fr}" y="${p[1]-14*fr}"')
    swap("${FT[z[9]]('m'+i)}</g></svg>`", "${FT[z[9]]('m'+i)}</g></svg>`}`")
    swap("mk('b','hm','본향')", "mk('b','hm',look()?.end||'본향')")
    swap('/* 여정 지도 */', soften(read('places.js') + more) + '/* 여정 지도 */')
    # 원래 화면마다 붙은 <style>보다 뒤에 와야 이 버전의 모양이 이긴다
    swap('<nav class="tb"', '<style>\n' + read('theme.css') + read(look).replace('ART/', art + '/') + '</style>\n<nav class="tb"')
    # 그림 배경을 쓰는 버전만 미리 받는다(노을은 그림 배경을 쓰지 않는다)
    pre = PRELOAD % (art, look[:-4]) if 'ART/' in read(look) else ''
    swap('/* 복사와 코드 */', read('theme.js') + pre + '/* 복사와 코드 */')
    out = here.parent / folder
    out.mkdir(exist_ok=True)
    # 새 판 알림: 화면 내용의 지문을 넣고 version.txt에도 같은 값을 쓴다
    import hashlib
    ver = hashlib.sha1(page.encode('utf-8')).hexdigest()[:12]
    page = page.replace("const BUILD='__BUILD__'", f"const BUILD='{ver}'")
    (out / 'index.html').write_text(page, encoding='utf-8')
    (out / 'version.txt').write_text(ver + '\n', encoding='utf-8')


build('', 'room.css')
build('seasons', 'bloom.css', read('seasons.js'))

# 영어판 en/index.html: 노을 버전의 화면 글을 영어로 바꾼다
import runpy
runpy.run_path(str(here / 'en' / 'build.py'), run_name='__main__')
