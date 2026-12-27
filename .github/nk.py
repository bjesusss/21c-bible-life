"""새번역 낭독 재생목록을 읽어 nk.json(성경 66권 순서의 영상 주소)을 고친다."""
import datetime, json, re, sys, time, urllib.error, urllib.request

LIST = 'PLGDBYNaZA-CY'
OUT = 'nk.json'
BOOKS = '''창세기 출애굽기 레위기 민수기 신명기 여호수아 사사기 룻기 사무엘상 사무엘하 열왕기상 열왕기하 역대상 역대하
에스라 느헤미야 에스더 욥기 시편 잠언 전도서 아가 이사야 예레미야 예레미야애가 에스겔 다니엘 호세아 요엘 아모스 오바댜
요나 미가 나훔 하박국 스바냐 학개 스가랴 말라기 마태복음 마가복음 누가복음 요한복음 사도행전 로마서 고린도전서 고린도후서
갈라디아서 에베소서 빌립보서 골로새서 데살로니가전서 데살로니가후서 디모데전서 디모데후서 디도서 빌레몬서 히브리서 야고보서
베드로전서 베드로후서 요한일서 요한이서 요한삼서 유다서 요한계시록'''.split()
ALIAS = {'사무엘기상': '사무엘상', '사무엘기하': '사무엘하', '역대지상': '역대상', '역대지하': '역대하',
         '애가': '예레미야애가', '요한1서': '요한일서', '요한2서': '요한이서', '요한3서': '요한삼서', '계시록': '요한계시록'}


def get(url):
    req = urllib.request.Request(url, headers={'Accept-Language': 'ko', 'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=40) as r:
        return r.read().decode('utf-8')


def playlist():
    """재생목록에 있는 (영상 id, 제목)을 순서대로 돌려준다."""
    page = get(f'https://www.youtube.com/playlist?list={LIST}&hl=ko')
    m = re.search(r'var ytInitialData = (\{.*?\});</script>', page, re.S)
    found = []

    def walk(o):
        if isinstance(o, dict):
            v = o.get('lockupViewModel')
            if v:
                title = v.get('metadata', {}).get('lockupMetadataViewModel', {}).get('title', {}).get('content', '')
                found.append((v.get('contentId', ''), title))
            v = o.get('playlistVideoRenderer')
            if v:
                found.append((v.get('videoId', ''), ''.join(r['text'] for r in v.get('title', {}).get('runs', []))))
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)

    if m:
        walk(json.loads(m[1]))
    return [(i, t) for i, t in found if re.fullmatch(r'[\w-]{11}', i)]


def book(title):
    """제목의 한 칸이 성경 책 이름과 똑같을 때만 그 책의 번호를 돌려준다."""
    if '새번역' not in title:
        return None
    hits = set()
    for part in re.split(r'[|｜]', title):
        p = re.sub(r'\s', '', part)
        for name in (p, ALIAS.get(p), p[:-1] if p[-1:] in ('기', '서') else None):
            if name in BOOKS:
                hits.add(BOOKS.index(name))
                break
    return hits.pop() if len(hits) == 1 else None


def gone(video):
    """영상이 지워졌거나 비공개가 되었는지 확인한다. 확실하지 않으면 그대로 둔다."""
    try:
        get(f'https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video}&format=json')
    except urllib.error.HTTPError as e:
        return e.code in (400, 401, 403, 404)
    except OSError:
        pass
    return False


def main():
    with open(OUT, encoding='utf-8') as f:
        old = json.load(f)
    videos = []
    for n in range(3):
        try:
            videos = playlist()
        except (OSError, ValueError) as e:
            print('재생목록을 읽지 못함:', e)
        if videos:
            break
        time.sleep(20)
    if not videos:
        sys.exit('재생목록에서 영상을 찾지 못해 아무것도 바꾸지 않았습니다.')
    new = {}
    for video, title in videos:
        i = book(title)
        if i is None:
            print('책을 알 수 없어 건너뜀:', video, title)
        else:
            new[i] = video  # 같은 책이 둘이면 뒤에 올라온 것을 쓴다
    out = []
    for i, was in enumerate(old['videos']):
        now = new.get(i) or ('' if was and gone(was) else was)
        if now != was:
            print(BOOKS[i], was or '(없음)', '->', now or '(없음)')
        out.append(now)
    # 매달 한 번은 기록을 남긴다. 60일 동안 변화가 없는 공개 저장소에서는 예약 실행이 꺼지기 때문이다.
    month = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m')
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump({'checked': month, 'videos': out}, f, ensure_ascii=False, indent=0)
        f.write('\n')
    print(len(videos), '개 확인,', sum(map(bool, out)), '권 연결')


if __name__ == '__main__':
    main()
