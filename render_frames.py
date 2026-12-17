"""Render the widget cutouts and their matching blink frames."""
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QPainter, QColor, QPen, QPolygonF
from PySide6.QtWidgets import QApplication, QWidget
from classmates import CAST, draw

INK = "#242233"


class Stage(QWidget):
    def __init__(self):
        super().__init__()
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(680, 444)
        self.hand = self.hat = 0
        self.solo = self.closed = False
        self.actor = None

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

        def oval(x, y, rx, ry, color, angle=0):
            p.save()
            p.translate(x, y)
            p.rotate(angle)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QRectF(-rx,-ry,2*rx,2*ry))
            p.restore()

        def poly(color, *points):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawPolygon(QPolygonF([QPointF(*point) for point in points]))

        def puppet(x, y, scale, angle, shut):
            p.save()
            p.translate(x,y)
            p.rotate(angle)
            p.scale(scale, scale)
            poly("#a65998", (-30,10),(30,10),(38,68),(-38,68))
            line(0,20,0,67,1,"#693361")
            oval(0,2,34,28,"#9e5326")
            oval(0,0,32,14,"#f8d3a6")
            oval(0,7,14,3,"#502416")
            for side in (-1,1):
                oval(side*10, 4, 11, 4, "#a95d2c", side*12)
            box(-31,-103,62,89,4,"#d61638",0)
            for top in (-92,-67,-42):
                box(-31,top,62,12,0,"#fff4e8",0)
            oval(0,-15,51,6,"#251c24")
            for side in (-1,1):
                if shut:
                    line(side*15-10,-25,side*15+10,-25,2.5,INK)
                else:
                    oval(side*14,-26,14.5,15.5,"white",-side*22)
                    oval(side*7,-25,2.1,2.1,INK)
            p.restore()

        action = max(self.hand, self.hat)
        lean = self.hand-self.hat
        if self.actor:
            draw(p, self.actor, self.hat, self.hand, self.closed)
        elif self.solo:
            puppet(171+8*lean,112+action*4,1,lean*7,self.closed)
        else:
            box(106,108,151,93,36,"#47b44b",0)
            line(181,129,181,180,1.6,"#184127")
            for side in (-1,1):
                line(181,137,181+side*44,144,1.3,"#206826")
                line(181+side*44,144,181+side*42,124,1.3,"#206826")
            p.save()
            p.translate(181,73+3*action)
            p.rotate(lean*3)
            skin = "#ffdfb9"
            for side in (-1,1):
                oval(side*66,5,8,18,skin,side*14)
            oval(0,-1,68,68,skin)
            for side in (-1,1):
                oval(side*59,-21,9,21,"#88858a",-side*16)
                oval(side*20,-19,16,2.5,"#807c7f",side*10)
                line(side*48,-14,side*65,-23,1.6,INK)
                if self.closed:
                    line(side*19-13,2,side*19+13,2,2,INK)
                else:
                    oval(side*17,1,17.5,17.5,"#fffefd",-side*22)
                    oval(side*8+lean*3,1+action*3,2.4,2.4,INK)
                p.setBrush(Qt.NoBrush)
                p.setPen(QPen(QColor("#332426"),1.7))
                p.drawRect(QRectF(-47 if side < 0 else 3,-14,44,32))
            line(-3,-5,3,-5,2,INK)
            for i in range(3):
                y = -46+i*7
                line(-15-i*3,y+2,-2,y,1.1,"#af8968")
                line(-2,y,7+i*3,y-3,1.1,"#af8968")
            line(-5,25,0,27,1.4,INK)
            line(0,27,5,25,1.4,INK)
            if action > .8:
                oval(0,43,11,7,"#301e23")
                for x in (-7,-2,3):
                    box(x,38,4,3,1,"white",0)
            else:
                line(-9,43,-2,41,1.4,INK)
                line(-2,41,10,43,1.4,INK)
            p.restore()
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
        if self.actor:
            draw(p, self.actor, self.hat, self.hand, self.closed, arms=True)
        elif self.solo:
            for x, end, strike in [(143,77,self.hat),(201,270,self.hand)]:
                y = 133+strike*38
                line(x,123,end,y,25,"#8c477e")
                line(x,123,end,y,22,"#b86ca9")
                box(end-14,y-10,28,21,9,"#f9d6af",1.5)
        else:
            for x, y, end, strike in [(121,157,77,self.hat),(239,155,270,self.hand)]:
                line(x,y,end,137+26*strike,32,"#308e2a")
                line(x,y,end,137+26*strike,29,"#4cc335")
            puppet(77,103+31*self.hat,.63,-8+12*self.hat,self.closed)
            for side in (-1,1):
                line(77+side*14,119+31*self.hat,77+side*30,119+31*self.hat,10,"#a65998")
                oval(77+side*30,119+31*self.hat,4,5,"#ffdfb9")
            oval(270,134+31*self.hand,17,18,"#ffdfb9",10-24*self.hand)
            oval(255,131+31*self.hand,6,9,"#ffdfb9",15)
        for x, strike in [(77,self.hat),(270,self.hand)]:
            if strike > .8:
                for side in (-1, 1):
                    line(x+side*33,164,x+side*40,155,3,"#ffcd51")
                    line(x+side*37,171,x+side*48,169,3,"#ffcd51")
        p.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    group = sys.argv[1] if len(sys.argv)>1 else "--all"
    keys = list(CAST) if group != "--original" else []
    if group != "--classmates":
        keys.extend(["", "hat"])
    stage = Stage()
    Path("frames").mkdir(exist_ok=True)
    for name, hand, hat in [("idle",0,0), ("hand",1,0), ("puppet",0,1),
                            ("reach",.55,0), ("lift",0,.55)]:
        stage.hand, stage.hat = hand, hat
        for key in keys:
            stage.solo = key == "hat"
            stage.actor = key if key in CAST else None
            folder = Path("frames") / key
            folder.mkdir(exist_ok=True)
            for stage.closed in (False, True):
                suffix = "_blink" if stage.closed else ""
                if not stage.grab().save(str(folder / f"{name}{suffix}.png")):
                    raise OSError(name)
