import sys
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QTextEdit, QLineEdit, QPushButton,
    QFileDialog, QMessageBox, QGroupBox, QComboBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QSplitter
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor


class GronsfeldCipher:
    RU_LOWER = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
    RU_UPPER = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    EN_LOWER = "abcdefghijklmnopqrstuvwxyz"
    EN_UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    @classmethod
    def crypt(cls, text: str, key: str, decrypt: bool = False):
        digits = [int(c) for c in key if c.isdigit()]
        if not digits:
            raise ValueError("Ключ для шифра Гронсфельда должен содержать хотя бы одну цифру (0-9)!")

        result = []
        steps = []
        key_idx = 0
        key_len = len(digits)

        for idx, ch in enumerate(text):
            shift = digits[key_idx % key_len]
            actual_shift = -shift if decrypt else shift

            if ch in cls.RU_LOWER:
                base = cls.RU_LOWER
                new_idx = (base.index(ch) + actual_shift) % len(base)
                out_ch = base[new_idx]
                steps.append((idx + 1, ch, str(shift), f"{'+' if not decrypt else '-'}{shift} (RU low)", out_ch))
                key_idx += 1
            elif ch in cls.RU_UPPER:
                base = cls.RU_UPPER
                new_idx = (base.index(ch) + actual_shift) % len(base)
                out_ch = base[new_idx]
                steps.append((idx + 1, ch, str(shift), f"{'+' if not decrypt else '-'}{shift} (RU up)", out_ch))
                key_idx += 1
            elif ch in cls.EN_LOWER:
                base = cls.EN_LOWER
                new_idx = (base.index(ch) + actual_shift) % len(base)
                out_ch = base[new_idx]
                steps.append((idx + 1, ch, str(shift), f"{'+' if not decrypt else '-'}{shift} (EN low)", out_ch))
                key_idx += 1
            elif ch in cls.EN_UPPER:
                base = cls.EN_UPPER
                new_idx = (base.index(ch) + actual_shift) % len(base)
                out_ch = base[new_idx]
                steps.append((idx + 1, ch, str(shift), f"{'+' if not decrypt else '-'}{shift} (EN up)", out_ch))
                key_idx += 1
            else:
                out_ch = ch
                steps.append((idx + 1, ch, "-", "Пропуск (спецсимвол)", out_ch))

            result.append(out_ch)

        return "".join(result), steps


class ColumnarTranspositionCipher:
    PADDING_CHAR = "_"

    @staticmethod
    def _get_column_order(key: str):
        indexed_key = sorted(list(enumerate(key)), key=lambda x: x[1])
        order = [item[0] for item in indexed_key]
        
        ranks = [0] * len(key)
        for rank, col_idx in enumerate(order, start=1):
            ranks[col_idx] = rank
        return order, ranks

    @classmethod
    def encrypt(cls, text: str, key: str):
        key = key.strip()
        if not key:
            raise ValueError("Ключевое слово не может быть пустым!")
        if not text:
            return "", [], []

        k_len = len(key)
        remainder = len(text) % k_len
        pad_len = (k_len - remainder) % k_len
        padded_text = text + (cls.PADDING_CHAR * pad_len)

        num_rows = len(padded_text) // k_len
        grid = [list(padded_text[i * k_len:(i + 1) * k_len]) for i in range(num_rows)]

        order, ranks = cls._get_column_order(key)

        ciphertext = []
        for col_idx in order:
            for r in range(num_rows):
                ciphertext.append(grid[r][col_idx])

        return "".join(ciphertext), grid, ranks

    @classmethod
    def decrypt(cls, text: str, key: str):
        key = key.strip()
        if not key:
            raise ValueError("Ключевое слово не может быть пустым!")
        if not text:
            return "", [], []

        k_len = len(key)
        if len(text) % k_len != 0:
            raise ValueError("Длина шифртекста должна быть кратна длине ключа!")

        num_rows = len(text) // k_len
        order, ranks = cls._get_column_order(key)

        cols = {}
        idx = 0
        for col_idx in order:
            cols[col_idx] = text[idx:idx + num_rows]
            idx += num_rows

        grid = [[""] * k_len for _ in range(num_rows)]
        for r in range(num_rows):
            for c in range(k_len):
                grid[r][c] = cols[c][r]

        plaintext_chars = []
        for r in range(num_rows):
            for c in range(k_len):
                plaintext_chars.append(grid[r][c])

        result = "".join(plaintext_chars).rstrip(cls.PADDING_CHAR)
        return result, grid, ranks


PRESET_EXAMPLES = {
    "1. Мало букв (3-4 повторяющиеся буквы)": 
        "АААББВВААА БББВВАА ВВВААБББ АБАВБАВБ!",
    "2. Все буквы разные (Панграмма)": 
        "Съешь же ещё этих мягких французских булок, да выпей чаю.",
    "3. Смешанный русско-английский текст": 
        "Security Безопасность 2026: Information Protection & Шифрование Данных.",
    "4. Простой короткий тест": 
        "ПРОГРАММИРОВАНИЕ"
}


