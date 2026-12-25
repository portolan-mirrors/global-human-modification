"""Draw the catalog icon: nine steps of viridis, the overall index's ramp, as a
3 x 3 grid from unmodified (top left) to fully modified (bottom right). It is not a logo of The Nature Conservancy or the authors,
which this mirror does not use.

    python tools/icon.py      # writes catalog/_assets/icon.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import palettes  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "catalog" / "_assets" / "icon.png"
SIZE, GAP = 256, 10


def main() -> None:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cell = (SIZE - 4 * GAP) // 3
    table = palettes.lut("overall")
    for i in range(9):
        colour = "{:02x}{:02x}{:02x}".format(*table[round(i * 255 / 8)])
        x = GAP + (i % 3) * (cell + GAP)
        y = GAP + (i // 3) * (cell + GAP)
        draw.rounded_rectangle([x, y, x + cell, y + cell], radius=14, fill="#" + colour)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT, optimize=True)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
