DARK_STYLES = """
* { selection-background-color: #2563eb; selection-color: #ffffff; }
QMainWindow, QDialog, QWidget {
    background-color: #0b1220; color: #e6eef7;
    font-family: 'Segoe UI', Arial, sans-serif; font-size: 12px;
}
QFocusFrame { border: none; }
QWidget:focus { outline: none; }

/* Сайдбар и карточки одного цвета */
QFrame#Sidebar, QFrame#Card {
    background-color: #0b1220;
    border: 1px solid #1b2f56;
    border-radius: 16px;
}
QFrame#Sidebar {
    border-right: 1px solid #1b2f56;
    border-radius: 0;
}

/* Горизонтальные разделители в сайдбаре */
QFrame#SidebarDivider {
    background-color: #1b2f56;
    min-height: 1px; max-height: 1px;
    margin: 6px 4px;
}

/* Заголовки в сайдбаре */
QLabel#SidebarTitle { color: #cde3ff; padding: 14px 16px; font-size: 18px; font-weight: 800; }
QLabel#SidebarUser  { color: #9fb7dd;  padding: 4px 16px 12px 16px; }

/* Кнопки меню */
QPushButton {
    background-color: #10325c; color: #e6eef7; border: 1px solid #1f4f8a;
    border-radius: 10px; padding: 8px 14px;
}
QPushButton:hover { background-color: #15427a; border-color: #2a64b3; }
QPushButton:pressed { background-color: #0e2a4b; }
QPushButton:disabled { background-color: #0d2038; color: #7a8aa6; border-color: #172c4d; }

/* Кнопка выхода: красная обводка, без фона и без иконки */
QPushButton#ExitButton {
    background-color: transparent;
    color: #e6eef7;
    border: 1px solid #ff3b30;
    border-radius: 8px;
    padding: 6px 12px;
    text-align: left;
}
QPushButton#ExitButton:hover { background-color: rgba(255,59,48,0.12); }
QPushButton#ExitButton:pressed { background-color: rgba(255,59,48,0.20); }

/* Поля ввода */
QLineEdit, QComboBox, QDateEdit, QSpinBox, QDoubleSpinBox, QTextEdit {
    background-color: #0f1b31; color: #e6eef7; border: 1px solid #213a6b;
    border-radius: 10px; padding: 6px 10px;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {
    border: 1px solid #3daee9; background-color: #112240;
}

/* Таблица */
QTableWidget {
    background-color: #0d162b; color: #e6eef7; border: 1px solid #1b2f56;
    gridline-color: #1a2b4b; alternate-background-color: #0f1c36;
}
QTableWidget::item { padding: 4px; }
QTableWidget::item:selected { background-color: #17386b; color: #ffffff; }

QHeaderView::section {
    background-color: #0f2446; color: #cde3ff; padding: 6px 8px;
    border: none; border-right: 1px solid #1a2f57; border-bottom: 1px solid #1a2f57;
    font-weight: 700; font-size: 11px;
}

/* Карточки метрик */
QFrame#Card { border: 2px solid #2b4f87; }
QLabel#CardTitle { color: #9fb7dd; font-size: 12px; }
QLabel#CardValue { color: #ffffff; font-size: 28px; font-weight: 800; }

/* Скроллбары */
QScrollBar:vertical { background: #0f1b31; width: 12px; }
QScrollBar::handle:vertical { background: #234a86; border-radius: 6px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: #2d61b8; }
QScrollBar:horizontal { background: #0f1b31; height: 12px; }
QScrollBar::handle:horizontal { background: #234a86; border-radius: 6px; min-width: 24px; }
QScrollBar::handle:horizontal:hover { background: #2d61b8; }
"""
