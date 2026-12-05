# Draws the OUTBREAK item icons (discs/outbreak/textures/items.png): pixel art, one 40 x 40 tile per item.
#
#   python tools/outbreak/make_items.py
#
# Tile i holds item i of ICONS (the order the game's ITEMS use for "icon"): upright in row 0 at (i*40, 0),
# turned on its side in row 1 at (i*40, 40). An icon fills its item's cells, less a pixel all round:
# 18 x 18 for 1x1, 18 x 38 for 1x2, 38 x 38 for 2x2. Magazines are drawn by the game itself.
import os

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "discs", "outbreak", "textures", "items.png")
T = 40
CLEAR = (0, 0, 0, 0)


def beans(d):  # a tin can with an orange label
    d.rectangle((4, 2, 13, 15), fill=(150, 154, 160))
    d.rectangle((4, 2, 13, 3), fill=(190, 194, 200))
    d.rectangle((4, 5, 13, 12), fill=(214, 110, 40))
    d.rectangle((6, 7, 11, 10), fill=(240, 220, 170))
    d.rectangle((7, 8, 10, 9), fill=(140, 60, 30))
    d.rectangle((4, 14, 13, 15), fill=(110, 114, 120))
    d.line((5, 2, 5, 15), fill=(200, 204, 210))


def chips(d):  # a crinkled snack bag
    d.polygon([(4, 3), (13, 3), (14, 15), (3, 15)], fill=(236, 196, 50))
    d.rectangle((3, 2, 14, 3), fill=(200, 160, 30))
    d.rectangle((3, 14, 14, 15), fill=(200, 160, 30))
    d.rectangle((4, 7, 13, 10), fill=(200, 40, 40))
    d.ellipse((6, 8, 9, 11), fill=(250, 230, 150))
    for x in range(4, 14, 2):
        d.point((x, 2), fill=(160, 120, 20))


def water(d):  # a plastic bottle, 1x2
    d.rectangle((7, 2, 10, 4), fill=(40, 100, 200))        # cap
    d.rectangle((6, 5, 11, 8), fill=(170, 210, 236))       # neck
    d.rectangle((4, 9, 13, 35), fill=(150, 200, 236))
    d.rectangle((4, 16, 13, 24), fill=(60, 140, 210))      # label
    d.rectangle((6, 18, 11, 21), fill=(230, 240, 250))
    d.line((5, 10, 5, 34), fill=(220, 240, 252))           # shine
    d.rectangle((4, 34, 13, 35), fill=(120, 170, 210))


def bandage(d):  # a rolled bandage with its end loose
    d.ellipse((2, 4, 13, 14), fill=(236, 232, 222))
    d.ellipse((5, 7, 10, 11), fill=(200, 196, 186))
    d.ellipse((6, 8, 9, 10), fill=(170, 166, 156))
    d.rectangle((10, 11, 16, 14), fill=(236, 232, 222))
    d.line((3, 6, 3, 12), fill=(250, 248, 242))
    d.rectangle((7, 3, 8, 4), fill=(200, 40, 40))          # a red cross stamp
    d.rectangle((6, 4, 9, 4), fill=(200, 40, 40))


def pills(d):  # an orange pill bottle with a white cap
    d.rectangle((4, 2, 13, 5), fill=(240, 240, 236))
    d.rectangle((4, 5, 13, 5), fill=(200, 200, 196))
    d.rectangle((5, 6, 12, 15), fill=(226, 130, 40))
    d.rectangle((5, 8, 12, 12), fill=(246, 244, 236))
    d.rectangle((6, 9, 9, 9), fill=(80, 80, 90))
    d.rectangle((6, 11, 10, 11), fill=(80, 80, 90))
    d.line((6, 6, 6, 15), fill=(246, 170, 90))


