# 클라우드플레어에 올리기

앱 화면, 글, 녹음을 모두 Pages 사이트 하나(21c-bible-life.pages.dev, 무료)에서 내보낸다. 이 저장소는 고치는 원본이다.

1. `python3 themes/build.py` (themes를 고쳤을 때)
2. `python3 deploy/build.py /tmp/cf/site <m4a 폴더>` : 앱에 필요한 파일만 모으고 m4a를 40초 조각으로 나눈다.
3. 업로드 열쇠(GET /accounts/{id}/pages/projects/21c-bible-life/upload-token, 30분 동안만 쓸 수 있음)를 파일에 넣고 `python3 deploy/upload.py /tmp/cf/files.json <열쇠 파일>`
4. `/tmp/cf/manifest.json`을 manifest로 배포를 만든다(POST .../deployments, branch=main, `_headers` 함께). 새 배포는 그 전체 목록으로 바뀌므로 녹음 폴더를 빼면 녹음이 사라진다.

왜 조각으로 나누나: Pages는 파일의 중간부터 보내 주지 않는다(Range 요청에도 200과 전체를 보냄, 2026-12-31 확인). 아이폰은 그러면 소리를 틀지 못한다.
한도(무료): 파일 하나 25MiB, 사이트마다 파일 20,000개. 40초 조각으로 한 언어가 약 7,000개이므로 두 언어까지 한 사이트에 들어간다.
`hls.js`는 hls.js 1.7.5 light(Apache-2.0)이며, 아이폰이 아닌 브라우저에서만 받는다.
