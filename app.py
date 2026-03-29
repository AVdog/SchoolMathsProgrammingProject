import sys
import math
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QFrame,
    QPushButton, QHBoxLayout, QWidget, QFileDialog,
    QSlider, QGridLayout, QGroupBox, QDoubleSpinBox, QMessageBox,
    QVBoxLayout, QTextEdit, QScrollArea, QDialog
)
from PyQt6.QtGui import (
    QPainter, QColor, QPen, QImage, QPixmap, QCursor, QFont,
)
from PyQt6.QtCore import (
    QPoint, QTimer, QEvent, Qt
)


class Mand(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setFixedSize(850, 620)
        self.setWindowTitle(
            "Fractal Explorer")

        # === ШРИФТ NERD FONT ДЛЯ ВСЕГО ПРИЛОЖЕНИЯ ===
        nerd_fonts = ["JetBrains Mono Nerd Font",
                      "JetBrains Mono", "Consolas", "Monospace"]
        selected_font = None
        for font_name in nerd_fonts:
            test_font = QFont(font_name, 10)
            if test_font.exactMatch() or font_name == "Monospace":
                selected_font = test_font
                break
        if selected_font:
            self.setFont(selected_font)

        self.is_rendering = False
        self.current_fractal = "mandelbrot"

        self.julia_c_default = complex(-0.7, 0.27)
        self.julia_c = complex(self.julia_c_default.real,
                               self.julia_c_default.imag)

        self.initial_params = {
            "mandelbrot": (-2.0, -1.0, 1.0, 1.0),
            "julia": (-1.5, -1.5, 1.5, 1.5),
            "burning_ship": (-1.8, -0.05, -1.7, 0.05),
            "tricorn": (-1.8, -1.2, 1.8, 1.2),
            "newton": (-1.5, -1.5, 1.5, 1.5)
        }

        self.max_iteration = 255
        self.palette = [
            (
                int(255 * math.sin(i / 30.0 + 0.5) ** 2),
                int(255 * math.sin(i / 30.0 + 1.0) ** 2),
                int(255 * math.sin(i / 30.0 + 1.7) ** 2)
            ) for i in range(self.max_iteration - 1)
        ]
        self.palette.append((0, 0, 0))

        self.image = QLabel(self)
        self.image.move(0, 0)
        self.image.resize(850, 500)

        self.cache_limit = 10
        self.images = [{
            'params': self.initial_params[self.current_fractal],
            'image': QImage(850, 500, QImage.Format.Format_ARGB32_Premultiplied)
        }]

        self.mand_timer = QTimer(self)
        self.mand_timer.setInterval(10)
        self.mand_timer.timeout.connect(self.build_mand_line)

        self.julia_timer = QTimer(self)
        self.julia_timer.setSingleShot(True)
        self.julia_timer.setInterval(300)
        self.julia_timer.timeout.connect(self.redraw_julia)

        self.frame = QFrame(self)
        self.frame.setGeometry(0, 0, 150, 100)
        self.frame.setFrameShape(QFrame.Shape.Box)
        self.frame.setLineWidth(3)
        self.frame.setStyleSheet("""
            QFrame {
                border: 3px solid #4da6ff;
                border-radius: 5px;
            }
        """)
        self.frame.hide()

        self.installEventFilter(self)
        self.mouse_pos = None

        self.create_ui()
        self.start_build_mand()

    def create_ui(self):
        app_stylesheet = """
            QMainWindow {
                background-color: #1e1e2e;
            }
            QLabel {
                color: #cdd6f4;
            }
            QGroupBox {
                border: 2px solid #89b4fa;
                border-radius: 8px;
                margin-top: 1ex;
                font-weight: bold;
                color: #89b4fa;
                background-color: rgba(30, 30, 46, 200);
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QSlider::groove:horizontal {
                border: 1px solid #585b70;
                height: 8px;
                background: #313244;
                margin: 2px 0;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #cba6f7;
                border: 1px solid #b4befe;
                width: 16px;
                margin: -4px 0;
                border-radius: 8px;
            }
            QDoubleSpinBox {
                border: 2px solid #585b70;
                border-radius: 5px;
                padding: 3px;
                background: #313244;
                color: #cdd6f4;
                selection-background-color: #74c7ec;
            }
            QDoubleSpinBox:focus {
                border: 2px solid #74c7ec;
            }
        """
        self.setStyleSheet(app_stylesheet)

        button_widget = QWidget(self)
        button_widget.setGeometry(0, 500, 850, 60)
        button_widget.setStyleSheet("""
            QWidget {
                background-color: #11111b;
                border-top: 1px solid #313244;
            }
        """)

        layout = QHBoxLayout(button_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        btn_style = """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #313244, stop:1 #1e1e2e);
                border: 2px solid #89b4fa;
                border-radius: 8px;
                color: #cdd6f4;
                font-weight: bold;
                padding: 5px;
                min-width: 100px;
                min-height: 35px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #45475a, stop:1 #313244);
                border: 2px solid #cba6f7;
            }
            QPushButton:pressed {
                background: #242434;
                border: 2px solid #f38ba8;
            }
        """

        btn_mandelbrot = QPushButton("Мандельброт")
        btn_mandelbrot.setStyleSheet(btn_style)
        btn_mandelbrot.clicked.connect(
            lambda: self.switch_fractal("mandelbrot"))

        btn_julia = QPushButton("Жюлиа")
        btn_julia.setStyleSheet(btn_style)
        btn_julia.clicked.connect(lambda: self.switch_fractal("julia"))

        btn_burning = QPushButton("Burning Ship")
        btn_burning.setStyleSheet(btn_style)
        btn_burning.clicked.connect(
            lambda: self.switch_fractal("burning_ship"))

        btn_tricorn = QPushButton("Трикорн")
        btn_tricorn.setStyleSheet(btn_style)
        btn_tricorn.clicked.connect(lambda: self.switch_fractal("tricorn"))

        btn_newton = QPushButton("Ньютон")
        btn_newton.setStyleSheet(btn_style)
        btn_newton.clicked.connect(lambda: self.switch_fractal("newton"))

        btn_save = QPushButton("💾Сохранить")
        btn_save.setStyleSheet(btn_style)
        btn_save.clicked.connect(self.save_image)

        btn_math = QPushButton("📖Справка")
        btn_math.setStyleSheet(btn_style)
        btn_math.clicked.connect(self.show_math_info)

        layout.addWidget(btn_mandelbrot)
        layout.addWidget(btn_julia)
        layout.addWidget(btn_burning)
        layout.addWidget(btn_tricorn)
        layout.addWidget(btn_newton)
        layout.addWidget(btn_save)
        layout.addWidget(btn_math)

        self.julia_panel = QGroupBox("Параметры множества Жюлиа", self)
        self.julia_panel.setGeometry(0, 560, 850, 60)

        julia_panel_style = """
            QGroupBox {
                border: 2px solid #f9e2af;
                border-radius: 8px;
                margin-top: 1ex;
                font-weight: bold;
                color: #f9e2af;
                background-color: rgba(45, 45, 65, 220);
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                color: #fab387;
            }
        """
        self.julia_panel.setStyleSheet(julia_panel_style)

        julia_layout = QGridLayout(self.julia_panel)
        julia_layout.setContentsMargins(15, 5, 15, 5)
        julia_layout.setSpacing(10)

        self.slider_re = QSlider(Qt.Orientation.Horizontal)
        self.slider_re.setRange(-150, 150)
        self.slider_re.setValue(int(self.julia_c.real * 100))
        self.slider_re.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #a6e3a1;
                height: 10px;
                background: #1e1e2e;
                margin: 2px 0;
                border-radius: 5px;
            }
            QSlider::handle:horizontal {
                background: #a6e3a1;
                border: 2px solid #4c4f69;
                width: 20px;
                margin: -6px 0;
                border-radius: 10px;
            }
        """)
        self.slider_re.valueChanged.connect(self.on_julia_slider_changed)

        self.slider_im = QSlider(Qt.Orientation.Horizontal)
        self.slider_im.setRange(-150, 150)
        self.slider_im.setValue(int(self.julia_c.imag * 100))
        self.slider_im.setStyleSheet("""
            QSlider::groove:horizontal {
                border: 1px solid #74c7ec;
                height: 10px;
                background: #1e1e2e;
                margin: 2px 0;
                border-radius: 5px;
            }
            QSlider::handle:horizontal {
                background: #74c7ec;
                border: 2px solid #4c4f69;
                width: 20px;
                margin: -6px 0;
                border-radius: 10px;
            }
        """)
        self.slider_im.valueChanged.connect(self.on_julia_slider_changed)

        spin_style = """
            QDoubleSpinBox {
                border: 2px solid #89b4fa;
                border-radius: 6px;
                padding: 3px 8px;
                background: #313244;
                color: #b4befe;
                font-weight: bold;
                font-size: 11px;
                selection-background-color: #74c7ec;
                min-width: 100px;
                max-width: 100px;
            }
            QDoubleSpinBox:focus {
                border: 2px solid #cba6f7;
            }
        """

        self.spin_re = QDoubleSpinBox()
        self.spin_re.setRange(-1.5, 1.5)
        self.spin_re.setValue(self.julia_c.real)
        self.spin_re.setSingleStep(0.01)
        self.spin_re.setStyleSheet(spin_style)
        self.spin_re.valueChanged.connect(self.on_julia_spin_changed)

        self.spin_im = QDoubleSpinBox()
        self.spin_im.setRange(-1.5, 1.5)
        self.spin_im.setValue(self.julia_c.imag)
        self.spin_im.setSingleStep(0.01)
        self.spin_im.setStyleSheet(spin_style)
        self.spin_im.valueChanged.connect(self.on_julia_spin_changed)

        btn_reset = QPushButton("🔄Сбросить")
        btn_reset.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #313244, stop:1 #1e1e2e);
                border: 2px solid #f38ba8;
                border-radius: 8px;
                color: #f38ba8;
                font-weight: bold;
                padding: 3px;
                min-width: 90px;
                min-height: 30px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #45475a, stop:1 #313244);
                border: 2px solid #f5c2e7;
            }
            QPushButton:pressed {
                background: #242434;
                border: 2px solid #eba0ac;
            }
        """)
        btn_reset.clicked.connect(self.reset_julia_params)

        julia_layout.addWidget(QLabel("Re(c):"), 0, 0,
                               alignment=Qt.AlignmentFlag.AlignRight)
        julia_layout.addWidget(self.slider_re, 0, 1)
        julia_layout.addWidget(self.spin_re, 0, 2)

        julia_layout.addWidget(QLabel("Im(c):"), 1, 0,
                               alignment=Qt.AlignmentFlag.AlignRight)
        julia_layout.addWidget(self.slider_im, 1, 1)
        julia_layout.addWidget(self.spin_im, 1, 2)
        julia_layout.addWidget(btn_reset, 0, 3, 2, 1,
                               alignment=Qt.AlignmentFlag.AlignCenter)

        self.julia_panel.setVisible(False)

    def show_math_info(self):
        """Окно с подробной математической информацией"""
        print("✅Кнопка нажата! Открываем математику...")

        # === СОЗДАЁМ ОТДЕЛЬНОЕ ОКНО (QDialog) ===
        self.math_dialog = QDialog(self)
        self.math_dialog.setWindowTitle(
            "📐Математика фракталов – Подробный справочник")
        self.math_dialog.setFixedSize(750, 700)
        self.math_dialog.setWindowModality(Qt.WindowModality.ApplicationModal)

        # === ШРИФТ NERD FONT ===
        nerd_fonts = ["JetBrains Mono Nerd Font",
                      "JetBrains Mono", "Consolas", "Monospace"]
        for font_name in nerd_fonts:
            test_font = QFont(font_name, 10)
            if test_font.exactMatch() or font_name == "Monospace":
                self.math_dialog.setFont(test_font)
                break

        # === ГЛАВНЫЙ LAYOUT ===
        main_layout = QVBoxLayout(self.math_dialog)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(15)

        # === СКРОЛЛ С ТЕКСТОМ ===
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setStyleSheet("""
            QScrollArea {
                background-color: #1e1e2e;
                border: 1px solid #89b4fa;
                border-radius: 8px;
            }
        """)

        content = QWidget()
        content.setStyleSheet("background-color: #1e1e2e;")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(20)

        # === СТИЛИ ДЛЯ ТЕКСТА ===
        text_style = "color: #cdd6f4; font-size: 11px; line-height: 1.7;"
        formula_style = "color: #a6e3a1; background-color: #313244; padding: 10px; border-radius: 5px; font-family: monospace; margin: 8px 0;"
        highlight_style = "color: #fab387; font-weight: bold;"

        # === HTML КОНТЕНТ ===
        html_content = f"""
        <h1 style="color: #cba6f7; text-align: center; margin-bottom: 25px; font-size: 20px;">📚 Полная теория фракталов</h1>
        
        <div style="border: 2px solid #89b4fa; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #89b4fa; margin-top: 0; margin-bottom: 10px;">1. Комплексная плоскость</h2>
            <p style="{text_style}">Комплексное число: <span style="{highlight_style}">z = x + i·y</span>, где i² = -1</p>
            <p style="{text_style}"><b>Модуль:</b> |z| = √(x² + y²) — расстояние от начала координат</p>
            <p style="{text_style}"><b>Сопряжение:</b> conj(z) = x - i·y — отражение относительно оси X</p>
        </div>
        
        <div style="border: 2px solid #f9e2af; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #f9e2af; margin-top: 0; margin-bottom: 10px;">2.  Палитра (sin²)</h2>
            <p style="{formula_style}">R = 255 · sin²(i/30 + 0.5)<br>G = 255 · sin²(i/30 + 1.0)<br>B = 255 · sin²(i/30 + 1.7)</p>
            <p style="{text_style}"><b>i</b> — итерация, <b>/30</b> — частота, <b>+0.5/1.0/1.7</b> — сдвиг фазы для R/G/B</p>
            <p style="{text_style}">Квадрат синуса даёт значения 0-1, умножение на 255 — диапазон цвета</p>
        </div>
        
        <div style="border: 2px solid #a6e3a1; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #a6e3a1; margin-top: 0; margin-bottom: 10px;">3. Мандельброт 🌀</h2>
            <p style="{formula_style}">zₙ₊₁ = zₙ² + c, где z₀ = 0</p>
            <p style="{text_style}"><b>c</b> — координата пикселя. Если |z| > 2 — точка "убежала" (цветная)</p>
            <p style="{text_style}">Если после max_iterations |z| ≤ 2 — точка внутри (чёрная)</p>
        </div>
        
        <div style="border: 2px solid #74c7ec; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #74c7ec; margin-top: 0; margin-bottom: 10px;">4. Жюлиа 🐰</h2>
            <p style="{formula_style}">zₙ₊₁ = zₙ² + c, где c — фиксировано</p>
            <p style="{text_style}"><b>z₀</b> — координата пикселя, <b>c</b> — задаётся ползунками</p>
            <p style="{text_style}">Если c внутри Мандельброта → Жюлиа связное</p>
        </div>
        
        <div style="border: 2px solid #f38ba8; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #f38ba8; margin-top: 0; margin-bottom: 10px;">5. Burning Ship 🚢</h2>
            <p style="{formula_style}">zₙ₊₁ = (|Re(zₙ)| + i·|Im(zₙ)|)² + c</p>
            <p style="{text_style}">Модуль перед возведением создаёт симметрию и "корабельные" формы</p>
        </div>
        
        <div style="border: 2px solid #fab387; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #fab387; margin-top: 0; margin-bottom: 10px;">6. Трикорн 🔱</h2>
            <p style="{formula_style}">zₙ₊₁ = conj(zₙ)² + c</p>
            <p style="{text_style}">Сопряжение создаёт трёхлучевую симметрию</p>
        </div>
        
        <div style="border: 2px solid #94e2d5; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #94e2d5; margin-top: 0; margin-bottom: 10px;">7. Ньютон 📐</h2>
            <p style="{formula_style}">zₙ₊₁ = zₙ - (zₙ³ - 1) / (3·zₙ²)</p>
            <p style="{text_style}">Метод Ньютона для поиска корней z³ - 1 = 0</p>
            <p style="{text_style}">Цвет показывает, к какому из 3 корней сошлась итерация</p>
        </div>
        
        <div style="border: 2px solid #cba6f7; border-radius: 10px; padding: 15px; background-color: #242434; margin-bottom: 15px;">
            <h2 style="color: #cba6f7; margin-top: 0; margin-bottom: 10px;">8. Навигация</h2>
            <ul style="{text_style}">
                <li><span style="{highlight_style}">ЛКМ + drag</span> — переместить рамку</li>
                <li><span style="{highlight_style}">Двойной ЛКМ</span> — приблизить по рамке</li>
                <li><span style="{highlight_style}">Двойной ПКМ</span> — вернуться назад</li>
            </ul>
        </div>
        
        <p style="text-align: center; color: #6c7086; margin-top: 20px; font-size: 10px;">
            Fractal Explorer © 2024
        </p>
        """

        text = QTextEdit()
        text.setReadOnly(True)
        text.setHtml(html_content)
        text.setStyleSheet("""
            QTextEdit {
                background-color: #1a1a2e;
                color: #cdd6f4;
                border: none;
                padding: 10px;
                font-size: 11px;
                line-height: 1.7;
            }
        """)

        content_layout.addWidget(text)
        scroll.setWidget(content)
        main_layout.addWidget(scroll, stretch=1)

        # === КНОПКА ЗАКРЫТИЯ (ОТДЕЛЬНО ВНИЗУ) ===
        btn_close = QPushButton("Закрыть")
        btn_close.setFixedHeight(45)
        btn_close.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #313244, stop:1 #1e1e2e);
                border: 2px solid #89b4fa;
                border-radius: 8px;
                color: #cdd6f4;
                font-weight: bold;
                font-size: 13px;
            }
            QPushButton:hover {
                border: 2px solid #cba6f7;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #45475a, stop:1 #313244);
            }
            QPushButton:pressed {
                background: #242434;
                border: 2px solid #f38ba8;
            }
        """)
        btn_close.clicked.connect(self.math_dialog.close)
        main_layout.addWidget(btn_close)

        # === ПОКАЗЫВАЕМ ОКНО ===
        self.math_dialog.show()
        self.math_dialog.raise_()
        self.math_dialog.activateWindow()

    def reset_julia_params(self):
        self.julia_c = complex(self.julia_c_default.real,
                               self.julia_c_default.imag)
        self.slider_re.setValue(int(self.julia_c.real * 100))
        self.slider_im.setValue(int(self.julia_c.imag * 100))
        self.spin_re.setValue(self.julia_c.real)
        self.spin_im.setValue(self.julia_c.imag)
        if self.current_fractal == "julia":
            self.redraw_julia()

    def on_julia_slider_changed(self):
        self.spin_re.setValue(self.slider_re.value() / 100.0)
        self.spin_im.setValue(self.slider_im.value() / 100.0)
        self.update_julia_c()
        self.julia_timer.stop()
        self.julia_timer.start()

    def on_julia_spin_changed(self):
        self.slider_re.setValue(int(self.spin_re.value() * 100))
        self.slider_im.setValue(int(self.spin_im.value() * 100))
        self.update_julia_c()
        self.julia_timer.stop()
        self.julia_timer.start()

    def update_julia_c(self):
        self.julia_c = complex(self.spin_re.value(), self.spin_im.value())

    def redraw_julia(self):
        if self.current_fractal != "julia" or self.is_rendering:
            return
        self.mand_timer.stop()
        new_image = QImage(850, 500, QImage.Format.Format_ARGB32_Premultiplied)
        self.images = [{
            'params': self.images[-1]['params'],
            'image': new_image
        }]
        self.start_build_mand()

    def switch_fractal(self, fractal_type):
        if self.is_rendering or self.current_fractal == fractal_type:
            return
        self.current_fractal = fractal_type
        self.julia_panel.setVisible(fractal_type == "julia")
        self.mand_timer.stop()
        self.images = [{
            'params': self.initial_params[fractal_type],
            'image': QImage(850, 500, QImage.Format.Format_ARGB32_Premultiplied)
        }]
        self.frame.move(0, 0)
        self.frame.hide()
        self.start_build_mand()

    def save_image(self):
        if not self.images or self.is_rendering:
            return
        default_path = os.path.expanduser(
            f"~/fractal_{self.current_fractal}.png")
        filename, selected_filter = QFileDialog.getSaveFileName(
            self, "Сохранить изображение", default_path,
            "PNG Files (*.png);;JPEG Files (*.jpg *.jpeg);;BMP Files (*.bmp)")
        if not filename:
            return
        try:
            if not filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):
                if "PNG" in selected_filter:
                    filename += ".png"
                elif "JPEG" in selected_filter:
                    filename += ".jpg"
                else:
                    filename += ".bmp"
            save_image = self.images[-1]['image'].copy()
            if not save_image.isNull():
                painter = QPainter(save_image)
                painter.setPen(QColor(0, 0, 0, 180))
                painter.setBrush(QColor(0, 0, 0, 180))
                painter.drawRect(5, 5, 380, 50)
                painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
                painter.setPen(QColor(255, 255, 255))
                painter.drawText(15, 30, f"Фрактал: {self.current_fractal}")
                if self.current_fractal == "julia":
                    painter.setFont(QFont("Segoe UI", 10))
                    painter.drawText(
                        15, 55, f"c = {self.julia_c.real:.3f} + {self.julia_c.imag:.3f}i")
                painter.end()
            success = save_image.save(filename)
            if success:
                QMessageBox.information(
                    self, "Успешно", f"Изображение сохранено:\n{filename}")
                QApplication.clipboard().setText(filename)
            else:
                QMessageBox.warning(self, "Ошибка сохранения",
                                    f"Не удалось сохранить:\n{filename}")
        except Exception as e:
            QMessageBox.critical(
                self, "Критическая ошибка", f"Ошибка: {str(e)}")

    def start_build_mand(self):
        if self.is_rendering:
            return
        self.is_rendering = True
        self.frame.hide()
        self.image_generator = self.mand_color()
        self.mand_timer.start()

    def build_mand_line(self):
        try:
            next(self.image_generator)
            if not self.is_rendering:
                return
            self.image.setPixmap(QPixmap.fromImage(self.images[-1]['image']))
        except StopIteration:
            self.mand_timer.stop()
            self.is_rendering = False
            self.frame.move(0, 0)
            self.frame.show()
        except Exception as e:
            self.mand_timer.stop()
            self.is_rendering = False
            QMessageBox.warning(self, "Ошибка рендеринга",
                                f"Произошла ошибка: {str(e)}")
            self.frame.show()

    def mand_color(self):
        painter = QPainter()
        painter.begin(self.images[-1]['image'])
        xa, ya, xb, yb = self.images[-1]['params']
        img_w, img_h = 850, 500

        for y in range(img_h):
            zy = y * (yb - ya) / img_h + ya
            for x in range(img_w):
                zx = x * (xb - xa) / img_w + xa

                if self.current_fractal == "mandelbrot":
                    c = complex(zx, zy)
                    z = 0j
                elif self.current_fractal == "julia":
                    c = self.julia_c
                    z = complex(zx, zy)
                elif self.current_fractal == "burning_ship":
                    c = complex(zx, zy)
                    z = 0j
                elif self.current_fractal == "tricorn":
                    c = complex(zx, zy)
                    z = 0j
                elif self.current_fractal == "newton":
                    z = complex(zx, zy)
                    for cnt in range(self.max_iteration):
                        f = z**3 - 1
                        f_prime = 3*z**2
                        if abs(f_prime) < 1e-10:
                            break
                        z_new = z - f / f_prime
                        if abs(z_new - z) < 1e-6:
                            break
                        z = z_new
                    else:
                        cnt = self.max_iteration - 1
                    angle = math.atan2(z.imag, z.real)
                    cnt = int((angle + math.pi) / (2*math.pi)
                              * (self.max_iteration-1))
                    cnt = max(0, min(cnt, self.max_iteration-1))
                    color_idx = cnt
                    pen = QPen(QColor(*self.palette[color_idx]), 1)
                    painter.setPen(pen)
                    painter.drawPoint(QPoint(x, y))
                    continue

                for cnt in range(self.max_iteration):
                    if abs(z) > 2.0:
                        break
                    if self.current_fractal == "burning_ship":
                        z = complex(abs(z.real), abs(z.imag))
                    elif self.current_fractal == "tricorn":
                        z = z.conjugate()
                    z = z * z + c

                color_idx = cnt if cnt < self.max_iteration else self.max_iteration - 1
                pen = QPen(QColor(*self.palette[color_idx]), 1)
                painter.setPen(pen)
                painter.drawPoint(QPoint(x, y))
            yield True
        painter.end()

    def eventFilter(self, obj, event):
        if self.is_rendering:
            if event.type() in [QEvent.Type.MouseButtonDblClick,
                                QEvent.Type.MouseButtonPress,
                                QEvent.Type.MouseMove]:
                return True

        if event.type() == QEvent.Type.MouseButtonDblClick:
            if event.button() == Qt.MouseButton.LeftButton:
                if self.frame.width() < 30 or self.frame.height() < 30:
                    return False
                old_xa, old_ya, old_xb, old_yb = self.images[-1]['params']
                new_xa = old_xa + self.frame.x() * (old_xb - old_xa) / 850
                new_ya = old_ya + self.frame.y() * (old_yb - old_ya) / 500
                new_xb = new_xa + self.frame.width() * (old_xb - old_xa) / 850
                new_yb = new_ya + self.frame.height() * (old_yb - old_ya) / 500
                new_image = QImage(
                    850, 500, QImage.Format.Format_ARGB32_Premultiplied)
                self.images.append(
                    {'params': (new_xa, new_ya, new_xb, new_yb), 'image': new_image})
                if len(self.images) > self.cache_limit:
                    self.images.pop(0)
                self.start_build_mand()
                return True
            elif event.button() == Qt.MouseButton.RightButton:
                if len(self.images) > 1:
                    self.images.pop()
                    self.image.setPixmap(
                        QPixmap.fromImage(self.images[-1]['image']))
                    self.frame.show()
                return True

        elif event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            if self.frame.geometry().contains(event.position().toPoint()):
                self.mouse_pos = event.position()
                self.frame.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))
                return True

        elif event.type() == QEvent.Type.MouseMove and (event.buttons() & Qt.MouseButton.LeftButton):
            if self.mouse_pos:
                current_pos = event.position()
                delta = current_pos - self.mouse_pos
                new_x = max(0, min(self.frame.x() + int(delta.x()),
                            850 - self.frame.width()))
                new_y = max(0, min(self.frame.y() + int(delta.y()),
                            500 - self.frame.height()))
                self.frame.move(new_x, new_y)
                self.mouse_pos = current_pos
                return True

        elif event.type() == QEvent.Type.MouseButtonRelease:
            self.mouse_pos = None
            self.frame.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))

        return super().eventFilter(obj, event)


def except_hook(cls, exception, traceback):
    sys.__excepthook__(cls, exception, traceback)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    sys.excepthook = except_hook

    if not os.path.exists(os.path.expanduser("~/fractals")):
        try:
            os.makedirs(os.path.expanduser("~/fractals"))
        except Exception:
            pass

    app.setStyleSheet("""
        QFileDialog {
            background-color: #1e1e2e;
            color: #cdd6f4;
        }
        QFileDialog QPushButton {
            background-color: #313244;
            color: #cdd6f4;
            border: 1px solid #89b4fa;
            border-radius: 4px;
            padding: 5px;
        }
        QFileDialog QPushButton:hover {
            background-color: #45475a;
        }
        QMessageBox {
            background-color: #1e1e2e;
            color: #cdd6f4;
        }
        QMessageBox QPushButton {
            background-color: #313244;
            color: #cdd6f4;
            border: 1px solid #89b4fa;
            border-radius: 4px;
            padding: 5px;
            min-width: 80px;
        }
    """)

    mand = Mand()
    mand.show()
    sys.exit(app.exec())
