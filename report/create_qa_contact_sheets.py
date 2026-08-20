from pathlib import Path

from PIL import Image, ImageDraw


def main(folder: Path) -> None:
    files = sorted(folder.glob("page-*.png"))
    thumb = (420, 594)
    pad = 18
    for start in range(0, len(files), 8):
        batch = files[start : start + 8]
        sheet = Image.new(
            "RGB",
            (2 * thumb[0] + 3 * pad, 4 * thumb[1] + 5 * pad),
            (235, 238, 240),
        )
        draw = ImageDraw.Draw(sheet)
        for index, filename in enumerate(batch):
            page = Image.open(filename).convert("RGB")
            page.thumbnail(thumb)
            x = pad + (index % 2) * (thumb[0] + pad) + (thumb[0] - page.width) // 2
            y = pad + (index // 2) * (thumb[1] + pad) + (thumb[1] - page.height) // 2
            sheet.paste(page, (x, y))
            draw.text((x + 4, y + 4), filename.stem, fill=(180, 0, 0))
        sheet.save(folder / f"sheet-{start // 8 + 1}.jpg", quality=90)
    print(len(list(folder.glob("sheet-*.jpg"))))


if __name__ == "__main__":
    import sys

    main(Path(sys.argv[1]))
