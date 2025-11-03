from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QMessageBox, QDateEdit, QFormLayout, QComboBox)
from PyQt6.QtCore import QDate
import re

ROLE_MAP_TO_CODE = {'Сотрудник': 'employee', 'Администратор': 'admin'}

class RegistrationDialog(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("Регистрация — EliteCars")
        self.setMinimumSize(520, 560)
        self._build()

    def _build(self):
        layout = QVBoxLayout(self); layout.setContentsMargins(28,28,28,28); layout.setSpacing(14)

        title = QLabel("Создание аккаунта"); title.setObjectName("TopTitle")
        layout.addWidget(title)

        form = QFormLayout(); form.setSpacing(10)
        self.surname = QLineEdit()
        self.name = QLineEdit()
        self.middlename = QLineEdit()
        self.birth = QDateEdit(); self.birth.setCalendarPopup(True); self.birth.setDate(QDate(1990,1,1))
        self.email = QLineEdit()
        self.p1 = QLineEdit(); self.p1.setEchoMode(QLineEdit.EchoMode.Password)
        self.p2 = QLineEdit(); self.p2.setEchoMode(QLineEdit.EchoMode.Password)
        self.role = QComboBox(); self.role.addItems(["Сотрудник", "Администратор"])

        self.surname.setPlaceholderText("Иванов")
        self.name.setPlaceholderText("Иван")
        self.middlename.setPlaceholderText("Иванович")
        self.email.setPlaceholderText("user@example.com")
        self.p1.setPlaceholderText("Пароль (≥6)")
        self.p2.setPlaceholderText("Повтор пароля")

        form.addRow("Фамилия:*", self.surname)
        form.addRow("Имя:*", self.name)
        form.addRow("Отчество:", self.middlename)
        form.addRow("Дата рождения:*", self.birth)
        form.addRow("Email:*", self.email)
        form.addRow("Пароль:*", self.p1)
        form.addRow("Подтверждение:*", self.p2)
        form.addRow("Роль:*", self.role)
        layout.addLayout(form)

        btns = QHBoxLayout()
        ok = QPushButton("Зарегистрироваться"); ok.clicked.connect(self._submit)
        cancel = QPushButton("Отмена"); cancel.clicked.connect(self.reject)
        btns.addStretch(); btns.addWidget(ok); btns.addWidget(cancel)
        layout.addLayout(btns)

    def _submit(self):
        s = self.surname.text().strip()
        n = self.name.text().strip()
        m = self.middlename.text().strip()
        b = self.birth.date().toString("yyyy-MM-dd")
        e = self.email.text().strip().lower()
        p1 = self.p1.text(); p2 = self.p2.text()
        r_code = ROLE_MAP_TO_CODE.get(self.role.currentText(), 'employee')

        if not s or not n:
            QMessageBox.warning(self, "Ошибка", "Введите фамилию и имя"); return
        if not re.match(r'^[\w\.-]+@[\w\.-]+\.[A-Za-z]{2,}$', e or ""):
            QMessageBox.warning(self, "Ошибка", "Некорректный email"); return
        if len(p1) < 6 or p1 != p2:
            QMessageBox.warning(self, "Ошибка", "Пароли должны совпадать и быть не короче 6 символов"); return
        if self.db.email_exists(e):
            QMessageBox.warning(self, "Ошибка", "Пользователь с таким email уже существует"); return
        if r_code == "admin" and self.db.admins_exist():
            QMessageBox.critical(self, "Ограничение", "Создавать новых администраторов можно только из-под администратора."); return

        if self.db.create_user(s, n, m, b, e, p1, r_code):
            QMessageBox.information(self, "Готово", "Регистрация успешна.")
            self.accept()
        else:
            QMessageBox.critical(self, "Ошибка", "Не удалось создать пользователя.")