def shirt(d, body, dark, hood=False, zip_=False):  # a top laid flat, 2x2
    d.polygon([(10, 4), (14, 3), (24, 3), (28, 4), (36, 11), (31, 16), (28, 13), (28, 35), (10, 35), (10, 13),
               (7, 16), (2, 11)], fill=body)
    d.line((10, 13, 10, 35), fill=dark)
    d.line((28, 13, 28, 35), fill=dark)
    d.rectangle((10, 34, 28, 35), fill=dark)
    if hood:
        d.ellipse((13, 0, 25, 9), fill=dark)
        d.ellipse((15, 2, 23, 8), fill=body)
        d.rectangle((13, 22, 25, 28), fill=dark)       # front pocket
        d.rectangle((14, 23, 24, 27), fill=body)
        d.line((17, 8, 17, 14), fill=(230, 230, 230))  # drawstrings
        d.line((21, 8, 21, 14), fill=(230, 230, 230))
    else:
        d.arc((14, -1, 24, 7), 0, 180, fill=dark, width=2)
    if zip_:
        d.line((19, 8, 19, 34), fill=(60, 60, 60))


def tshirt(d):
    shirt(d, (196, 52, 48), (140, 30, 30))


def hoodie(d):
    shirt(d, (70, 90, 120), (46, 60, 84), hood=True)


def jeans(d):  # folded jeans, 2x2
    blue, dark, stitch = (60, 84, 130), (42, 60, 98), (200, 160, 80)
    d.rectangle((5, 3, 33, 9), fill=dark)              # waistband
    d.rectangle((17, 4, 20, 8), fill=(160, 150, 120))  # button
    d.polygon([(5, 9), (33, 9), (34, 35), (21, 35), (19, 18), (17, 35), (4, 35)], fill=blue)
    d.line((19, 18, 19, 10), fill=dark)
    d.line((5, 12, 14, 12), fill=stitch)               # pocket stitching
    d.line((24, 12, 33, 12), fill=stitch)
    d.line((4, 35, 17, 35), fill=dark)
    d.line((21, 35, 34, 35), fill=dark)


def rounds(d, n, h, tip, x0=2, y0=1):
    """A row of loose cartridges in the top half of the cell (the stack's count goes bottom right):
    brass cases, copper tips."""
    brass, light, dark, copper = (212, 166, 64), (240, 210, 120), (150, 110, 40), (186, 110, 60)
    for i in range(n):
        x = x0 + i * 4
        d.rectangle((x, y0 + tip, x + 2, y0 + h), fill=brass)
        d.line((x, y0 + tip, x, y0 + h), fill=light)
        d.line((x, y0 + h, x + 2, y0 + h), fill=dark)
        d.rectangle((x, y0 + 1, x + 2, y0 + tip - 1), fill=copper)
        d.point((x + 1, y0), fill=copper)


def ammo_pistol(d):  # short, round-nosed, two rows
    rounds(d, 3, 5, 2, 3, 0)
    rounds(d, 4, 5, 2, 1, 5)


def ammo_rifle(d):  # long and pointed
    rounds(d, 4, 11, 4, 1, 0)


ICONS = [None, None, beans, chips, water, bandage, pills, tshirt, hoodie, jeans, ammo_pistol, ammo_rifle]  # 0, 1: mags
SIZES = [(1, 1), (1, 2), (1, 1), (1, 1), (1, 2), (1, 1), (1, 1), (2, 2), (2, 2), (2, 2), (1, 1), (1, 1)]


def main():
    sheet = Image.new("RGBA", (T * len(ICONS), T * 2), CLEAR)
    for i, (fn, (w, h)) in enumerate(zip(ICONS, SIZES)):
        if not fn:
            continue
        tile = Image.new("RGBA", (w * 20 - 2, h * 20 - 2), CLEAR)
        fn(ImageDraw.Draw(tile))
        sheet.paste(tile, (i * T, 0))
        sheet.paste(tile.transpose(Image.Transpose.ROTATE_90), (i * T, T))  # on its side: top goes left
    sheet.save(OUT)
    print("wrote", os.path.normpath(OUT), sheet.size)


if __name__ == "__main__":
    main()