class CipherTab(QWidget):
    def __init__(self, cipher_type: str):
        super().__init__()
        self.cipher_type = cipher_type
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)


        ctrl_group = QGroupBox("Параметры и тестовые данные")
        ctrl_layout = QHBoxLayout(ctrl_group)

        if self.cipher_type == "gronsfeld":
            key_label = "Цифровой ключ:"
            default_key = "31415"
        else:
            key_label = "Ключевое слово:"
            default_key = "ПАРОЛЬ"

        self.key_edit = QLineEdit(default_key)
        ctrl_layout.addWidget(QLabel(key_label))
        ctrl_layout.addWidget(self.key_edit)

        self.preset_combo = QComboBox()
        self.preset_combo.addItem("-- Выберите тестовый пример --")
        for name in PRESET_EXAMPLES.keys():
            self.preset_combo.addItem(name)
        self.preset_combo.currentIndexChanged.connect(self.load_preset)

        ctrl_layout.addWidget(QLabel("Примеры:"))
        ctrl_layout.addWidget(self.preset_combo)
        main_layout.addWidget(ctrl_group)


        io_widget = QWidget()
        io_layout = QHBoxLayout(io_widget)
        io_layout.setContentsMargins(0, 0, 0, 0)

    
        in_group = QGroupBox("Исходный текст")
        in_vbox = QVBoxLayout(in_group)
        self.in_text = QTextEdit()
        self.in_text.setPlaceholderText("Введите текст или выберите пример выше...")
        in_btn_layout = QHBoxLayout()
        btn_open = QPushButton("📂 Из файла")
        btn_open.clicked.connect(self.load_from_file)
        btn_clear = QPushButton("🗑 Очистить")
        btn_clear.clicked.connect(self.in_text.clear)
        in_btn_layout.addWidget(btn_open)
        in_btn_layout.addWidget(btn_clear)
        in_vbox.addWidget(self.in_text)
        in_vbox.addLayout(in_btn_layout)


        out_group = QGroupBox("Результат")
        out_vbox = QVBoxLayout(out_group)
        self.out_text = QTextEdit()
        self.out_text.setReadOnly(True)
        out_btn_layout = QHBoxLayout()
        btn_save = QPushButton("💾 В файл")
        btn_save.clicked.connect(self.save_to_file)
        btn_copy = QPushButton("◀")
        btn_copy.clicked.connect(self.copy_to_input)
        out_btn_layout.addWidget(btn_save)
        out_btn_layout.addWidget(btn_copy)
        out_vbox.addWidget(self.out_text)
        out_vbox.addLayout(out_btn_layout)

        io_layout.addWidget(in_group)
        io_layout.addWidget(btn_copy)
        io_layout.addWidget(out_group)
        main_layout.addWidget(io_widget)


        vis_group = QGroupBox("Пошаговая визуализация работы алгоритма")
        vis_vbox = QVBoxLayout(vis_group)
        self.table_vis = QTableWidget()
        vis_vbox.addWidget(self.table_vis)
        main_layout.addWidget(vis_group)


        btn_layout = QHBoxLayout()
        btn_encrypt = QPushButton("🔒 Зашифровать")
        btn_encrypt.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold; padding: 7px; font-size: 13px;")
        btn_encrypt.clicked.connect(lambda: self.process(decrypt=False))

        btn_decrypt = QPushButton("🔓 Расшифровать")
        btn_decrypt.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold; padding: 7px; font-size: 13px;")
        btn_decrypt.clicked.connect(lambda: self.process(decrypt=True))

        btn_layout.addWidget(btn_encrypt)
        btn_layout.addWidget(btn_decrypt)
        main_layout.addLayout(btn_layout)

    def load_preset(self):
        choice = self.preset_combo.currentText()
        if choice in PRESET_EXAMPLES:
            self.in_text.setText(PRESET_EXAMPLES[choice])

    def load_from_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Открыть текстовый файл", "", "Текстовые файлы (*.txt);;Все файлы (*)")
        if path:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    self.in_text.setText(f.read())
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось прочитать файл:\n{e}")

    def save_to_file(self):
        text = self.out_text.toPlainText()
        if not text:
            QMessageBox.warning(self, "Предупреждение", "Нет результата для сохранения!")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить файл", "output.txt", "Текстовые файлы (*.txt);;Все файлы (*)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                QMessageBox.information(self, "Успех", "Файл сохранён!")
            except Exception as e:
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить файл:\n{e}")

    def copy_to_input(self):
        self.in_text.setText(self.out_text.toPlainText())

    def process(self, decrypt: bool):
        text = self.in_text.toPlainText()
        key = self.key_edit.text()

        if not text:
            QMessageBox.warning(self, "Внимание", "Поле исходного текста пустое!")
            return

        try:
            if self.cipher_type == "gronsfeld":
                res, steps = GronsfeldCipher.crypt(text, key, decrypt=decrypt)
                self.out_text.setText(res)
                self.visualize_gronsfeld(steps)
            else:
                if decrypt:
                    res, grid, ranks = ColumnarTranspositionCipher.decrypt(text, key)
                else:
                    res, grid, ranks = ColumnarTranspositionCipher.encrypt(text, key)
                self.out_text.setText(res)
                self.visualize_transposition(key, ranks, grid)

        except Exception as e:
            QMessageBox.critical(self, "Ошибка выполнения", str(e))

    def visualize_gronsfeld(self, steps):
        self.table_vis.clear()
        self.table_vis.setColumnCount(5)
        self.table_vis.setHorizontalHeaderLabels([
            "№", "Символ", "Цифра ключа", "Смещение алфавита", "Результат"
        ])

        show_steps = steps[:300]
        self.table_vis.setRowCount(len(show_steps))

        for row, step in enumerate(show_steps):
            for col in range(5):
                item = QTableWidgetItem(str(step[col]))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col == 4:
                    item.setBackground(QColor("#8ab68c"))
                    item.setFont(QFont("Arial", 10, QFont.Weight.Bold))
                elif col == 2:
                    item.setBackground(QColor("#6791b4"))
                self.table_vis.setItem(row, col, item)

        self.table_vis.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def visualize_transposition(self, key, ranks, grid):
        self.table_vis.clear()
        k_len = len(key)
        self.table_vis.setColumnCount(k_len)

        headers = [f"Ключ: '{key[i]}'" for i in range(k_len)]
        self.table_vis.setHorizontalHeaderLabels(headers)

        num_grid_rows = len(grid)
        self.table_vis.setRowCount(num_grid_rows + 1)

        for c in range(k_len):
            rank_item = QTableWidgetItem(f"Порядок: #{ranks[c]}")
            rank_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            rank_item.setBackground(QColor("#d3b96a"))
            rank_item.setFont(QFont("Arial", 9, QFont.Weight.Bold))
            self.table_vis.setItem(0, c, rank_item)

        for r in range(num_grid_rows):
            for c in range(k_len):
                char = grid[r][c]
                display_char = "␣ (пробел)" if char == " " else char
                item = QTableWidgetItem(display_char)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
                if char == ColumnarTranspositionCipher.PADDING_CHAR:
                    item.setBackground(QColor("#ff828f"))
                self.table_vis.setItem(r + 1, c, item)

        row_labels = ["Очередь считывания"] + [f"Строка {i+1}" for i in range(num_grid_rows)]
        self.table_vis.setVerticalHeaderLabels(row_labels)
        self.table_vis.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Лабораторная №5")
        self.resize(1050, 750)
        self.init_ui()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        header_layout = QHBoxLayout()
        title_label = QLabel("Демонстрация и визуализация исторических шифров")
        title_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        btn_help = QPushButton("📖 Описание алгоритмов")
        btn_help.clicked.connect(self.show_help)
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(btn_help)
        main_layout.addLayout(header_layout)

        tabs = QTabWidget()
        tabs.addTab(CipherTab("gronsfeld"), "Шифр Гронсфельда")
        tabs.addTab(CipherTab("transposition"), "Табличная шифровка с ключевым словом")
        main_layout.addWidget(tabs)

    def show_help(self):
        help_text = (
            "<h3>Лабораторная работа №5: Исторические шифры</h3>"
            "<p><b>Вариант 7:</b> Шифр Гронсфельда (№7) и Табличная перестановка (№17).</p>"
            "<hr>"
            "<h4>1. Шифр Гронсфельда (Алгоритм № 7)</h4>"
            "<p><b>Принцип:</b> Каждая буква сдвигается по алфавиту циклически на величину очередной цифры ключа (0–9). "
            "В таблице визуализации подробно отображается шаг каждого символа.</p>"
            "<p><b>Криптостойкость:</b> Низкая. Из-за малого диапазона сдвигов (0–9) легко вскрывается частотным анализом.</p>"
            "<hr>"
            "<h4>2. Табличная шифровка с ключевым словом (Алгоритм № 17)</h4>"
            "<p><b>Принцип:</b> Текст записывается по строкам в таблицу. Столбцы упорядочиваются по алфавиту букв ключевого слова "
            "и считываются в полученном порядке (в визуализации строка «Очередь считывания» показывает приоритет).</p>"
            "<p><b>Криптостойкость:</b> Средняя для ручных шифров. Частотный спектр букв сохраняется, но биграммы разрушаются.</p>"
        )
        msg = QMessageBox(self)
        msg.setWindowTitle("Справка")
        msg.setTextFormat(Qt.TextFormat.RichText)
        msg.setText(help_text)
        msg.exec()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())