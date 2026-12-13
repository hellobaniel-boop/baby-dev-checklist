#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""투아이 아기 발달 체크리스트 아이콘 (192 / 512 / maskable-512 / apple-touch 180).

세이지·크림 톤의 육아수첩: 링 제본된 크림색 페이지, 웜 코랄 하트, 세이지 체크.
외부 이미지 없이 Pillow 로 직접 그린다.
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024

CREAM = (251, 249, 241)
PAPER = (255, 253, 246)
EDGE = (229, 224, 207)
SOFT = (234, 230, 214)
SAGE = (111, 138, 99)
SAGE_2 = (131, 156, 118)
CLAY = (185, 130, 90)


def rounded(draw, box, r, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def heart(draw, cx, cy, w, color):
    """간단한 하트: 원 두 개 + 아래 삼각형."""
    r = w * 0.27
    draw.ellipse([cx - w * 0.5, cy - w * 0.30, cx, cy + w * 0.20], fill=color)
    draw.ellipse([cx, cy - w * 0.30, cx + w * 0.5, cy + w * 0.20], fill=color)
    draw.polygon([(cx - w * 0.47, cy + w * 0.02), (cx + w * 0.47, cy + w * 0.02), (cx, cy + w * 0.56)], fill=color)


def art(size=S):
    img = Image.new("RGB", (size, size), CREAM)
    d = ImageDraw.Draw(img)
    # 아주 옅은 세이지 워시 (위쪽)
    for i in range(size // 2):
        a = int(26 * (1 - i / (size / 2)))
        d.line([(0, i), (size, i)], fill=(CREAM[0] - a // 9, CREAM[1] - a // 14, CREAM[2] - a // 4))

    k = size / 1024.0

    def sc(*vals):
        return [v * k for v in vals]

    # 페이지
    rounded(d, sc(206, 196, 818, 842), int(70 * k), fill=PAPER, outline=EDGE, width=max(2, int(7 * k)))
    # 제본 링
    for cx in (306, 410, 512, 614, 718):
        rounded(d, sc(cx - 15, 150, cx + 15, 214), int(15 * k), fill=SAGE_2)
        rounded(d, sc(cx - 15, 150, cx + 15, 168), int(9 * k), fill=SAGE)
    # 하트
    heart(d, 352 * k, 330 * k, 108 * k, CLAY)
    # 본문 줄
    for (x1, x2, y) in ((300, 726, 448), (300, 676, 524), (300, 726, 600), (300, 542, 676)):
        rounded(d, sc(x1, y, x2, y + 24), int(12 * k), fill=SOFT)
    # 체크 배지
    cx, cy, r = 664 * k, 720 * k, 104 * k
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=SAGE)
    d.line([(cx - 46 * k, cy + 4 * k), (cx - 12 * k, cy + 38 * k), (cx + 50 * k, cy - 34 * k)],
           fill=(255, 253, 246), width=max(3, int(20 * k)), joint="curve")
    return img


def main():
    base = art()
    base.resize((512, 512), Image.LANCZOS).save(os.path.join(HERE, "icon-512.png"))
    base.resize((192, 192), Image.LANCZOS).save(os.path.join(HERE, "icon-192.png"))
    base.resize((180, 180), Image.LANCZOS).save(os.path.join(HERE, "apple-touch-icon.png"))

    # maskable: 안전 영역(중앙 80%) 안에 들어오도록 축소해 크림 배경 위에 얹는다
    inner = int(S * 0.72)
    mask = Image.new("RGB", (S, S), CREAM)
    small = art(inner)
    mask.paste(small, ((S - inner) // 2, (S - inner) // 2))
    mask.resize((512, 512), Image.LANCZOS).save(os.path.join(HERE, "icon-maskable-512.png"))
    print("icons written")


if __name__ == "__main__":
    main()
