"""Optional Qt scene exporter. Takes the original reference sheet as its argument."""
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QPixmap, QColor, QPen, QPainterPath, QPolygonF
from PySide6.QtWidgets import QApplication, QWidget

INK = "#242233"


class Stage(QWidget):
    def __init__(self, sheet):
        super().__init__()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(680, 444)
        self.sheet = sheet
        self.hand = self.hat = 0

    def paintEvent(self, event):
        p = QPainter(self)
        p.scale(2, 2)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)

        def box(x, y, w, h, r, color, pen=2):
            p.setPen(QPen(QColor(INK), pen) if pen else Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(QRectF(x, y, w, h), r, r)

        def line(x, y, x2, y2, width, color):
            p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x, y), QPointF(x2, y2))

        def piece(x, bottom, scale, anchor, points, angle=0):
            p.save()
            p.translate(x, bottom)
            p.rotate(angle)
            p.scale(scale, scale)
            p.translate(-anchor[0], -anchor[1])
            path = QPainterPath()
            path.addPolygon(QPolygonF([QPointF(*pt) for pt in points]))
            path.closeSubpath()
            p.setClipPath(path)
            p.drawPixmap(0, 0, self.sheet)
            p.restore()

        # The shirt, face, puppet and hand each have an independent pivot.
        action = max(self.hand, self.hat)
        piece(181, 192, .84, (116, 285),
              [(18,285),(30,223),(39,204),(51,193),(69,182),(164,179),
               (187,192),(200,207),(211,252),(216,285)])
        piece(181, 143+3*action, .765, (116,197),
              [(20,88),(24,83),(28,85),(30,63),(36,46),(46,40),(57,39),
               (72,25),(92,18),(111,15),(132,16),(155,23),(174,39),
               (186,41),(194,51),(202,77),(206,83),(204,103),(192,130),
               (183,150),(170,169),(150,187),(128,196),(107,196),
               (87,190),(65,176),(46,156),(34,133),(26,112)],
              (self.hand-self.hat)*1.8)
        # Bevelled wood desktop
        box(7, 186, 326, 32, 6, "#93563e")
        box(3, 178, 334, 22, 6, "#e7a564")
        line(14, 195, 324, 195, 2, "#ffca85")
        line(20, 208, 87, 208, 2, "#bd7650")
        line(261, 211, 309, 211, 2, "#bd7650")
        box(31, 174, 184, 17, 4, "#505267")
        for i in range(11):
            box(35+16*i, 169+(4*self.hat if i<5 else 0), 15, 12, 3,
                "#9eddd2" if i in (0,10) else "#fff6df", 1.5)
        box(243, 165+4*self.hand, 52, 24-4*self.hand, 12, "#fff6df")
        line(269, 166+4*self.hand, 269, 175+4*self.hand, 2, INK)
        for x, y, end, strike in [(121,157,77,self.hat),(239,155,270,self.hand)]:
            line(x,y,end,137+26*strike,32,"#308e2a")
            line(x,y,end,137+26*strike,29,"#4cc335")
        piece(77, 145+34*self.hat, .95, (284,250),
              [(268,124),(311,126),(310,183),(325,186),(327,190),(311,193),
               (309,203),(326,205),(327,217),(310,221),(314,251),(258,248),
               (262,218),(239,218),(237,204),(263,201),(262,192),(249,187),
               (249,184),(264,181)], -8+12*self.hat)
        piece(270, 150+29*self.hand, 1.07, (205,379),
              [(193,346),(200,331),(210,327),(218,334),(224,348),
               (225,365),(222,376),(213,379),(194,370),(197,345)], 10-24*self.hand)
        for x, strike in [(77,self.hat),(270,self.hand)]:
            if strike > .8:
                for side in (-1, 1):
                    line(x+side*33,164,x+side*40,155,3,"#ffcd51")
                    line(x+side*37,171,x+side*48,169,3,"#ffcd51")
        p.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    texture = QPixmap(sys.argv[1])
    if texture.width() != 1584:
        raise SystemExit("Expected the original 1584px reference sheet")
    stage = Stage(texture)
    Path("frames").mkdir(exist_ok=True)
    for name, hand, hat in [("idle",0,0), ("hand",1,0), ("puppet",0,1),
                            ("reach",.55,0), ("lift",0,.55)]:
        stage.hand, stage.hat = hand, hat
        if not stage.grab().save(f"frames/{name}.png"):
            raise OSError(name)
