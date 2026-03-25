import sys
import math
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QLabel, QFrame,
    QPushButton, QHBoxLayout, QWidget, QFileDialog,
    QSlider, QGridLayout, QGroupBox, QDoubleSpinBox, QMessageBox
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
        # Немного увеличенные размеры для лучшего отображения
        self.setFixedSize(850, 620)
        self.setWindowTitle(
            "🌌 Fractal Explorer: Множества Мандельброта и Жюлиа")
        self.setFont(QFont("Segoe UI", 10))  # Современный шрифт по умолчанию

        # Флаг для защиты от повторного запуска рендеринга
        self.is_rendering = False

        # Текущий тип фрактала
        self.current_fractal = "mandelbrot"  # mandelbrot, julia, burning_ship

        # Параметры для фракталов
        # Исходные параметры для Жюлиа
        self.julia_c_default = complex(-0.7, 0.27)
        self.julia_c = complex(self.julia_c_default.real,
                               self.julia_c_default.imag)

        # Исходные параметры множества
        self.initial_params = {
            "mandelbrot": (-2.0, -1.0, 1.0, 1.0),
            "julia": (-1.5, -1.5, 1.5, 1.5),
            "burning_ship": (-1.8, -0.05, -1.7, 0.05)
        }

        # Настройки рендеринга
        self.max_iteration = 255
        self.palette = [
            (
                int(255 * math.sin(i / 30.0 + 0.5) ** 2),
                int(255 * math.sin(i / 30.0 + 1.0) ** 2),
                int(255 * math.sin(i / 30.0 + 1.7) ** 2)
            ) for i in range(self.max_iteration - 1)
        ]
        self.palette.append((0, 0, 0))  # Чёрный для точек внутри множества

        # Создание изображения
        self.image = QLabel(self)
        self.image.move(0, 0)
        self.image.resize(850, 500)  # Увеличенная область отрисовки

        # История изображений с ограничением памяти
        self.cache_limit = 10
        self.images = [{
            'params': self.initial_params[self.current_fractal],
            'image': QImage(850, 500, QImage.Format.Format_ARGB32_Premultiplied)
        }]

        # Таймер для построчного рендеринга
        self.mand_timer = QTimer(self)
        self.mand_timer.setInterval(10)
        self.mand_timer.timeout.connect(self.build_mand_line)

        # Таймер для debounce ползунков Жюлиа
        self.julia_timer = QTimer(self)
        self.julia_timer.setSingleShot(True)
        self.julia_timer.setInterval(300)
        self.julia_timer.timeout.connect(self.redraw_julia)

        # Рамка выделения (в исходной позиции 0,0)
        self.frame = QFrame(self)
        self.frame.setGeometry(0, 0, 150, 100)  # Увеличенная рамка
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

        # Создание интерфейса
        self.create_ui()

        # Запуск начальной отрисовки
        self.start_build_mand()

    def create_ui(self):
        """Создание всего интерфейса с современным дизайном"""
        # Стили для всего приложения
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

        # Панель с кнопками
        button_widget = QWidget(self)
        button_widget.setGeometry(0, 500, 850, 60)
        button_widget.setStyleSheet("""
            QWidget {
                background-color: #11111b;
                border-top: 1px solid #313244;
            }
        """)

        layout = QHBoxLayout(button_widget)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(15)

        # Создание кнопок с единым стилем
        btn_style = """
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #313244, stop:1 #1e1e2e);
                border: 2px solid #89b4fa;
                border-radius: 8px;
                color: #cdd6f4;
                font-weight: bold;
                padding: 5px;
                min-width: 110px;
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
            QPushButton:disabled {
                border: 2px solid #585b70;
                color: #6c7086;
            }
        """

        btn_mandelbrot = QPushButton("🌀 Мандельброт")
        btn_mandelbrot.setStyleSheet(btn_style)
        btn_mandelbrot.clicked.connect(
            lambda: self.switch_fractal("mandelbrot"))

        btn_julia = QPushButton("🐰 Жюлиа")
        btn_julia.setStyleSheet(btn_style)
        btn_julia.clicked.connect(lambda: self.switch_fractal("julia"))

        btn_burning = QPushButton("🚢 Burning Ship")
        btn_burning.setStyleSheet(btn_style)
        btn_burning.clicked.connect(
            lambda: self.switch_fractal("burning_ship"))

        btn_save = QPushButton("💾 Сохранить")
        btn_save.setStyleSheet(btn_style)
        btn_save.clicked.connect(self.save_image)

        layout.addWidget(btn_mandelbrot)
        layout.addWidget(btn_julia)
        layout.addWidget(btn_burning)
        layout.addWidget(btn_save)

        # Панель управления для Жюлиа
        self.julia_panel = QGroupBox("🎛️ Параметры множества Жюлиа", self)
        self.julia_panel.setGeometry(0, 560, 850, 60)
        self.julia_panel.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

        # Стиль для панели Жюлиа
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

        # Ползунки для Re(c) и Im(c)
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

        # Числовые поля для точного ввода - УВЕЛИЧЕНЫ РАЗМЕРЫ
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
                min-width: 100px;  /* Увеличена ширина */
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

        # Кнопка сброса параметров
        btn_reset = QPushButton("🔄 Сбросить")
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

        # Расположение элементов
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

        # Скрываем панель по умолчанию
        self.julia_panel.setVisible(False)

    def reset_julia_params(self):
        """Сброс параметров Жюлиа к исходным значениям"""
        self.julia_c = complex(self.julia_c_default.real,
                               self.julia_c_default.imag)
        self.slider_re.setValue(int(self.julia_c.real * 100))
        self.slider_im.setValue(int(self.julia_c.imag * 100))
        self.spin_re.setValue(self.julia_c.real)
        self.spin_im.setValue(self.julia_c.imag)

        # Принудительная перерисовка
        if self.current_fractal == "julia":
            self.redraw_julia()

    def on_julia_slider_changed(self):
        """Обработчик изменения ползунков Жюлиа"""
        self.spin_re.setValue(self.slider_re.value() / 100.0)
        self.spin_im.setValue(self.slider_im.value() / 100.0)
        self.update_julia_c()

        # Запускаем debounce-таймер
        self.julia_timer.stop()
        self.julia_timer.start()

    def on_julia_spin_changed(self):
        """Обработчик изменения числовых полей Жюлиа"""
        self.slider_re.setValue(int(self.spin_re.value() * 100))
        self.slider_im.setValue(int(self.spin_im.value() * 100))
        self.update_julia_c()

        # Запускаем debounce-таймер
        self.julia_timer.stop()
        self.julia_timer.start()

    def update_julia_c(self):
        """Обновление параметра c для множества Жюлиа"""
        self.julia_c = complex(self.spin_re.value(), self.spin_im.value())

    def redraw_julia(self):
        """Перерисовка множества Жюлиа после изменения параметра"""
        if self.current_fractal != "julia" or self.is_rendering:
            return

        # Останавливаем текущую отрисовку
        self.mand_timer.stop()

        # Создаём новое изображение с текущими параметрами
        new_image = QImage(850, 500, QImage.Format.Format_ARGB32_Premultiplied)
        self.images = [{
            'params': self.images[-1]['params'],
            'image': new_image
        }]

        # Запускаем отрисовку
        self.start_build_mand()

    def switch_fractal(self, fractal_type):
        """Переключение типа фрактала с защитой от многократного нажатия"""
        if self.is_rendering or self.current_fractal == fractal_type:
            return

        self.current_fractal = fractal_type

        # Показываем/скрываем панель управления Жюлиа
        self.julia_panel.setVisible(fractal_type == "julia")

        # Останавливаем текущий рендеринг
        self.mand_timer.stop()

        # Сбрасываем историю
        self.images = [{
            'params': self.initial_params[fractal_type],
            'image': QImage(850, 500, QImage.Format.Format_ARGB32_Premultiplied)
        }]

        # Возвращаем рамку в исходное положение
        self.frame.move(0, 0)
        self.frame.hide()
        self.start_build_mand()

    def save_image(self):
        """Сохранение текущего изображения с улучшенной обработкой ошибок"""
        if not self.images or self.is_rendering:
            return

        # Предлагаем сохранить в домашнюю директорию пользователя
        default_path = os.path.expanduser(
            f"~/fractal_{self.current_fractal}.png")

        filename, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Сохранить изображение",
            default_path,
            "PNG Files (*.png);;JPEG Files (*.jpg *.jpeg);;BMP Files (*.bmp)"
        )

        if not filename:
            return  # Пользователь отменил сохранение

        try:
            # Добавляем расширение, если его нет
            if not filename.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp')):
                if "PNG" in selected_filter:
                    filename += ".png"
                elif "JPEG" in selected_filter:
                    filename += ".jpg"
                else:
                    filename += ".bmp"

            # Создаём копию изображения для сохранения
            save_image = self.images[-1]['image'].copy()

            # Добавляем текст с названием фрактала
            if not save_image.isNull():
                painter = QPainter(save_image)
                # Задний фон для текста
                painter.setPen(QColor(0, 0, 0, 180))
                painter.setBrush(QColor(0, 0, 0, 180))
                painter.drawRect(5, 5, 380, 50)

                painter.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
                painter.setPen(QColor(255, 255, 255))
                painter.drawText(15, 30, f"Фрактал: {self.current_fractal}")

                if self.current_fractal == "julia":
                    painter.setFont(QFont("Segoe UI", 10))
                    painter.drawText(
                        15, 55, f"Параметр c = {self.julia_c.real:.3f} + {self.julia_c.imag:.3f}i")

                painter.end()

            # Пытаемся сохранить изображение
            success = save_image.save(filename)

            if success:
                QMessageBox.information(
                    self, "Успешно", f"Изображение сохранено:\n{filename}")
                # Копируем путь в буфер обмена
                QApplication.clipboard().setText(filename)
            else:
                error_msg = f"Не удалось сохранить изображение:\n{filename}\n\n"
                error_msg += "Попробуйте другой формат файла или другую директорию."
                QMessageBox.warning(self, "Ошибка сохранения", error_msg)

        except Exception as e:
            error_msg = f"Произошла ошибка при сохранении:\n{str(e)}\n\n"
            error_msg += "Попробуйте сохранить в другую директорию или с другим именем файла."
            QMessageBox.critical(self, "Критическая ошибка", error_msg)

    def start_build_mand(self):
        """Подготовка к отрисовке с защитой от повторного запуска"""
        if self.is_rendering:
            return

        self.is_rendering = True
        self.frame.hide()
        self.image_generator = self.mand_color()
        self.mand_timer.start()

    def build_mand_line(self):
        """Построчная отрисовка с обновлением"""
        try:
            next(self.image_generator)
            if not self.is_rendering:
                return
            self.image.setPixmap(QPixmap.fromImage(self.images[-1]['image']))
        except StopIteration:
            self.mand_timer.stop()
            self.is_rendering = False
            self.frame.move(0, 0)  # Возврат рамки в исходную позицию
            self.frame.show()
        except Exception as e:
            self.mand_timer.stop()
            self.is_rendering = False
            QMessageBox.warning(self, "Ошибка рендеринга",
                                f"Произошла ошибка: {str(e)}")
            self.frame.show()

    def mand_color(self):
        """Генератор для отрисовки по строкам"""
        painter = QPainter()
        painter.begin(self.images[-1]['image'])
        xa, ya, xb, yb = self.images[-1]['params']
        img_w, img_h = 850, 500

        for y in range(img_h):
            zy = y * (yb - ya) / img_h + ya
            for x in range(img_w):
                zx = x * (xb - xa) / img_w + xa

                # Выбор формулы в зависимости от типа фрактала
                if self.current_fractal == "mandelbrot":
                    c = complex(zx, zy)
                    z = 0j
                elif self.current_fractal == "julia":
                    c = self.julia_c
                    z = complex(zx, zy)
                elif self.current_fractal == "burning_ship":
                    c = complex(zx, zy)
                    z = 0j

                for cnt in range(self.max_iteration):
                    if abs(z) > 2.0:
                        break

                    # Специфическая обработка для Burning Ship
                    if self.current_fractal == "burning_ship":
                        z = complex(abs(z.real), abs(z.imag))

                    z = z * z + c

                # Защита от выхода за пределы палитры
                color_idx = cnt if cnt < self.max_iteration else self.max_iteration - 1
                pen = QPen(QColor(*self.palette[color_idx]), 1)
                painter.setPen(pen)
                painter.drawPoint(QPoint(x, y))
            yield True
        painter.end()

    def eventFilter(self, obj, event):
        """Обработка событий мыши с защитой от рендеринга"""
        if self.is_rendering:
            # Игнорируем события во время рендеринга
            if event.type() in [QEvent.Type.MouseButtonDblClick,
                                QEvent.Type.MouseButtonPress,
                                QEvent.Type.MouseMove]:
                return True

        if event.type() == QEvent.Type.MouseButtonDblClick:
            if event.button() == Qt.MouseButton.LeftButton:
                # Защита от слишком маленькой рамки
                if self.frame.width() < 30 or self.frame.height() < 30:
                    return False

                # Расчёт координат для приближения
                old_xa, old_ya, old_xb, old_yb = self.images[-1]['params']
                new_xa = old_xa + self.frame.x() * (old_xb - old_xa) / 850
                new_ya = old_ya + self.frame.y() * (old_yb - old_ya) / 500
                new_xb = new_xa + self.frame.width() * (old_xb - old_xa) / 850
                new_yb = new_ya + self.frame.height() * (old_yb - old_ya) / 500

                # Создание нового изображения
                new_image = QImage(
                    850, 500, QImage.Format.Format_ARGB32_Premultiplied)
                self.images.append(
                    {'params': (new_xa, new_ya, new_xb, new_yb), 'image': new_image})

                if len(self.images) > self.cache_limit:
                    self.images.pop(0)

                self.start_build_mand()
                return True

            elif event.button() == Qt.MouseButton.RightButton:
                # Возврат на уровень назад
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

                # Ограничение рамки в пределах изображения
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

    # Установка глобального шрифта
    app.setFont(QFont("Segoe UI", 10))

    # Настройка путей для сохранения
    if not os.path.exists(os.path.expanduser("~/fractals")):
        try:
            os.makedirs(os.path.expanduser("~/fractals"))
        except Exception:
            pass

    # Стиль для диалогов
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
