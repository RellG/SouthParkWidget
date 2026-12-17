"""Qt paper cutouts based on the supplied character lineup."""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPen, QPolygonF, QPainterPath

CAST = {
    "stan": "Stan Marsh", "kyle": "Kyle Broflovski",
    "cartman": "Eric Cartman", "kenny": "Kenny McCormick",
    "butters": "Butters Stotch", "tweek": "Tweek Tweak",
    "bebe": "Bebe Stevens", "jimmy": "Jimmy Valmer", "chef": "Chef",
}
SKIN = "#ffdbb4"
DARK = "#30242a"
COLORS = {
    "stan": ("#81413c", "#bf0029"), "kyle": ("#ff631a", "#47c72e"),
    "cartman": ("#f00336", "#ffe600"), "kenny": ("#ff5913", "#672a12"),
    "butters": ("#73c5ad", SKIN), "tweek": ("#81866e", SKIN),
    "bebe": ("#b10326", "#a69c75"), "jimmy": ("#e4f636", SKIN),
    "chef": ("#d92741", "#805342"),
}


def draw(p, who, left, right, closed, arms=False):
    shirt, glove = COLORS[who]
    lean = right - left
    down = max(left, right)
    skin = "#85591f" if who == "chef" else SKIN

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

    def curve(start, control, end, width=1.3, color=DARK):
        path = QPainterPath(QPointF(*start))
        path.quadTo(QPointF(*control), QPointF(*end))
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(path)

    def cap(x, y, w, top, band, height, color, trim):
        path = QPainterPath(QPointF(x-w, y))
        path.cubicTo(x-w*.86, top, x+w*.86, top, x+w, y)
        path.quadTo(x, y-band, x-w, y)
        fill(color)
        p.drawPath(path)
        rim = QPainterPath(QPointF(x-w-1, y))
        rim.quadTo(x, y-band, x+w+1, y)
        rim.lineTo(x+w+1, y+height)
        rim.quadTo(x, y-band+height, x-w-1, y+height)
        fill(trim)
        p.drawPath(rim)

    if arms:
        for side, target, strike in [(-1, 78, left), (1, 268, right)]:
            shoulder = 170 + side*(69 if who == "cartman" else 49)
            end = target - side*7*(1-strike)
            y = 142 + strike*(31 if side < 0 else 27) - down*(1-strike)*6
            elbow = (shoulder+end)/2 + side*4
            for width, color in ((28, QColor(shirt).darker(145)), (26, shirt)):
                line(shoulder, 144, elbow, 153, width, color)
                line(elbow, 153, end, y, width, color)
            if who == "chef":
                line(elbow, 153, end, y, 23, skin)
            if who == "jimmy":
                for dx in (-9, 9):
                    line(end+dx, y-21, end+dx, y+10, 3, "#89848b")
                for dy in (-22, -15, -8):
                    line(end-12, y+dy, end+12, y+dy, 4, "#beb8ae")
            oval(end, y+1, 16, 13, QColor(glove).darker(125))
            oval(end, y, 15.5, 12.5, glove)
            oval(end-side*12, y-4, 5.3, 5.3, QColor(glove).darker(150))
            oval(end-side*12, y-4, 4.5, 4.5, glove)
        return

    if who == "bebe":
        for side in (-1, 1):
            for i in range(6):
                oval(170+side*(50+i*2), 60+i*19, 16, 21, "#ffe500")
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
        oval(170, 81, 54, 46, "#672a12")
        oval(170, 80, 53, 45, shirt)
        oval(170, 77, 47, 42, "#562212")
        face = QPainterPath(QPointF(170,35))
        face.quadTo(232,78,170,119)
        face.quadTo(108,78,170,35)
        fill(skin)
        p.drawPath(face)
        for side in (-1, 1):
            line(170, 122, 170+side*5, 137, 1.5, "#782f1c")
    else:
        rx = 87 if who == "cartman" else 60 if who == "chef" else 67
        oval(170, 75, rx, 63, skin)
    if who == "stan":
        cap(170, 55, 66, -2, 18, 13, "#394b88", "#ba0025")
        for i in range(12):
            a = i*math.pi/6
            line(170, 15, 170+12*math.cos(a), 15+12*math.sin(a), 4, "#d71940")
    elif who == "kyle":
        box(103, 6, 134, 52, 11, "#47c530")
        for side in (-1, 1):
            oval(170+side*68, 79, 12, 34, "#47c530", -side*21)
        box(114, 31, 112, 32, 1, "#05973a")
        oval(170, 64, 56, 6, skin)
    elif who == "cartman":
        cap(170, 65, 86, -8, 42, 6, "#36c1c0", "#ffe320")
        for i in range(6):
            oval(151+i*7, 13-4*math.sin(i*.6), 6, 5, "#ffda26")
        curve((100,104),(170,165),(240,104),1,"#79534a")
        curve((161,122),(170,124),(179,122),1,"#79534a")
    elif who == "butters":
        poly("#ffe700", (103,46),(142,21),(120,4),(169,18),(202,3),
             (190,16),(225,36),(192,28),(215,63),(170,35),(128,63),(143,34))
    elif who == "tweek":
        poly("#fff72c", (107,85),(79,79),(104,65),(75,60),(106,46),(88,25),
             (127,32),(119,4),(150,17),(171,9),(200,16),(210,7),(209,23),
             (248,16),(228,38),(263,42),(237,57),(264,78),(234,69),(250,105),
             (221,81),(212,55),(203,62),(190,36),(184,52),(173,35),(166,52),
             (151,36),(147,52),(131,39),(127,61),(118,54),(111,107))
    elif who == "bebe":
        for i in range(28):
            a = math.pi*i/27
            oval(170+65*math.cos(a), 71-55*math.sin(a), 10, 10+i%3, "#ffe500")
        for i in range(9):
            oval(124+i*9, 41-i*3, 9, 9+i%2, "#ffe500")
    elif who == "jimmy":
        for i in range(13):
            t = i*math.pi/12
            oval(170+61*math.cos(t), 67-45*math.sin(t), 14, 17, "#793e2f")
        poly("#793e2f", (103,78),(99,36),(129,22),(138,12),(146,18),
             (185,7),(205,17),(230,30),(232,66),(215,48),(198,50),
             (188,43),(173,57),(158,49),(125,57),(116,81))
    elif who == "chef":
        oval(170, 117, 56, 30, "#22191d")
        oval(170, 93, 48, 23, skin)
        oval(170, 116, 25, 9, skin)
        curve((160,101),(168,106),(181,101),1.7)
        box(118, 24, 104, 32, 2, "#bbaea9")
        box(119, 24, 102, 31, 2, "#fffefa")
        for x in (122, 146, 170, 194, 218):
            oval(x, 19, 19, 16, "#c5bab4")
        for x in (122, 146, 170, 194, 218):
            oval(x, 19, 18, 15, "#fffefa")
        for x in (142, 168, 198):
            line(x, 32, x, 43, 1, "#bbaea9")

    eye = 15 if who == "kenny" else 18
    for side in (-1, 1):
        x = 170 + side*eye
        y = 78 - (side*3 if who == "jimmy" else 0)
        if closed:
            line(x-eye*.8, y, x, y+3, 2.4)
            line(x, y+3, x+eye*.8, y, 2.4)
        else:
            oval(x, y, eye+.3, 21, "#fffefd", -side*28)
            oval(x-side*9+lean*3, y+down*3, 2.4, 2.5, "#201e27")
        if who in ("tweek", "jimmy") or (down > .8 and who in ("cartman","butters","stan")):
            worried = who in ("tweek","jimmy")
            line(x+side*12, 61 if worried else 48, x-side*7, 49 if worried else 59, 2.6)
    if who != "kenny":
        y = 117 if who == "chef" else 113 if who == "cartman" else 118
        if who == "tweek" or (down > .8 and who in ("stan","butters","jimmy","cartman")):
            oval(170, y-3, 11, 4+down*3, DARK, 8 if who == "tweek" else 0)
            if down > .8:
                for x in (164,169,174):
                    box(x, y-8, 4, 3, .6, "white")
        elif who == "jimmy":
            poly(DARK, (162, 116),(173,111),(181,121),(173,114))
        else:
            bend = 5 if who in ("butters", "bebe") else -4
            curve((161,y),(170,y+bend),(179,y))
    p.restore()
