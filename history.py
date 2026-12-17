"""Local calendar history. All views use the same daily aggregates."""
from datetime import timedelta

from PySide6.QtCore import Qt, QTimer, QRectF
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
                               QButtonGroup, QWidget, QToolTip)

from counters import FIELDS, bounds

PERIODS = ("Day", "Week", "Month", "Lifetime")
CURRENT = ("Today", "This week", "This month", "Lifetime")


class Bars(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(118)
        self.setMouseTracking(True)
        self.rows = []

    def paintEvent(self, event):
        if not self.rows:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        step = self.width()/len(self.rows)
        peak = max(1, max(k+c for _, k, c in self.rows))
        for i, (day, keys, clicks) in enumerate(self.rows):
            width = min(35, step*.68)
            x = i*step + (step-width)/2
            p.fillRect(QRectF(x, 6, width, 86), QColor("#36364c"))
            for count, color, offset in [(keys, "#68ebc2", 0), (clicks, "#ffca6b", keys)]:
                p.fillRect(QRectF(x, 92-86*(offset+count)/peak, width, 86*count/peak), QColor(color))
            week = len(self.rows) == 7
            if week or day.day in (1, 5, 10, 15, 20, 25, 30):
                p.setPen(QColor("#d8d9e6"))
                p.drawText(QRectF(i*step-6, 95, step+12, 22), Qt.AlignCenter,
                           day.strftime("%a") if week else str(day.day))
        p.end()

    def mouseMoveEvent(self, event):
        if self.rows:
            index = int(event.position().x()*len(self.rows)/self.width())
            day, keys, clicks = self.rows[min(index, len(self.rows)-1)]
            QToolTip.showText(event.globalPosition().toPoint(),
                              f"{day:%b %d}  ·  {keys:,} keys  ·  {clicks:,} clicks", self)


class History(QDialog):
    def __init__(self, owner):
        super().__init__(owner)
        self.setWindowTitle("Activity history")
        self.stats = owner.stats
        self.anchor = None
        self.period = "Day" if owner.period == "Lifetime" else owner.period
        self.setMinimumWidth(490)
        self.setStyleSheet("""
            QDialog { background:#222235; }
            QLabel, QPushButton { color:#fff9ea; font:14px 'Segoe UI'; }
            QPushButton { background:#39394f; border-radius:7px; padding:7px 12px; }
            QPushButton:hover { background:#505069; }
            QPushButton:checked { background:#68ebc2; color:#192532; font-weight:bold; }
            QPushButton:disabled { color:#8a8aa0; }
            QLabel#heading { font-size:19px; font-weight:bold; }
            QLabel#note { color:#c2c3d4; font-size:12px; }
            QLabel#value { font-size:18px; font-weight:bold; }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(10)
        tabs = QHBoxLayout()
        self.group = QButtonGroup(self)
        for period in PERIODS:
            button = QPushButton(period)
            button.setCheckable(True)
            button.setChecked(period == self.period)
            button.clicked.connect(lambda _, key=period: self.select(key))
            self.group.addButton(button)
            tabs.addWidget(button)
        layout.addLayout(tabs)
        nav = QHBoxLayout()
        self.back = QPushButton("‹")
        self.forward = QPushButton("›")
        self.back.setAccessibleName("Previous period")
        self.forward.setAccessibleName("Next period")
        self.heading = QLabel(objectName="heading", alignment=Qt.AlignCenter)
        self.back.clicked.connect(lambda: self.shift(-1))
        self.forward.clicked.connect(lambda: self.shift(1))
        nav.addWidget(self.back)
        nav.addWidget(self.heading, 1)
        nav.addWidget(self.forward)
        layout.addLayout(nav)
        self.legend = QLabel('<font color="#68ebc2">● Keys</font> &nbsp; <font color="#ffca6b">● Clicks</font>')
        layout.addWidget(self.legend)
        self.bars = Bars()
        layout.addWidget(self.bars)
        self.numbers = {}
        for key, label in zip(FIELDS, ("Letters", "All keystrokes", "Left clicks", "Right clicks", "Middle clicks")):
            line = QHBoxLayout()
            line.addWidget(QLabel(label))
            self.numbers[key] = QLabel(objectName="value")
            line.addWidget(self.numbers[key], 0, Qt.AlignRight)
            layout.addLayout(line)
        layout.addWidget(QLabel("Counts from before daily tracking are included in Lifetime only.", objectName="note"))
        bottom = QHBoxLayout()
        self.reset = QPushButton("Current period")
        self.reset.clicked.connect(lambda: self.select(self.period))
        bottom.addWidget(self.reset)
        bottom.addStretch()
        self.pin = QPushButton()
        self.pin.clicked.connect(self.pin_period)
        bottom.addWidget(self.pin)
        layout.addLayout(bottom)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.refresh()

    def pin_period(self):
        self.parent().set_period(self.period)
        self.accept()

    def select(self, period):
        self.period = period
        self.group.buttons()[PERIODS.index(period)].setChecked(True)
        self.anchor = None
        self.refresh()

    def shift(self, step):
        today = self.stats.today()
        start, end = bounds(self.period, self.anchor or today)
        day = start-timedelta(days=1) if step < 0 else end+timedelta(days=1)
        self.anchor = None if day >= bounds(self.period, today)[0] else day
        self.refresh()

    def refresh(self):
        day = self.anchor or self.stats.today()
        start, end = bounds(self.period, day)
        title = {"Day": f"{day:%a, %b %d, %Y}", "Week": f"{start:%b %d} – {end:%b %d, %Y}",
                 "Month": f"{day:%B %Y}", "Lifetime": "All activity"}[self.period]
        self.heading.setText(title)
        self.back.setEnabled(self.period != "Lifetime" and start.year > 1)
        self.forward.setEnabled(self.anchor is not None)
        self.reset.setEnabled(self.anchor is not None)
        self.pin.setText("Show " + CURRENT[PERIODS.index(self.period)].lower() + " on widget")
        counts = self.stats.snapshot(self.period, day)
        for key in FIELDS:
            self.numbers[key].setText(f"{counts[key]:,}")
        chart = self.period in ("Week", "Month")
        self.bars.setVisible(chart)
        self.legend.setVisible(chart)
        if chart:
            self.bars.rows = []
            for i in range((end-start).days+1):
                when = start+timedelta(days=i)
                row = self.stats.snapshot("Day", when)
                self.bars.rows.append((when, row["keystrokes"], row["left"]+row["right"]+row["middle"]))
            self.bars.update()
        if self.isVisible():
            self.adjustSize()
