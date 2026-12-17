"""Shop order, credit cost, primary rounds per second and magazine size."""
from functools import lru_cache
from PIL import Image, ImageDraw

COLUMNS = (
    (("Sidearms", ("Classic", "Shorty", "Frenzy", "Ghost", "Bandit", "Sheriff")),),
    (("SMGs", ("Stinger", "Spectre")), ("Shotguns", ("Bucky", "Judge"))),
    (("Rifles", ("Bulldog", "Guardian", "Phantom", "Vandal", "Warden")),),
    (("Sniper rifles", ("Marshal", "Outlaw", "Operator")), ("Machine guns", ("Ares", "Odin"))),
)
GUNS = {
    "Classic": (0, 6.75, 12), "Shorty": (300, 3, 2), "Frenzy": (450, 10, 15),
    "Ghost": (500, 6.75, 13), "Bandit": (600, 5.1, 8), "Sheriff": (800, 4, 6),
    "Stinger": (1100, 16, 20), "Spectre": (1600, 13.33, 30),
    "Bucky": (850, 1.1, 5), "Judge": (1850, 3.5, 5),
    "Bulldog": (2050, 10, 24), "Guardian": (2250, 5.25, 12),
    "Phantom": (2900, 11, 30), "Vandal": (2900, 9.75, 25), "Warden": (2900, 7, 18),
    "Marshal": (950, 1.5, 5), "Outlaw": (2400, 2.75, 2), "Operator": (4700, .6, 5),
    "Ares": (1600, 13, 50), "Odin": (3200, 12, 100),
}
# Non-precision / heavy weapons grayed out in the burst macro grid.
DISABLED_GUNS = frozenset({
    "Shorty", "Bucky", "Judge",
    "Marshal", "Outlaw", "Operator",
    "Ares", "Odin",
})
# Accurate burst shot ceiling per weapon before recoil/spread breaks off target.
MAX_SHOTS = {
    "Classic": 2, "Frenzy": 3, "Ghost": 2, "Bandit": 1, "Sheriff": 1,
    "Stinger": 3, "Spectre": 4,
    "Bulldog": 3, "Guardian": 2, "Phantom": 4, "Vandal": 3, "Warden": 2,
}
DEFAULT_SHOTS = {
    "Classic": 2, "Frenzy": 3, "Ghost": 2, "Bandit": 1, "Sheriff": 1,
    "Stinger": 3, "Spectre": 3,
    "Bulldog": 3, "Guardian": 1, "Phantom": 3, "Vandal": 2, "Warden": 2,
}
# Minimum full recoil/spread recovery times (ms).
RECOVERY_MS = {
    "Classic": 280, "Frenzy": 300,
    "Ghost": 330, "Bandit": 400, "Sheriff": 750,
    "Stinger": 325, "Spectre": 325,
    "Bulldog": 350, "Guardian": 350, "Phantom": 350, "Vandal": 375, "Warden": 375,
}


@lru_cache(maxsize=200)
def icon(name, width, height, color="#e4ebef"):
    """Original side profiles, drawn on a 200 by 64 design grid."""
    mask = Image.new("L", (800, 256))
    draw = ImageDraw.Draw(mask)

    def shape(*coords, fill=255):
        draw.polygon([4 * v for v in coords], fill)

    def box(x, y, right, bottom, fill=255):
        shape(x,y, right,y, right,bottom, x,bottom, fill=fill)

    if name in COLUMNS[0][0][1]:
        tip = {"Classic":76, "Shorty":119, "Frenzy":72, "Ghost":83, "Bandit":90, "Sheriff":107}[name]
        shape(8,14, 14,9, tip,9, tip,23, 54,26, 46,35, 29,35, 24,54, 3,54, 13,24, 6,23)
        shape(32,26, 47,26, 43,32, 30,32, fill=0)
        box(12,6,18,10)
        box(tip-7,5,tip-3,10)
        if name == "Ghost":
            box(82,14,90,19)
            box(89,10,137,22)
        if name == "Shorty":
            box(55,22,119,30)
            box(59,30,95,34)
        if name == "Frenzy":
            box(52,21,65,46)
            box(2,52,27,61)
        if name in ("Sheriff","Bandit"):
            box(19,7,50,27)
            box(24,12,43,14,0)
            box(55,19,tip-6,21,0)
            if name == "Sheriff":
                box(75,22,107,28)
        for x in range(15,26,4):
            box(x,12,x+1,19,0)
    else:
        sniper = name in ("Marshal","Operator","Outlaw")
        heavy = name in ("Odin","Ares","Judge")
        compact = name in ("Stinger","Spectre","Bulldog")
        end = 111 if compact else 127 if sniper else 144
        shape(2,23, 44,23, 53,18, end-7,18, end,23, end,32, 102,36,
              97,41, 67,41, 57,59, 43,59, 51,36, 36,36, 6,49, 2,48)
        shape(69,34, 88,34, 85,39, 65,39, fill=0)
        if name not in ("Marshal","Bucky","Vandal","Bulldog"):
            shape(10,29, 40,29, 14,40, fill=0)
        tip = 128 if compact else 197 if sniper else 176
        box(end-2,23,tip,28)
        box(tip-12,21,tip,30)
        if name in ("Spectre","Phantom"):
            box(end+4,19,tip+14,32)
        if sniper:
            box(61,12,86,20)
            box(40,6,109,12)
            box(35,3,54,15)
            shape(91,6, 104,1, 119,1, 119,16, 104,16, 91,12)
            box(69,1,78,7)
            if name == "Outlaw":
                box(125,30,192,35)
            if name == "Operator":
                box(82,35,103,51)
                box(171,19,198,33)
                shape(122,30,128,30,153,50,147,50)
        elif name == "Bucky":
            box(105,29,170,34)
            box(97,31,141,40)
        elif heavy:
            box(41,15,end-10,40)
            box(87,39,117,59)
            if name == "Odin":
                box(80,34,129,62)
                box(42,6,87,18)
                box(48,10,81,15,0)
                box(143,30,190,36)
            if name == "Judge":
                draw.ellipse((317,121,454,249),255)
                draw.ellipse((350,154,421,216),0)
                box(139,17,155,34)
        elif name == "Bulldog":
            box(8,17,65,36)
            shape(22,33,40,33,46,60,29,60)
            box(35,10,98,20)
            box(43,13,86,17,0)
        else:
            skew = {"Vandal":16, "Guardian":2, "Stinger":-10, "Warden":-5}.get(name,7)
            length = 49 if name=="Guardian" else 62
            shape(83,32, 100,32, 102+skew,length-4, 85+skew,length, 84,48)
            box(51,15,96,18)
            box(end-8,12,end-4,22)
            if name in ("Guardian","Warden","Spectre"):
                box(55,8,85,17)
                box(59,10,79,14,0)
        for x in range(end-30,end-8,6):
            box(x,23,x+3,26,0)
        box(53,24,76,26,0)
    mask = mask.crop(mask.getbbox())
    ratio = min(width/mask.width, height/mask.height, height/200)
    mask = mask.resize((round(mask.width*ratio), round(mask.height*ratio)), Image.Resampling.LANCZOS)
    out = Image.new("RGBA", mask.size, color)
    out.putalpha(mask)
    return out
