"""index.html(지금 버전)에 theme.css와 theme.js를 얹어 sunset/index.html(노을 지도 버전)을 만든다.
index.html을 고친 뒤 저장소 맨 위에서 `python3 sunset/build.py`를 한 번 실행하면 고친 기능이 이 버전에도 들어간다.
강의 자료(notes, ms, audio)와 휴대폰에 저장된 기록은 두 버전이 함께 쓴다."""
import pathlib

here = pathlib.Path(__file__).parent
page = (here.parent / 'index.html').read_text(encoding='utf-8')


def swap(old, new):
    global page
    if page.count(old) != 1:
        raise SystemExit(f'index.html에서 한 곳만 있어야 할 글이 {page.count(old)}곳입니다: {old}')
    page = page.replace(old, new)


swap("fetch('notes/", "fetch('../notes/")
swap('fetch(`notes/', 'fetch(`../notes/')
swap('fetch(`ms/', 'fetch(`../ms/')
swap("const AD='audio/'", "const AD='../audio/'")
# 시리즈 고르기를 지도 안으로 옮긴 만큼 길을 아래에서 시작한다
swap('112+ST.length*42', '150+ST.length*33')
swap("V.kind==='lec'?104:68", "V.kind==='lec'?114:68")
swap('const top=38,', 'const top=86,')
swap("g0.style.top='7px'", "g0.style.top='56px'")
swap('d="M${P0[0]} 30L', 'd="M${P0[0]} 78L')
# 원래 화면마다 붙은 <style>보다 뒤에 와야 이 버전의 모양이 이긴다
swap('<nav class="tb"', '<style>\n' + (here / 'theme.css').read_text(encoding='utf-8') + '</style>\n<nav class="tb"')
swap('/* 복사와 코드 */', (here / 'theme.js').read_text(encoding='utf-8') + '/* 복사와 코드 */')
(here / 'index.html').write_text(page, encoding='utf-8')
