#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把自有封面图接入站点：按书目 id 批量转换、压缩、生成缩略图，并回写 products.json。

用法：
    python3 tools/import_covers.py --src /path/to/covers        # 文件名形如 1769.jpg / 1769_唐县志.png
    python3 tools/import_covers.py --src covers --size 700 --quality 80

规则：
- 文件名以书目 id 开头即可，例如 1769.jpg、1769_唐县志.webp、1769-cover.png
- 输出 source/images/cover/<id>.jpg（详情页用，长边 ≤ --size）
- 输出 source/images/cover/thumb/<id>.jpg（列表页用，宽 ≤ --thumb）
- 同步把 products.json 的 cover / thumb 字段指到新文件；未匹配到的图会列出来
- 只处理你自己拥有或已获授权的图片，脚本本身不下载任何网络图片
"""
import argparse
import json
import os
import re
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("需要 Pillow：pip install pillow")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "source", "_data", "xianzhi", "products.json")
COVER_DIR = os.path.join(ROOT, "source", "images", "cover")
THUMB_DIR = os.path.join(COVER_DIR, "thumb")
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def flatten(img):
    """带透明通道的图铺白底，避免转 JPG 后变黑。"""
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(img, mask=img.split()[-1])
        return bg
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="封面图所在文件夹")
    ap.add_argument("--size", type=int, default=600, help="详情页封面长边像素，默认 600")
    ap.add_argument("--thumb", type=int, default=140, help="列表缩略图正方形边长，默认 140（原站为 135）")
    ap.add_argument("--quality", type=int, default=82, help="JPEG 质量，默认 82")
    ap.add_argument("--keep-svg", action="store_true", help="保留被替换掉的 <id>.svg 占位图")
    args = ap.parse_args()

    os.makedirs(COVER_DIR, exist_ok=True)
    os.makedirs(THUMB_DIR, exist_ok=True)

    products = json.load(open(DATA, encoding="utf-8"))
    by_id = {p["id"]: p for p in products}

    files = [
        f for f in os.listdir(args.src)
        if os.path.splitext(f)[1].lower() in EXTS and os.path.isfile(os.path.join(args.src, f))
    ]

    matched, skipped = [], []
    for name in files:
        m = re.match(r"^(\d+)", name)
        if not m:
            skipped.append(name)
            continue
        pid = int(m.group(1))
        if pid not in by_id:
            skipped.append(name)
            continue

        src = os.path.join(args.src, name)
        try:
            im = flatten(Image.open(src))
        except Exception as e:
            print(f"[skip] {name}: 打不开（{e}）")
            skipped.append(name)
            continue

        cover = im.copy()
        cover.thumbnail((args.size, int(args.size * 4 / 3)), Image.LANCZOS)
        cover_path = os.path.join(COVER_DIR, f"{pid}.jpg")
        cover.save(cover_path, "JPEG", quality=args.quality, optimize=True, progressive=True)

        # 正方形白底画布：书封面等比缩放后居中，与原站 135x135 缩略图观感一致
        box = args.thumb
        thumb = im.copy()
        thumb.thumbnail((box, box), Image.LANCZOS)
        canvas = Image.new("RGB", (box, box), (255, 255, 255))
        canvas.paste(thumb, ((box - thumb.width) // 2, (box - thumb.height) // 2))
        thumb = canvas
        thumb_path = os.path.join(THUMB_DIR, f"{pid}.jpg")
        thumb.save(thumb_path, "JPEG", quality=args.quality, optimize=True, progressive=True)

        by_id[pid]["cover"] = f"/images/cover/{pid}.jpg"
        by_id[pid]["thumb"] = f"/images/cover/thumb/{pid}.jpg"
        matched.append(pid)

    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=1)

    removed = 0
    if not args.keep_svg:
        for pid in matched:
            svg = os.path.join(COVER_DIR, f"{pid}.svg")
            if os.path.exists(svg):
                os.remove(svg)
                removed += 1
        print(f"清理占位图 {removed} 个")

    print(f"导入 {len(matched)} 张，跳过 {len(skipped)} 个文件")
    if skipped:
        print("未匹配（文件名需以书目 id 开头）：", ", ".join(sorted(skipped)[:20]))
    print(f"输出目录：{COVER_DIR} 与 {THUMB_DIR}")
    print("下一步：npm run clean && npm run build")


if __name__ == "__main__":
    main()
