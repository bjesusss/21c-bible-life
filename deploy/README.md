# 클라우드플레어에 올리기

앱 화면, 글, 녹음을 모두 Pages 사이트 하나(21c-bible-life.pages.dev, 무료)에서 내보낸다. 이 저장소는 고치는 원본이다.

## 녹음을 이어서 올리기 (한 시간마다 자동으로 하는 일)

1. `python3 deploy/sync.py prepare` : 녹음 폴더에서 완성된 것만 받아 준비한다. "바뀐 것 없음"이면 끝낸다. voice.json에서 빠진(다시 검사 중인) 편은 이미 올린 녹음을 그대로 둔다. 일부러 내리려면 /tmp/cf/drop에 이름을 적는다. 그 밖에 올린 녹음이 빠지면 멈춘다.
2. 업로드 열쇠(GET /accounts/{id}/pages/projects/21c-bible-life/upload-token, 30분)를 D1(noeul-deploy)의 표 box에 `INSERT OR REPLACE INTO box VALUES('jwt-<숫자>', '{"jwt": "..."}', unixepoch()+1800)`로 넣는다. KV는 계정 전체 쓰기가 하루 1,000번이고 다른 일이 다 쓸 수 있어 쓰지 않는다.
3. `python3 deploy/sync.py upload jwt-<숫자> <묶음 이름>`
4. D1의 묶음(SELECT v FROM box WHERE k='m-...')에서 manifest와 headers(`_headers`)를 꺼내 POST .../deployments (branch=main)로 배포한다. 파일 수가 prepare가 말한 수와 같은지 먼저 본다.
5. `python3 deploy/sync.py check <묶음 이름>`

Worker noeul-deploy는 목록과 열쇠를 전달만 한다. 비밀 값 KEY는 작업 컴퓨터의 /tmp/cf/key와 같아야 하며, 잃어버리면 새로 만들어 둘 다 바꾼다. 다른 언어도 녹음 폴더만 다르게 하면 같은 방법이다.
화면을 고쳤을 때는 먼저 `python3 themes/build.py`를 실행한다.

글이 바뀐 편의 옛 녹음은 `deploy/stale.json`(이름과 옛 글자 수)에 적혀 있어 올리지 않는다. 파일은 녹음 폴더에 그대로 두고, 새 녹음이 오면 글자 수가 달라져 저절로 올라간다. 2026-12-31에 새 요약 193편과 강의안 9편을 적었다.

이미 올린 녹음의 소리나 시각이 바뀌어 있으면 `prepare`가 멈춘다. 일부러 바꾼 편이면 이름을 `/tmp/cf/replace`에 적고 다시 한 뒤, 올리고 나서 그 파일을 지운다.

## 알아 둘 것

왜 조각으로 나누나: Pages는 파일의 중간부터 보내 주지 않는다(Range 요청에도 200과 전체를 보냄, 2026-12-31 확인). 아이폰은 그러면 소리를 틀지 못한다.
한도(무료): 파일 하나 25MiB, 사이트마다 파일 20,000개. 40초 조각으로 한 언어가 약 7,000개이므로 두 언어까지 한 사이트에 들어간다.
`hls.js`는 hls.js 1.7.5 light(Apache-2.0)이며, 아이폰이 아닌 브라우저에서만 받는다.
