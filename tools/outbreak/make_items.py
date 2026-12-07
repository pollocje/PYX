# Draws the OUTBREAK item icons (discs/outbreak/textures/items.png): pixel art, one 80 x 80 tile per item.
#
#   python tools/outbreak/make_items.py
#
# Tile i holds item i of ICONS (the order the game's ITEMS use for "icon"): as it lies by default in row 0 at (i*80, 0),
# turned on its side in row 1 at (i*80, 80). An icon fills its item's cells, less a pixel all round:
# 18 x 18 for 1x1, 18 x 38 for 1x2, 38 x 38 for 2x2, 78 x 18 for 4x1.
# Weapons lie flat (w > h), handle or stock on the left. Magazines are drawn by the game itself.
import os

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "discs", "outbreak", "textures", "items.png")
T = 80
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


def tshirt_white(d):
    shirt(d, (226, 224, 218), (176, 174, 168))


def bottle_empty(d):  # the water bottle with nothing in it
    d.rectangle((7, 2, 10, 4), fill=(40, 100, 200))
    d.rectangle((6, 5, 11, 8), fill=(196, 214, 226))
    d.rectangle((4, 9, 13, 35), fill=(186, 206, 220))
    d.rectangle((4, 16, 13, 24), fill=(60, 140, 210))
    d.rectangle((6, 18, 11, 21), fill=(230, 240, 250))
    d.line((5, 10, 5, 34), fill=(236, 244, 250))
    d.line((12, 26, 12, 33), fill=(160, 180, 196))      # a crumple
    d.rectangle((4, 34, 13, 35), fill=(160, 180, 196))


