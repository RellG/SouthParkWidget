"""Draw the professor and his duck puppet in a 340 x 222 logical frame."""
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QPen, QPolygonF, QPainter

INK = "#201b32"
SKIN = "#c27a54"
TEAL = "#228886"
GOLD = "#ffcd54"


def draw(p, hand=0, duck=0, blink=False, talking=False):
    p.save()
    p.setRenderHint(QPainter.Antialiasing)

    def paint(fill, width):
        p.setPen(QPen(QColor(INK), width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
                 if width else Qt.NoPen)
        p.setBrush(QColor(fill))

    def oval(x, y, w, h, color, stroke=3):
        paint(color, stroke)
        p.drawEllipse(QRectF(x, y, w, h))

    def box(x, y, w, h, r, color, stroke=3):
        paint(color, stroke)
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    def poly(color, *points, stroke=3):
        paint(color, stroke)
        p.drawPolygon(QPolygonF([QPointF(*v) for v in points]))

    def line(x, y, a, b, width=3, color=INK):
        p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(x, y), QPointF(a, b))

    # Jacket, collar and bow tie
    box(65, 112, 160, 90, 38, TEAL)
    poly("#fff5d9", (113, 124), (175, 124), (145, 175))
    poly("#fa6356", (123, 131), (163, 148), (163, 131), (123, 148))
    oval(138, 134, 11, 11, GOLD, 2)
    line(183, 155, 204, 155)
    line(196, 143, 196, 153, 5, GOLD)
    p.save()
    p.translate(0, max(hand, duck) * 4)
    # Scalloped hair silhouette
    for x, y, r in [(83, 58, 26), (94, 38, 27), (120, 30, 27),
                    (148, 28, 26), (174, 38, 27), (191, 58, 25)]:
        oval(x-r, y-r+3, 2*r, 2*r, "#873f36")
    oval(67, 74, 26, 29, SKIN)
    oval(186, 74, 26, 29, SKIN)
    box(83, 30, 115, 103, 44, SKIN)
    oval(91, 25, 42, 24, "#873f36", 0)
    oval(116, 21, 40, 22, "#873f36", 0)
    line(91, 72, 190, 72, 6)
    for x in (97, 147):
        oval(x, 53, 44, 43, "#fff9e6", 4)
        if blink:
            line(x+13, 77, x+31, 77)
        else:
            oval(x+21, 69, 9, 15, INK, 0)
        line(x+7, 48, x+26, 45, 5)
    oval(131, 103, 29, 18 if talking else 9, INK, 0)
    if talking:
        oval(138, 112, 15, 7, "#ff847d", 0)
    for x in (115, 144):
        oval(x, 94, 31, 16, "#54283a", 2)
    oval(134, 83, 21, 17, "#e89b6a", 2)
    p.restore()

    # Desk, mechanical keyboard and mouse
    box(11, 185, 318, 34, 8, "#895048")
    box(5, 177, 330, 19, 7, "#f5ad67")
    line(22, 204, 104, 204, 3, "#b96c50")
    line(220, 210, 306, 210, 3, "#b96c50")
    box(42, 169, 164, 19, 5, "#494563")
    for i in range(10):
        box(47 + 15.5*i, 165 + (4*hand if i < 5 else 0), 14, 11, 3,
            "#aae5de" if i in (0, 9) else "#faf2db", 2)
    oval(237, 161 + 4*duck, 56, 26 - 4*duck, "#faf2db")
    line(265, 164 + 4*duck, 265, 173 + 4*duck)
    # Hand
    y = 131 + 38*hand
    line(85, 142, 58, y-10, 32)
    line(85, 142, 58, y-10, 26, TEAL)
    oval(47, y-23, 63, 32, SKIN)
    for x in (66, 79, 92):
        line(x, y, x, y+7, 2)
    # Puppet
    line(211, 143, 256, 111 + 54*duck, 32)
    line(211, 143, 256, 111 + 54*duck, 26, TEAL)
    p.save()
    p.translate(263, 114 + 54*duck)
    p.rotate(-9 + 15*duck)
    box(-25, -24, 48, 35, 14, GOLD)
    oval(-35, -73, 70, 65, GOLD)
    oval(-44, -43, 53, 20 + 6*duck, "#fe8354")
    line(-41, -33, -6, -33)
    oval(-19, -57, 8, 12, INK, 0)
    oval(7, -57, 8, 12, INK, 0)
    poly("#58518a", (-29, -70), (0, -83), (36, -70), (0, -61))
    line(32, -69, 32, -52, 2)
    oval(29, -54, 7, 9, "#ff9660", 1)
    p.restore()
    for x, strength in ((77, hand), (263, duck)):
        if strength > .8:
            for direction in (-1, 1):
                line(x+direction*35, 157, x+direction*44, 146, 4, GOLD)
                line(x+direction*39, 164, x+direction*52, 162, 4, GOLD)
    p.restore()
