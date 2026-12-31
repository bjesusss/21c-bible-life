# 정한 시간만큼 기다렸다가 새로 끝난 조각만 잠가서 올릴 자리에 둔다
rm -f /tmp/up/out.enc; e=$(( $(date +%s) + $1 )); touch /tmp/up/list
while [ $(date +%s) -lt $e ]; do pgrep -f tts/ms.py > /dev/null || break; sleep 5; done
tail -n 3 /tmp/in/log; pgrep -f tts/ms.py > /dev/null || { echo ended; grep -oE '^[A-Za-z.]+(Error|Exception)|line [0-9]+' /tmp/in/err | tail -4; }
cd /tmp/out; N=$(for f in *.json; do [ -f "$f" ] && { grep -qx "$f" /tmp/up/list || echo "$f"; }; done)
[ -n "$N" ] || exit 0
cp stat.txt /tmp/up/stat.txt; F=""; for f in $N; do F="$F $f ${f%.json}.flac"; done
tar cf - $F stat.txt | openssl enc -aes-256-cbc -pbkdf2 -iter 300000 -pass file:/tmp/lock/key -out /tmp/up/out.enc && echo "$N" >> /tmp/up/list
echo "$N" | wc -l
