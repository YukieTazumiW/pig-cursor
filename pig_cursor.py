import sys, os, math
from PyQt5.QtWidgets import (
    QApplication, QWidget, QSystemTrayIcon, QMenu, QAction,
    QDialog, QSlider, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
)
from PyQt5.QtCore import Qt, QTimer, QPointF
from PyQt5.QtGui import QPainter, QPixmap, QColor, QRadialGradient, QCursor, QIcon

def resource_path(rel):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("特效设置")
        self.setWindowFlags(Qt.WindowStaysOnTopHint)
        self.setFixedSize(360, 260)
        self.parent_effect = parent

        layout = QVBoxLayout(self)

        # PNG 大小
        layout.addWidget(QLabel("动物图片大小 (px)"))
        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(20, 120)
        self.size_slider.setValue(parent.pig_w)
        self.size_slider.valueChanged.connect(self.on_size)
        layout.addWidget(self.size_slider)

        # 粒子大小
        layout.addWidget(QLabel("火焰粒子大小"))
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(5, 40)  # 对应 0.05 ~ 0.40
        self.scale_slider.setValue(int(parent.scale_start * 100))
        self.scale_slider.valueChanged.connect(self.on_scale)
        layout.addWidget(self.scale_slider)

        # 前后位置
        layout.addWidget(QLabel("跟随位置（偏前/偏后）"))
        pos_row = QHBoxLayout()
        self.btn_front = QPushButton("偏前")
        self.btn_back = QPushButton("偏后")
        self.btn_front.clicked.connect(lambda: self.set_pos("front"))
        self.btn_back.clicked.connect(lambda: self.set_pos("back"))
        pos_row.addWidget(self.btn_front)
        pos_row.addWidget(self.btn_back)
        layout.addLayout(pos_row)

        # 退出
        self.btn_quit = QPushButton("退出特效")
        self.btn_quit.clicked.connect(QApplication.quit)
        layout.addWidget(self.btn_quit)

    def on_size(self, v):
        self.parent_effect.pig_w = v

    def on_scale(self, v):
        self.parent_effect.scale_start = v / 100.0

    def set_pos(self, mode):
        if mode == "front":
            # 动物在鼠标箭头后上方一点，像被鼠标“牵着”
            self.parent_effect.offset_x = -0.6
            self.parent_effect.offset_y = -0.5
        else:
            # 动物偏到鼠标前面，视觉上像在箭头后面
            self.parent_effect.offset_x = -0.1
            self.parent_effect.offset_y = -0.1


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

        # 粒子参数
        self.birth_rate = 120
        self.lifetime = 0.15
        self.angle = 10
        self.velocity = 200
        self.y_accel = 40.21
        self.scale_start = 0.15
        self.scale_speed = 4

        # 图片相对鼠标偏移（可通过设置调整）
        self.offset_x = -0.6
        self.offset_y = -0.5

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
                int(self.cursor_pos.x() + cw * self.offset_x),
                int(self.cursor_pos.y() + ch * self.offset_y),
                cw, ch, self.pig
            )

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    w = PigCursor(resource_path('ping.png'))
    w.show()

    # 托盘菜单
    tray = QSystemTrayIcon(QIcon(resource_path('ping.png')), app)
    menu = QMenu()

    settings_action = QAction("设置...", app)
    def open_settings():
        dlg = SettingsDialog(w)
        dlg.exec_()
    settings_action.triggered.connect(open_settings)
    menu.addAction(settings_action)

    menu.addSeparator()

    quit_action = QAction("退出特效", app)
    quit_action.triggered.connect(app.quit)
    menu.addAction(quit_action)

    tray.setContextMenu(menu)
    tray.setToolTip("小猪光标特效运行中")
    tray.show()

    sys.exit(app.exec_())