def backpack(d, w, h, body, dark, strap, extra=None):
    """A pack seen from the front, filling a w x h pixel tile."""
    d.rounded_rectangle((3, 6, w - 4, h - 3), 4, fill=body)
    d.rectangle((3, 6, w - 4, 12), fill=dark)                       # the lid
    d.rectangle((w // 2 - 2, 10, w // 2 + 1, 14), fill=(200, 190, 150))  # buckle
    d.rounded_rectangle((8, h // 2 + 2, w - 9, h - 7), 3, fill=dark)   # front pocket
    d.line((9, h // 2 + 5, w - 10, h // 2 + 5), fill=body)              # its zip
    d.arc((w // 2 - 6, 0, w // 2 + 5, 10), 180, 360, fill=strap, width=2)  # grab handle
    if extra:
        extra(d)


def daypack(d):
    backpack(d, 58, 58, (52, 80, 110), (40, 62, 86), (34, 48, 62))


def pack30(d):
    backpack(d, 58, 78, (106, 80, 56), (84, 62, 42), (58, 44, 32))


def pack60(d):
    def bedroll(d):
        d.rounded_rectangle((6, 0, 71, 7), 3, fill=(74, 106, 58))
        d.line((20, 0, 20, 7), fill=(40, 40, 44))
        d.line((57, 0, 57, 7), fill=(40, 40, 44))
    backpack(d, 78, 78, (168, 64, 46), (122, 44, 32), (42, 42, 46), bedroll)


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


def bat(d):  # 4x1: knob, taped handle, the barrel thickening to the right
    wood, light, dark, tape = (176, 138, 88), (206, 172, 120), (130, 100, 62), (44, 44, 50)
    d.rectangle((1, 6, 3, 12), fill=dark)                      # knob
    d.rectangle((4, 8, 26, 10), fill=tape)                     # handle
    for x in range(6, 26, 4):
        d.line((x, 8, x + 1, 10), fill=(70, 70, 78))
    d.polygon([(27, 8), (46, 6), (46, 12), (27, 10)], fill=wood)  # taper
    d.rectangle((46, 5, 75, 13), fill=wood)                    # barrel
    d.rectangle((76, 6, 76, 12), fill=dark)
    d.line((30, 8, 75, 6), fill=light)                         # shine
    d.line((46, 13, 76, 13), fill=dark)


def axe(d):  # 4x2: a yellow haft, red head, steel edge up top, the pick below
    haft, haft_d, red, red_d, steel = (216, 176, 48), (170, 136, 30), (178, 42, 34), (130, 28, 24), (196, 200, 208)
    d.rectangle((2, 18, 66, 21), fill=haft)
    d.line((2, 21, 66, 21), fill=haft_d)
    d.rectangle((2, 17, 12, 22), fill=(44, 44, 50))            # rubber grip
    d.polygon([(60, 15), (70, 15), (73, 6), (75, 2), (75, 17), (70, 24), (60, 24)], fill=red)  # head + blade
    d.polygon([(73, 3), (76, 1), (77, 1), (77, 18), (75, 18)], fill=steel)                   # the edge
    d.polygon([(60, 24), (70, 24), (66, 34), (64, 34)], fill=red_d)                          # the pick
    d.line((65, 34, 65, 36), fill=steel)


def crowbar(d):  # 3x1: red bar, the hook curling up at the right, chisel at the left
    red, red_d, light, steel = (148, 38, 32), (100, 24, 20), (190, 80, 70), (100, 104, 112)
    d.rectangle((4, 11, 48, 13), fill=red)
    d.line((4, 11, 48, 11), fill=light)
    d.line((4, 13, 48, 13), fill=red_d)
    d.polygon([(1, 13), (4, 11), (4, 13)], fill=steel)        # chisel end
    d.arc((44, 3, 56, 15), 270, 90, fill=red, width=3)         # the hook
    d.rectangle((47, 2, 50, 4), fill=steel)                    # claw


def pistol(d):  # 2x1: slide on top, grip down at the left
    steel, light, dark, grip = (78, 82, 92), (120, 124, 134), (44, 46, 52), (90, 70, 54)
    d.rectangle((5, 3, 34, 8), fill=steel)
    d.line((5, 3, 34, 3), fill=light)
    for x in range(8, 16, 2):
        d.line((x, 4, x, 7), fill=dark)                        # slide serrations
    d.rectangle((9, 9, 30, 10), fill=dark)                     # frame
    d.polygon([(7, 10), (16, 10), (14, 17), (6, 17)], fill=grip)
    d.arc((16, 8, 24, 15), 0, 180, fill=dark)                  # trigger guard
    d.point((33, 2), fill=light)                               # front sight


def rifle(d):  # 4x2: wood stock left, receiver, magazine down, barrel right
    wood, wood_d, steel, light, dark = (138, 92, 54), (100, 66, 38), (80, 84, 94), (110, 114, 124), (40, 42, 48)
    d.polygon([(1, 14), (22, 12), (22, 22), (1, 26)], fill=wood)        # stock
    d.line((1, 14, 22, 12), fill=(168, 118, 74))
    d.line((1, 26, 22, 22), fill=wood_d)
    d.rectangle((22, 10, 52, 20), fill=steel)                  # receiver + handguard
    d.line((22, 10, 52, 10), fill=light)
    d.rectangle((30, 6, 44, 8), fill=dark)                     # sight rail
    d.polygon([(26, 21), (32, 21), (30, 30), (25, 30)], fill=dark)       # pistol grip
    d.polygon([(36, 21), (43, 21), (46, 33), (39, 34)], fill=(62, 64, 72))  # curved magazine
    d.rectangle((52, 13, 75, 15), fill=dark)                   # barrel
    d.rectangle((72, 11, 74, 12), fill=dark)                   # front sight


def ammo_357(d):  # .357 magnum: longer cases than 9 mm, flat-nosed, two rows
    rounds(d, 3, 7, 2, 3, 0)
    rounds(d, 4, 7, 2, 1, 7)


def ammo_12ga(d):  # shotgun shells: red hulls, brass heads
    red, red_l, red_d, brass, dark = (176, 40, 34), (214, 80, 66), (120, 24, 20), (212, 166, 64), (150, 110, 40)
    for i in range(3):
        x = 1 + i * 6
        d.rectangle((x, 1, x + 4, 9), fill=red)
        d.line((x, 1, x, 9), fill=red_l)
        d.line((x + 4, 1, x + 4, 9), fill=red_d)
        d.rectangle((x, 10, x + 4, 12), fill=brass)
        d.line((x, 12, x + 4, 12), fill=dark)


def ammo_30c(d):  # .30 carbine: small straight cases, round noses, two rows
    rounds(d, 4, 6, 2, 1, 0)
    rounds(d, 4, 6, 2, 1, 7)


def ammo_308(d):  # .308: big bottlenecked rifle rounds
    rounds(d, 3, 12, 5, 2, 0)


def revolver(d):  # 2x1: barrel right, cylinder, wooden grip down at the left
    steel, light, dark, wood = (88, 92, 102), (132, 136, 146), (44, 46, 52), (118, 78, 48)
    d.rectangle((15, 3, 35, 6), fill=steel)                    # barrel
    d.line((15, 3, 35, 3), fill=light)
    d.rectangle((15, 7, 30, 8), fill=dark)                     # ejector rod
    d.rectangle((9, 2, 15, 9), fill=steel)                     # cylinder
    d.line((9, 5, 15, 5), fill=dark)
    d.point((7, 1), fill=dark)                                 # hammer
    d.polygon([(4, 7), (10, 9), (9, 17), (3, 16)], fill=wood)
    d.arc((9, 7, 16, 14), 0, 180, fill=dark)                   # trigger guard
    d.point((35, 2), fill=light)


def shotgun(d):  # 4x1: stock left, the action, two barrels to the right
    wood, wood_d, steel, light, dark = (138, 92, 54), (100, 66, 38), (80, 84, 94), (124, 128, 138), (40, 42, 48)
    d.polygon([(1, 7), (20, 6), (22, 10), (1, 14)], fill=wood)   # stock
    d.line((1, 7, 20, 6), fill=(168, 118, 74))
    d.line((1, 14, 22, 10), fill=wood_d)
    d.rectangle((21, 5, 30, 10), fill=steel)                   # action
    d.rectangle((30, 4, 76, 5), fill=light)                    # top barrel
    d.rectangle((30, 6, 76, 7), fill=steel)                    # bottom barrel
    d.rectangle((32, 8, 50, 10), fill=wood)                    # fore-end
    d.arc((22, 8, 28, 14), 0, 180, fill=dark)


def carbine(d):  # 4x1: a short all-wood rifle, small magazine
    wood, wood_d, steel, dark = (150, 100, 58), (108, 72, 40), (80, 84, 94), (40, 42, 48)
    d.polygon([(1, 7), (18, 6), (20, 11), (1, 14)], fill=wood)   # butt
    d.line((1, 14, 20, 11), fill=wood_d)
    d.rectangle((18, 6, 52, 10), fill=wood)                    # stock
    d.line((18, 10, 52, 10), fill=wood_d)
    d.rectangle((22, 4, 36, 5), fill=steel)                    # receiver
    d.rectangle((52, 6, 74, 7), fill=dark)                     # barrel
    d.rectangle((44, 5, 46, 10), fill=steel)                   # barrel band
    d.rectangle((30, 11, 34, 16), fill=dark)                   # magazine
    d.point((73, 5), fill=dark)


def hunting(d):  # 4x1: bolt-action with a scope on top
    wood, wood_d, steel, dark = (126, 82, 46), (92, 58, 32), (80, 84, 94), (30, 32, 36)
    d.polygon([(1, 9), (18, 8), (21, 13), (1, 16)], fill=wood)   # butt
    d.line((1, 16, 21, 13), fill=wood_d)
    d.rectangle((18, 9, 50, 12), fill=wood)                    # stock
    d.rectangle((22, 7, 34, 8), fill=steel)                    # receiver
    d.rectangle((34, 8, 76, 9), fill=steel)                    # barrel
    d.rectangle((20, 2, 40, 4), fill=dark)                     # scope
    d.rectangle((38, 1, 41, 5), fill=dark)
    d.line((25, 5, 25, 6), fill=dark)
    d.line((35, 5, 35, 6), fill=dark)
    d.point((22, 10), fill=steel)                              # bolt knob


ICONS = [None, None, beans, chips, water, bandage, pills, tshirt, hoodie, jeans, ammo_pistol, ammo_rifle, bat, axe, crowbar,
         pistol, rifle, tshirt_white, bottle_empty, daypack, pack30, pack60,
         revolver, shotgun, carbine, hunting, ammo_357, ammo_12ga, ammo_30c, ammo_308]  # 0, 1: mags
SIZES = [(1, 1), (1, 2), (1, 1), (1, 1), (1, 2), (1, 1), (1, 1), (2, 2), (2, 2), (2, 2), (1, 1), (1, 1), (4, 1), (4, 2), (3, 1), (2, 1), (4, 2), (2, 2), (1, 2), (3, 3), (3, 4), (4, 4),
         (2, 1), (4, 1), (4, 1), (4, 1), (1, 1), (1, 1), (1, 1), (1, 1)]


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
