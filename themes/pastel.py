"""그림의 색을 북유럽풍 파스텔톤으로 바꾼다. 색의 종류는 그대로 두고, 밝게 올리고 채도를 낮춘다.
build.py가 지도와 풍경에 쓰고, art.js가 통독, 큐티, 강의 그림에 쓴다(표준 입력을 바꾸어 표준 출력으로 낸다)."""
import math
import re
import sys

DARK, LIGHT = .6, .985  # 가장 어두운 색과 가장 밝은 색이 갈 밝기(0~1)
CHROMA, MOST = .62, .078  # 채도를 줄이는 비율과 넘지 못할 채도


def soften_one(hexa):
    h = hexa[1:]
    if len(h) == 3:
        h = ''.join(c * 2 for c in h)
    r, g, b = ((v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))
    # OKLab: 눈에 보이는 밝기와 채도를 따로 다룬다
    l = (.4122214708 * r + .5363325363 * g + .0514459929 * b) ** (1 / 3)
    m = (.2119034982 * r + .6806995451 * g + .1073969566 * b) ** (1 / 3)
    s = (.0883024619 * r + .2817188376 * g + .6299787005 * b) ** (1 / 3)
    L = .2104542553 * l + .7936177850 * m - .0040720468 * s
    A = 1.9779984951 * l - 2.4285922050 * m + .4505937099 * s
    B = .0259040371 * l + .7827717662 * m - .8086757660 * s
    c = math.hypot(A, B)
    z = min(c * CHROMA, MOST) / c if c > 1e-6 else 0
    L, A, B = DARK + (LIGHT - DARK) * L, A * z, B * z
    l, m, s = (L + .3963377774 * A + .2158037573 * B) ** 3, (L - .1055613458 * A - .0638541728 * B) ** 3, (L - .0894841775 * A - 1.2914855480 * B) ** 3
    out = (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.7076147010 * s)
    return '#' + ''.join('%02x' % round(255 * min(1, max(0, 12.92 * v if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055))) for v in out)


def soften(text):
    return re.sub(r'#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b', lambda m: soften_one(m[0]), text)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.write(soften(sys.stdin.read()))
