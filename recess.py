"""Silent visual reactions and an optional timing game, in 340 x 222 desk coordinates."""
import math
from classmates import CAST
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPen, QPolygonF

INK = "#201f34"
MINT = "#69f4c6"
GOLD = "#ffd561"
PINK = "#ff646e"


class Chalk:
    def __init__(self, now):
        self.score = 0
        self.lives = 3
        self.start = now
        self.feedback = 0
        self.success = False

    def position(self, now):
        # Start each attempt at the edge, accelerating as the score grows.
        period = max(.48, 1.35 - .065*self.score)
        t = max(0, now-self.start) / period
        return 170 - 139*math.cos(math.pi*t)

    @property
    def radius(self):
        return max(16, 38-self.score*2)

    def tap(self, now):
        if not self.lives or now < self.start:
            return
        self.success = abs(self.position(now)-170) <= self.radius
        if self.success:
            self.score += 1
        else:
            self.lives -= 1
        self.feedback = now + .3
        self.start = now + .32

    def draw(self, p, now):
        color = MINT if self.success else PINK
        rect(p, 10, 178, 320, 39, 10, color if now < self.feedback else INK)
        rect(p, 14, 182, 312, 31, 7, INK)
        rect(p, 25, 195, 290, 5, 2, "#615f79")
        rect(p, 170-self.radius, 185, 2*self.radius, 25, 5, MINT)
        for x in (164, 176):
            line(p, x-4, 204, x+4, 190, 2, "#26b390")
        x = self.position(now)
        rect(p, x-6, 183, 12, 29, 4, INK)
        rect(p, x-4, 185, 8, 25, 3, "#fffaf1")
        for i in range(self.lives):
            star(p, 142+i*28, 160, 10, GOLD)


def rect(p, x, y, w, h, radius, color):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawRoundedRect(QRectF(x, y, w, h), radius, radius)


def line(p, x, y, xx, yy, width, color):
    p.setPen(QPen(QColor(color), width, Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(x, y), QPointF(xx, yy))


def polygon(p, points, color):
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPolygon(QPolygonF([QPointF(*point) for point in points]))


def star(p, x, y, size, color):
    points = []
    for i in range(10):
        angle = i*math.pi/5
        r = size if i%2 == 0 else size*.48
        points.append((x+r*math.sin(angle), y-r*math.cos(angle)))
    polygon(p, points, color)


def glasses(p, now):
    line(p, 118, 57, 247, 57, 6, INK)
    for x in (131, 184):
        rect(p, x, 55, 50, 39, 8, INK)
        rect(p, x+4, 59, 42, 30, 6, "#333658")
        offset = 4*math.sin(now*6)
        for dx in (0, 8):
            line(p, x+14+dx+offset, 81, x+24+dx+offset, 64, 3, "#9fe8ff")


def nap(p, idle):
    for x in (138, 188):
        rect(p, x, 64, 39, 23, 3, "#ffdfba")
        line(p, x+5, 75, x+14, 79, 2, INK)
        line(p, x+14, 79, x+32, 76, 2, INK)
    # A cartoon sleep bubble inflates and pops at the nose.
    r = 3 + 12*(idle % 3 / 3)**1.5
    p.setPen(QPen(QColor("#67c8ef"), 1.4))
    p.setBrush(QColor(154, 226, 255, 170))
    p.drawEllipse(QPointF(184+r, 100+r*.35), r, r)
    line(p, 184+r, 100-r*.25, 184+1.35*r, 100-r*.1, 2, "#ffffff")


def paper_plane(p, phase):
    t = phase/3
    p.save()
    p.translate(-25+390*t, 81-48*math.sin(t*math.pi*2))
    p.rotate(-34*math.cos(t*math.pi*2))
    for i in range(3):
        line(p, -32-12*i, 0, -26-12*i, 0, 2, "#86cee9")
    polygon(p, [(-25,-14),(26,0),(-20,14),(-12,1)], "#f8fbfe")
    polygon(p, [(-12,1),(26,0),(-18,7)], "#83b5d6")
    polygon(p, [(-18,7),(26,0),(-20,14)], "#bddff2")
    p.restore()


def confetti(p, elapsed):
    for i in range(36):
        t = elapsed - (i%6)*.035
        if t < 0:
            continue
        x = 170 + (i*83%410-205)*t
        y = 181 - (300+i*53%200)*t + 325*t*t
        if 4 < y < 215:
            p.save()
            p.translate(x,y)
            p.rotate(350*t+i*37)
            rect(p, -2, -5, 5, 10, 1, (GOLD, MINT, PINK, "#b896ff")[i%4])
            p.restore()


def effects(p, now, idle, streak, celebration, character, game):
    if character in ("duo", "hat") or character in CAST:
        if idle > 15 and not game:
            if character == "duo":
                nap(p, idle)
        elif streak >= 12:
            p.save()
            if character == "hat":
                p.translate(171, 81)
                p.scale(.77, .78)
                p.translate(-182, -74)
            elif character in CAST:
                p.translate(170, 80)
                p.scale(.8 if character == "kenny" else .93, 1.12)
                p.translate(-182, -74)
            glasses(p, now)
            p.restore()
        if not game and idle > 5 and (idle-5)%23 < 3:
            paper_plane(p, (idle-5)%23)
    if game:
        game.draw(p, now)
    elif streak >= 4:
        rect(p, 92, 202, 156, 10, 5, INK)
        rect(p, 95, 205, 150*min(1, streak/12), 4, 2, GOLD if streak >= 12 else MINT)
        if streak >= 12:
            star(p, 82, 207, 8, GOLD)
            star(p, 258, 207, 8, GOLD)
    if 0 <= now-celebration < 1.7:
        confetti(p, now-celebration)
