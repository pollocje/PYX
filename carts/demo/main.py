# PYX demo cart
# arrows / WASD: move     Z: jump     X: switch camera
# The level lives in map.txt - open the MAP tab to edit it.
import math

def _init():
    global px, py, pz, vy, face, coins, got, overview, moving
    start = map_thing("player_start")
    px, py, pz = start.x, start.y, start.z
    vy = 0.0
    face = start.yaw
    got = 0
    overview = False
    moving = False
    # every "coin" thing placed in the map editor becomes a coin
    coins = [[c.x, c.y, c.z, True] for c in map_things("coin")]
    music("theme")  # sounds are made in the SOUND tab

def _update():
    global px, py, pz, vy, face, got, overview, moving
    spd = 6 * dt()
    mx = (1 if btn(1) else 0) - (1 if btn(0) else 0)
    mz = (1 if btn(3) else 0) - (1 if btn(2) else 0)
    moving = mx != 0 or mz != 0
    if moving:
        face = math.degrees(math.atan2(mx, -mz))
        # move one axis at a time so you slide along walls
        if not map_blocked(px + mx * spd, py, pz):
            px += mx * spd
        if not map_blocked(px, py, pz + mz * spd):
            pz += mz * spd

    # gravity + landing on whatever brush is below
    ground = map_floor(px, pz, py)
    if ground is None:
        ground = -50
    on_ground = py <= ground + 0.01
    if btnp(4) and on_ground:
        vy = 7
        sfx("jump")
        burst("dust", px, py + 0.1, pz)  # particles are made in the FX tab
    vy -= 20 * dt()
    py += vy * dt()
    if py <= ground:
        if vy < -4:  # landed hard
            burst("dust", px, ground + 0.1, pz)
        py = ground
        vy = 0
    if py < -20:  # fell off the world
        _init()

    if btnp(5):
        overview = not overview

    for c in coins:
        if c[3] and (c[0] - px) ** 2 + (c[2] - pz) ** 2 < 1.0 and abs(c[1] - py) < 1.5:
            c[3] = False
            got += 1
            sfx("coin")
            burst("coin", c[0], c[1] + 0.6, c[2])

def _draw():
    map_draw()  # sky, fog, sun and all brushes from map.txt

    if overview:
        cam_thing(map_thing("overview"))  # a camera placed in the map editor
    else:
        cam(px, py + 4, pz + 6, px, py + 0.5, pz, 60)

    for c in coins:
        if c[3]:
            cube(c[0], c[1] + 0.6 + math.sin(t() * 3 + c[0]) * 0.15, c[2], 0.5, 0.5, 0.1,
                 0xffd040, ry=t() * 180)

    # "tree" things placed in the MAP tab use the "tree" model from the MODEL tab
    for th in map_things("tree"):
        model("tree", th.x, th.y, th.z, ry=th.yaw)

    # the player (models/player.txt) - animations are made in the MODEL tab's ANIMATE mode
    model("player", px, py, pz, ry=face, anim="walk" if moving else "idle", t=t())

    # HUD
    rect(4, 4, 80, 14, 0x000000)
    text("COINS " + str(got) + "/" + str(len(coins)), 8, 6, 0xffd040)
    text("X: camera", 253, 226, 0x8b9bb4)
    if got == len(coins):
        text("YOU GOT THEM ALL!", 110, 110, 0xffffff)
