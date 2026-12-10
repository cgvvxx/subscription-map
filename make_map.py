#!/usr/bin/env python3
"""수도권 청약 모집 중 공고 지도(map.png) 생성 — OSM 타일 + PIL.

지도 타일 위에 공고 위치를 번호 핀으로 찍고, 오른쪽 패널에 번호별 목록을 적는다.
"""
import io
import math
import os
import sys
import urllib.request
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
TILE = 256
UA = {"User-Agent": "subscription-map/1.0 (personal use)"}
ZOOM = 10
PANEL_W = 600

ITEMS = [
    dict(id=12, name="의정부우정 A-1블록", sub="LH 공공분양 · 의정부", lat=37.76013, lng=127.03232, new=False),
    dict(id=19, name="용인 동일하이빌 2단지", sub="민영 · 용인 처인", lat=37.16661, lng=127.31321, new=False),
    dict(id=20, name="병점복합타운 주복1", sub="LH 공공분양 · 화성", lat=37.20682, lng=127.03327, new=False),
    dict(id=24, name="용인 양지 서희스타힐스 하이뷰", sub="민영 · 용인 처인", lat=37.23677, lng=127.28022, new=False),
    dict(id=25, name="의정부법조타운 S1블록", sub="LH 공공분양 · 의정부", lat=37.72714, lng=127.09868, new=False),
    dict(id=26, name="의정부법조타운 S3블록", sub="LH 공공분양 · 의정부", lat=37.72457, lng=127.10201, new=False),
    dict(id=27, name="라온프라이빗 파크원", sub="민영 · 용인 원삼", lat=37.16150, lng=127.31663, new=False),
    dict(id=28, name="서울대벤처타운역 푸르지오", sub="민영 임의공급 · 서울 관악", lat=37.46069, lng=126.93263, new=True),
    dict(id=29, name="중앙하이츠 구성 플랫폼시티", sub="민영 무순위 · 용인 기흥", lat=37.29678, lng=127.11741, new=True),
]


def deg2num(lat, lng, z):
    n = 2.0 ** z
    x = (lng + 180.0) / 360.0 * n
    y = (1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n
    return x, y


def fetch_tile(z, x, y):
    url = f"https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def main():
    xs, ys = zip(*[deg2num(i["lat"], i["lng"], ZOOM) for i in ITEMS])
    pad = 0.55
    x0, x1 = math.floor(min(xs) - pad), math.floor(max(xs) + pad)
    y0, y1 = math.floor(min(ys) - pad), math.floor(max(ys) + pad)

    MW = (x1 - x0 + 1) * TILE
    MH = (y1 - y0 + 1) * TILE
    map_img = Image.new("RGB", (MW, MH), (245, 245, 245))

    for tx in range(x0, x1 + 1):
        for ty in range(y0, y1 + 1):
            try:
                tile = fetch_tile(ZOOM, tx, ty)
                map_img.paste(tile, ((tx - x0) * TILE, (ty - y0) * TILE))
            except Exception as e:  # noqa: BLE001
                print(f"tile {tx},{ty} failed: {e}", file=sys.stderr)

    canvas = Image.new("RGB", (MW + PANEL_W, MH), (255, 255, 255))
    canvas.paste(map_img, (0, 0))
    draw = ImageDraw.Draw(canvas)

    f_title = ImageFont.truetype(FONT_PATH, 38)
    f_pin = ImageFont.truetype(FONT_PATH, 22)
    f_name = ImageFont.truetype(FONT_PATH, 26)
    f_sub = ImageFont.truetype(FONT_PATH, 21)

    def px(pt):
        x, y = deg2num(pt["lat"] + pt.get("off_lat", 0), pt["lng"] + pt.get("off_lng", 0), ZOOM)
        return (x - x0) * TILE, (y - y0) * TILE

    # 핀 + 번호 (가까운 핀이 겹치면 표시상 살짝 띄운다)
    pin_pts = []
    for it in ITEMS:
        cx, cy = px(it)
        for _ in range(40):
            crowded = any((cx - ax) ** 2 + (cy - ay) ** 2 < 46 ** 2 for ax, ay in pin_pts)
            if not crowded:
                break
            cx -= 10  # 왼쪽으로 비켜 놓기
        pin_pts.append((cx, cy))
        it["_pin"] = (cx, cy)

    for it in ITEMS:
        cx, cy = it["_pin"]
        color = (22, 163, 74) if it["new"] else (37, 99, 235)
        r = 19
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color, outline=(255, 255, 255), width=3)
        label = str(it["id"])
        tb = draw.textbbox((0, 0), label, font=f_pin)
        draw.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2 - tb[1]), label,
                  font=f_pin, fill=(255, 255, 255))

    # 지도 위 제목
    title = "수도권 청약 모집 중 9건 · 2026-12-10"
    tb = draw.textbbox((0, 0), title, font=f_title)
    draw.rounded_rectangle([18, 18, 18 + tb[2] + 36, 18 + tb[3] + 30], radius=12, fill=(255, 255, 255))
    draw.text((36, 30), title, font=f_title, fill=(17, 24, 39))

    # 오른쪽 패널
    pxx = MW
    draw.rectangle([pxx, 0, pxx + 2, MH], fill=(226, 232, 240))
    tx0 = pxx + 40
    draw.text((tx0, 44), "모집 중 공고 목록", font=ImageFont.truetype(FONT_PATH, 32), fill=(17, 24, 39))
    draw.text((tx0, 96), "번호는 지도 핀 번호와 같아요", font=f_sub, fill=(107, 114, 128))

    y = 150
    for it in ITEMS:
        color = (22, 163, 74) if it["new"] else (37, 99, 235)
        draw.ellipse([tx0, y + 6, tx0 + 26, y + 32], fill=color)
        num = str(it["id"])
        tb = draw.textbbox((0, 0), num, font=f_pin)
        draw.text((tx0 + 13 - (tb[2] - tb[0]) / 2, y + 19 - (tb[3] - tb[1]) / 2 - tb[1]), num,
                  font=f_pin, fill=(255, 255, 255))
        draw.text((tx0 + 40, y), it["name"], font=f_name, fill=(17, 24, 39))
        draw.text((tx0 + 40, y + 34), it["sub"], font=f_sub, fill=(75, 85, 99))
        y += 78

    # 하단 범례
    ly = MH - 96
    draw.rounded_rectangle([tx0 - 16, ly, MW + PANEL_W - 32, ly + 76], radius=10, fill=(248, 250, 252))
    draw.ellipse([tx0, ly + 14, tx0 + 20, ly + 34], fill=(22, 163, 74))
    draw.text((tx0 + 30, ly + 10), "12/10 신규 2건", font=f_sub, fill=(17, 24, 39))
    draw.ellipse([tx0, ly + 44, tx0 + 20, ly + 64], fill=(37, 99, 235))
    draw.text((tx0 + 30, ly + 40), "기존 모집 중 7건", font=f_sub, fill=(17, 24, 39))
    draw.text((tx0 - 16, ly - 34), "※ 서로 가까운 공고(19·27, 25·26)는 겹치지 않게 핀을 살짝 띄워 표시",
              font=ImageFont.truetype(FONT_PATH, 17), fill=(120, 120, 120))

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map.png")
    canvas.save(out, optimize=True)
    print(f"saved {out} {canvas.size}")


if __name__ == "__main__":
    main()
