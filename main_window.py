from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QGridLayout, QFrame, QStackedLayout
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from table_viewer import TableViewer

_ACTIVE_BTN = (
    "background:transparent;color:#ffffff;border:1px solid #2b4f87;"
    "border-left:4px solid #3b82f6;text-align:left;padding:8px 12px;margin:4px 8px;border-radius:12px;"
)
_INACTIVE_BTN = (
    "background:transparent;color:#b7c9e6;text-align:left;padding:8px 12px;margin:4px 8px;"
    "border-radius:12px;border:1px solid transparent;"
)

VISIBLE = {
    "admin": {"dashboard","clients","cars","rental_agreements","service_logs","payments","users"},
    "employee": {"dashboard","clients","cars","rental_agreements","service_logs","payments"},
}

class MainWindow(QWidget):
    show_table = pyqtSignal(str)
    logout_requested = pyqtSignal()

    def __init__(self, db_manager, user_id, full_name, role="employee"):
        super().__init__()
        self.db = db_manager
        self.user_id = user_id
        self.full_name = full_name
        self.role = role or "employee"
        self.sidebar_buttons = {}
        self._build()

    def _hline(self):
        line = QFrame()
        line.setObjectName("SidebarDivider")
        line.setFrameShape(QFrame.Shape.NoFrame)
        line.setMinimumHeight(1)
        line.setMaximumHeight(1)
        return line

    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(8, 12, 8, 12)

        title = QLabel("EliteCars")
        title.setObjectName("SidebarTitle")
        sb.addWidget(title)

        role_label = "Администратор" if self.role == "admin" else "Сотрудник"
        user = QLabel(f"👤 {self.full_name}\nроль: {role_label}")
        user.setObjectName("SidebarUser")
        sb.addWidget(user)

        # верхняя линия
        sb.addWidget(self._hline())

        def add_btn(text, key):
            b = QPushButton(text)
            b.setStyleSheet(_INACTIVE_BTN)
            b.clicked.connect(lambda: self._on_nav(key))
            self.sidebar_buttons[key] = b
            sb.addWidget(b)

        visible = VISIBLE.get(self.role, VISIBLE["employee"])

        if "dashboard" in visible:
            add_btn("🏠 Главное окно", "dashboard")
            sb.addWidget(self._hline())
            sb.addSpacing(4)

        if "clients" in visible: add_btn("👥 Клиенты", "clients")
        if "cars" in visible: add_btn("🚗 Автомобили", "cars")
        if "rental_agreements" in visible: add_btn("📑 Договоры аренды", "rental_agreements")
        if "service_logs" in visible: add_btn("🔧 Сервисные записи", "service_logs")
        if "payments" in visible: add_btn("💳 Платежи", "payments")
        if "users" in visible: add_btn("👤 Пользователи", "users")

        sb.addStretch()

        # Кнопка выхода: красная обводка
        exit_btn = QPushButton("Выход")
        exit_btn.setObjectName("ExitButton")
        exit_btn.clicked.connect(self.logout)
        sb.addWidget(exit_btn)

        # Content stack
        self.stack = QStackedLayout()
        self.dashboard = self._build_dashboard()
        self.table_viewer = TableViewer(self.db, role=self.role)
        self.stack.addWidget(self.dashboard)
        self.stack.addWidget(self.table_viewer)

        root.addWidget(sidebar, 0)
        wrap = QFrame()
        wrap.setLayout(self.stack)
        root.addWidget(wrap, 1)

        self._set_active("dashboard")
        self.stack.setCurrentWidget(self.dashboard)

    def _build_dashboard(self):
        w = QWidget()
        content = QVBoxLayout(w)
        content.setContentsMargins(24, 24, 24, 24)
        content.setSpacing(16)

        header = QLabel("Главное окно")
        header.setFont(QFont('Segoe UI', 18, QFont.Weight.Bold))
        greet = QLabel(f"Добрый день, {self.full_name}!")
        greet.setFont(QFont('Segoe UI', 14))
        content.addWidget(header)
        content.addWidget(greet)

        grid = QGridLayout()
        grid.setSpacing(16)

        def card(title_text, value):
            card = QFrame()
            card.setObjectName("Card")
            v = QVBoxLayout(card)
            t = QLabel(title_text)
            t.setObjectName("CardTitle")
            n = QLabel(str(value))
            n.setObjectName("CardValue")
            v.addWidget(t)
            v.addWidget(n)
            return card

        cars = self._count("SELECT COUNT(*) FROM cars")
        clients = self._count("SELECT COUNT(*) FROM clients")
        active = self._count("SELECT COUNT(*) FROM rental_agreements WHERE agreement_status='active'")
        logs = self._count("SELECT COUNT(*) FROM service_logs")

        grid.addWidget(card("Автомобилей", cars), 0, 0)
        grid.addWidget(card("Клиентов", clients), 0, 1)
        grid.addWidget(card("Договоров (активные)", active), 0, 2)
        grid.addWidget(card("Сервисные записи", logs), 0, 3)

        content.addLayout(grid)
        content.addStretch()
        return w

    def _count(self, sql):
        try:
            row = self.db.fetch_one(sql)
        except TypeError:
            row = self.db.fetch_one(sql, ())
        return int(row[0]) if row and row[0] is not None else 0

    def _on_nav(self, key):
        if key == "dashboard":
            self._set_active(key)
            self.stack.setCurrentWidget(self.dashboard)
            return
        self._set_active(key)
        self.table_viewer.load_table(key)
        self.stack.setCurrentWidget(self.table_viewer)

    def _set_active(self, key):
        for k, b in self.sidebar_buttons.items():
            b.setStyleSheet(_ACTIVE_BTN if k == key else _INACTIVE_BTN)

    def logout(self):
        self.logout_requested.emit()
