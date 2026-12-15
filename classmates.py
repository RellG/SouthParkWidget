"""Qt paper cutouts based on the supplied character lineup."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPen, QPolygonF

CAST = {
    "stan": "Stan Marsh", "kyle": "Kyle Broflovski",
    "cartman": "Eric Cartman", "kenny": "Kenny McCormick",
    "butters": "Butters Stotch", "tweek": "Tweek Tweak",
    "bebe": "Bebe Stevens", "jimmy": "Jimmy Valmer", "chef": "Chef",
}
SKIN = "#ffdab4"
DARK = "#30242a"
COLORS = {
    "stan": ("#a85f54", "#de1a43"), "kyle": ("#ff6927", "#48bd38"),
    "cartman": ("#d81b3f", "#ffdf32"), "kenny": ("#ff6221", "#894029"),
    "butters": ("#55cbb1", "#f5cca5"), "tweek": ("#807c60", SKIN),
    "bebe": ("#db2544", SKIN), "jimmy": ("#fff431", SKIN),
    "chef": ("#d92741", "#805342"),
}


def draw(p, who, left, right, closed, arms=False):
    shirt, glove = COLORS[who]
    lean = right - left
    down = max(left, right)
    skin = "#805342" if who == "chef" else "#f5cca5" if who == "butters" else SKIN

    def fill(color):
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))

    def oval(x, y, rx, ry, color, angle=0):
        p.save()
        p.translate(x, y)
        p.rotate(angle)
        fill(color)
        p.drawEllipse(QRectF(-rx, -ry, rx*2, ry*2))
        p.restore()

    def poly(color, *pts):
        fill(color)
        p.drawPolygon(QPolygonF([QPointF(*point) for point in pts]))

    def box(x, y, w, h, r, color):
        fill(color)
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def line(x, y, xx, yy, width, color=DARK):
        p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x, y), QPointF(xx, yy))

    if arms:
        for side, target, strike in [(-1, 78, left), (1, 268, right)]:
            shoulder = 170 + side*(69 if who == "cartman" else 49)
            end = target - side*7*(1-strike)
            y = 132 + strike*(41 if side < 0 else 37)
            elbow = (shoulder+end)/2 + side*8
            for width, color in ((30, QColor(shirt).darker(125)), (27, shirt)):
                line(shoulder, 144, elbow, 153, width, color)
                line(elbow, 153, end, y, width, color)
            if who == "chef":
                line(elbow, 153, end, y, 23, skin)
            if who == "jimmy":
                line(end, y-15, end, y+16, 5, "#786e89")
                line(end-11, y-15, end+11, y-15, 6, "#a59cad")
            oval(end, y+1, 16, 13, QColor(glove).darker(125))
            oval(end, y, 15.5, 12.5, glove)
            oval(end-side*12, y-5, 6, 6, glove)
        return

    if who == "bebe":
        for side in (-1, 1):
            for i in range(6):
                oval(170+side*(50+i*2), 60+i*19, 16, 21, "#ffca23")
    wide = 100 if who == "cartman" else 69
    box(170-wide, 106, 2*wide, 111, 42, shirt)
    if who == "chef":
        box(125, 121, 90, 72, 5, "white")
        for x in (130, 200):
            line(x, 113, x+8, 150, 10, "white")
        p.setPen(QColor(DARK))
        font = QFont("Arial", -1, QFont.Bold)
        font.setPixelSize(18)
        p.setFont(font)
        p.drawText(127, 143, 86, 24, Qt.AlignCenter, "CHEF")
    else:
        line(170, 128, 170, 178, 1.4, QColor(shirt).darker(175))
        if who == "kyle":
            for x in (135, 183):
                box(x, 141, 22, 21, 1, "#933b22")
                box(x+1.5, 142, 19, 18, 1, shirt)
                line(x, 142, x+11, 150, 1.5, "#933b22")
                line(x+11, 150, x+22, 142, 1.5, "#933b22")
        if who in ("stan", "cartman", "tweek", "bebe"):
            for i in range(3):
                oval(163, 143+11*i, 2, 2, DARK)
        if who == "stan":
            oval(170, 125, 57, 14, "#df173f")

    p.save()
    p.translate(170+4*lean, 78+4*down)
    p.rotate(lean*(6 if who == "tweek" else 3))
    p.translate(-170, -78)
    if who == "kenny":
        oval(170, 76, 74, 68, shirt)
        oval(170, 78, 55, 47, "#c44917")
        oval(170, 77, 49, 43, "#8c4126")
        poly(skin, (170,34),(193,54),(199,79),(192,98),(170,119),
             (148,98),(141,79),(147,54))
        for side in (-1, 1):
            line(170, 122, 170+side*5, 137, 1.5, "#782f1c")
    else:
        rx = 85 if who == "cartman" else 60 if who == "chef" else 68
        oval(170, 75, rx, 60, skin)
    if who == "stan":
        oval(170, 50, 68, 36, "#4b629e")
        oval(170, 74, 68, 29, skin)
        poly("#de1642", (100,47),(123,41),(152,38),(185,38),(217,41),
             (240,47),(240,58),(216,52),(184,49),(152,49),(123,52),(100,58))
        for i in range(12):
            a = i*math.pi/6
            line(170, 15, 170+12*math.cos(a), 15+12*math.sin(a), 4, "#d71940")
    elif who == "kyle":
        box(105, 9, 130, 48, 10, "#50c93b")
        box(115, 33, 110, 23, 1, "#269539")
        for side in (-1, 1):
            oval(170+side*66, 79, 10, 32, "#4bc838", -side*18)
    elif who == "cartman":
        oval(170, 54, 80, 43, "#41b5bd")
        oval(170, 81, 84, 40, skin)
        poly("#ffda26", (87,57),(116,45),(148,40),(185,39),(220,44),
             (253,55),(253,61),(220,51),(185,46),(148,46),(116,51),(87,63))
        for i in range(6):
            oval(151+i*7, 13-4*math.sin(i*.6), 6, 5, "#ffda26")
        line(120, 117, 145, 128, 1, "#b58471")
        line(145, 128, 196, 128, 1, "#b58471")
        line(196, 128, 220, 117, 1, "#b58471")
    elif who == "butters":
        poly("#f7f031", (100,50),(148,23),(128,4),(168,16),(204,3),
             (193,17),(226,36),(192,31),(217,59),(170,35),(131,61),(146,36))
    elif who == "tweek":
        poly("#fff72c", (107,85),(79,79),(104,65),(75,60),(106,46),(88,25),
             (127,32),(119,4),(150,17),(171,9),(200,16),(210,7),(209,23),
             (248,16),(228,38),(263,42),(237,57),(264,78),(234,69),(250,105),
             (221,81),(212,55),(203,62),(190,36),(184,52),(173,35),(166,52),
             (151,36),(147,52),(131,39),(127,61),(118,54),(111,107))
    elif who == "bebe":
        for i in range(15):
            a = math.pi*i/14
            oval(170+62*math.cos(a), 71-54*math.sin(a), 13, 14, "#ffce28")
        oval(140, 37, 30, 11, "#ffce28", -28)
    elif who == "jimmy":
        for i in range(13):
            t = i*math.pi/12
            oval(170+61*math.cos(t), 67-45*math.sin(t), 14, 17, "#793e2f")
        poly("#793e2f", (103,78),(99,36),(129,22),(138,12),(146,18),
             (185,7),(205,17),(230,30),(232,66),(215,48),(198,50),
             (188,43),(173,57),(158,49),(125,57),(116,81))
    elif who == "chef":
        oval(170, 115, 56, 29, "#3b2425")
        oval(170, 110, 25, 8, skin)
        box(118, 24, 104, 32, 2, "#bbaea9")
        box(119, 24, 102, 31, 2, "#fffefa")
        for x in (122, 146, 170, 194, 218):
            oval(x, 19, 19, 16, "#c5bab4")
        for x in (122, 146, 170, 194, 218):
            oval(x, 19, 18, 15, "#fffefa")
        for x in (142, 168, 198):
            line(x, 32, x, 43, 1, "#bbaea9")

    eye = 14 if who == "kenny" else 17 if who == "chef" else 19
    for side in (-1, 1):
        x = 170 + side*eye
        y = 78 + (side*3 if who == "jimmy" else 0)
        if closed:
            line(x-eye*.8, y, x, y+3, 2.4)
            line(x, y+3, x+eye*.8, y, 2.4)
        else:
            oval(x, y, eye+1, 20, "#fffefd", side*-16)
            oval(x-side*7+lean*3, y, 2.7, 2.9, "#201e27")
    if who != "kenny":
        y = 111 if who == "chef" else 115
        curve = 3 if who in ("jimmy", "chef") else -2
        line(160, y, 169, y+curve, 1.6)
        line(169, y+curve, 179, y, 1.6)
    p.restore()
