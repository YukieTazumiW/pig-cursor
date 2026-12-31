import sys, os, math, random
from PyQt5.QtWidgets import QApplication, QWidget, QSystemTrayIcon, QMenu, QAction
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QPainter, QPixmap, QColor, QRadialGradient, QCursor, QIcon

def resource_path(rel):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)

class PigCursor(QWidget):
    def __init__(self, img_path):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool |
            Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)

        self.pig = QPixmap(img_path)
        self.pig_w = 50

        # 小猪参数（对应你截图）
        self.birth_rate = 120
        self.lifetime = 0.15
        self.angle = 10       
        self.velocity = 200
        self.y_accel = 40.21
        self.scale_start = 0.15  # 火焰粒子大小
        self.scale_speed = 4

        self.particles = []
        self.emit_acc = 0.0
        self.cursor_pos = QCursor.pos() - self.geometry().topLeft()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(16)

    def tick(self):
        dt = 0.016
        cur = QCursor.pos()
        local = cur - self.geometry().topLeft()

        self.emit_acc += self.birth_rate * dt
        while self.emit_acc >= 1:
            ang = math.radians(self.angle)
            spd = self.velocity
            life = self.lifetime
            self.particles.append({
                'x': local.x(), 'y': local.y(),
                'vx': math.cos(ang) * spd,
                'vy': -math.sin(ang) * spd,
                'life': life, 'max': life,
                'scale': self.scale_start
            })
            self.emit_acc -= 1

        for p in self.particles:
            p['life'] -= dt
            p['vy'] += self.y_accel * dt
            p['x'] += p['vx'] * dt
            p['y'] += p['vy'] * dt
            p['scale'] += self.scale_speed * dt
        self.particles = [p for p in self.particles if p['life'] > 0]

        self.cursor_pos = local
        self.update()

    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.setCompositionMode(QPainter.CompositionMode_Plus)
        for p in self.particles:
            alpha = max(0, p['life'] / p['max'])
            r = max(4, p['scale'] * 64)
            grad = QRadialGradient(QPointF(p['x'], p['y']), r)
            grad.setColorAt(0, QColor(255, 255, 200, int(255 * alpha)))
            grad.setColorAt(0.3, QColor(255, 200, 60, int(230 * alpha)))
            grad.setColorAt(0.7, QColor(255, 60, 20, int(120 * alpha)))
            grad.setColorAt(1, QColor(255, 0, 0, 0))
            painter.setBrush(grad)
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPointF(p['x'], p['y']), r, r)

        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
        if not self.pig.isNull():
            cw = self.pig_w
            ch = int(cw * self.pig.height() / self.pig.width())
            painter.drawPixmap(
                int(self.cursor_pos.x() - cw * 0.6),
                int(self.cursor_pos.y() - ch * 0.5),
                cw, ch, self.pig
            )

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    w = PigCursor(resource_path('ping.png'))
    w.show()

    tray = QSystemTrayIcon(QIcon(resource_path('ping.png')), app)
    menu = QMenu()
    quit_action = QAction("退出小猪特效", app)
    quit_action.triggered.connect(app.quit)
    menu.addAction(quit_action)
    tray.setContextMenu(menu)
    tray.setToolTip("小猪光标特效运行中")
    tray.show()

    sys.exit(app.exec_())