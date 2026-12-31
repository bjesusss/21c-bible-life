"""영어판 en/index.html을 만든다. 노을 버전(맨 위 index.html)의 화면 글을 themes/en의 영어로 바꾼다.
themes/build.py가 끝에서 부른다. 영어로 옮기지 않은 한글이 남으면 알려 주고 멈춘다."""
import hashlib
import json
import pathlib
import re

here = pathlib.Path(__file__).parent
root = here.parent.parent
BOOKS = ('Genesis Exodus Leviticus Numbers Deuteronomy Joshua Judges Ruth 1_Samuel 2_Samuel 1_Kings 2_Kings 1_Chronicles 2_Chronicles Ezra '
         'Nehemiah Esther Job Psalms Proverbs Ecclesiastes Song_of_Songs Isaiah Jeremiah Lamentations Ezekiel Daniel Hosea Joel Amos Obadiah Jonah '
         'Micah Nahum Habakkuk Zephaniah Haggai Zechariah Malachi Matthew Mark Luke John Acts Romans 1_Corinthians 2_Corinthians Galatians Ephesians '
         'Philippians Colossians 1_Thessalonians 2_Thessalonians 1_Timothy 2_Timothy Titus Philemon Hebrews James 1_Peter 2_Peter 1_John 2_John '
         '3_John Jude Revelation').split()
HAN = re.compile('[가-힣]')


def strip(t):
    """설명글(주석)은 화면에 보이지 않으므로 뺀다"""
    t = re.sub(r'/\*(?:(?!\*/).)*[가-힣](?:(?!\*/).)*\*/', '', t, flags=re.S)
    t = re.sub(r'(?m)^\s*//.*$', '', t)
    return re.sub(r"(?m)(?<=[;,{ ])// [^'\"`\n]*[가-힣][^'\"`\n]*$", '', t)


def build():
    page = (root / 'index.html').read_text(encoding='utf-8')
    page = re.sub(r'<meta name="claude:search"[^>]*>', '', page)
    page = strip(page)

    def one(a, b, n=1):
        nonlocal page
        if page.count(a) < n:
            raise SystemExit(f'영어판: 바꿀 글을 찾지 못했습니다: {a[:90]}')
        page = page.replace(a, b)

    def sub(a, f, fl=0):
        nonlocal page
        page, k = re.subn(a, f, page, flags=fl)
        if not k:
            raise SystemExit(f'영어판: 바꿀 코드를 찾지 못했습니다: {a[:90]}')

    one('<html lang="ko"', '<html lang="en"')
    # 제목과 성경 범위
    T = json.loads((here / 'titles.json').read_text(encoding='utf-8'))
    for k, p in (('onestory', 'os'), ('knowledge', 'kn'), ('walk', 'wk'), ('prayer', 'pr')):
        a = page.index(f"{k}:{{name:'")
        b = page.index('`', page.index('v:`', a) + 3)
        head, body = page[a:b].split('v:`', 1)
        out = []
        for l in body.split('\n'):
            f = l.split('|')
            if f[0].isdigit():
                f[1], f[2] = T[f'{p}{int(f[0]):03d}']
            out.append('|'.join(f))
        page = page[:a] + head + 'v:`' + '\n'.join(out) + page[b:]
    for i in ('in001', 'in002', 'in003', 'in004', 'in005', 'ossp'):
        t = 'So This Is What the Bible Is About' if i == 'ossp' else T[i][0]
        page = re.sub(rf'({i}\|[^|\n]*\|)[^|\n]*\|', lambda m: m[1] + t + '|', page, count=1)
    # 묻는 질문
    q = (here / 'questions.txt').read_text(encoding='utf-8').strip().split('\n')
    it = iter(q)
    page, n = re.subn(r'(?m)^"[^"\n]*[가-힣][^"\n]*"(,?)$', lambda m: json.dumps(next(it), ensure_ascii=False) + m[1], page)
    if n != len(q):
        raise SystemExit(f'영어판: 질문 수가 다릅니다 {n} {len(q)}')
    # 성경 책 이름: 이름 안의 숫자(1 Samuel)와 장 수가 섞이지 않게 따로 만든다
    m = re.search(r"const BN='([^']*)'\.split\(' '\)\.map\(x=>\[x\.replace\(/\\d\+/,''\),\+x\.match\(/\\d\+/\)\[0\]\]\);", page)
    ch = [int(re.search(r'\d+$', x)[0]) for x in m[1].split(' ')]
    page = page.replace(m[0], 'const BN=' + json.dumps([[b.replace('_', ' '), c] for b, c in zip(BOOKS, ch)], separators=(',', ':')) + ';')
    # 화면 글
    exec((here / 'code.py').read_text(encoding='utf-8'), {'one': one, 'sub': sub, 're': re, 'VERSES': (here / 'verses.json').read_text(encoding='utf-8').strip()})
    for l in (here / 'ui.txt').read_text(encoding='utf-8').split('\n'):
        if l.strip():
            a, b = l.split('\t')
            one(a, b)
    left = [l.strip() for l in page.split('\n') if HAN.search(l)]
    left = [(HAN.search(l).start(), l) for l in left]
    if left:
        for p, l in left[:60]:
            print('  남은 한글:', l[max(0, p - 60):p + 60])
        raise SystemExit(f'영어판: 옮기지 않은 줄 {len(left)}개')
    old = re.search(r"const BUILD='([0-9a-f]{12})'", page)
    page = page.replace(old[0], "const BUILD='0'")
    ver = hashlib.sha1(page.encode('utf-8')).hexdigest()[:12]
    page = page.replace("const BUILD='0'", f"const BUILD='{ver}'")
    (root / 'en').mkdir(exist_ok=True)
    (root / 'en/index.html').write_text(page, encoding='utf-8')
    (root / 'en/version.txt').write_text(ver + '\n', encoding='utf-8')
    print('영어판', len(page))


if __name__ == '__main__':
    build()
