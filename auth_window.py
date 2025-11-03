from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                             QPushButton, QMessageBox, QFrame, QSpacerItem, QSizePolicy)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from registration_dialog import RegistrationDialog

class AuthWindow(QWidget):
    login_success = pyqtSignal(str, str, str)  # id, name, role

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.setWindowTitle("Вход — EliteCars")
        self.setMinimumSize(520, 420)
        self._build()

    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        brand = QFrame()
        brand.setObjectName("SideBar")
        brand.setMinimumWidth(240)
        bl = QVBoxLayout(brand)
        bl.setContentsMargins(24, 24, 24, 24)
        bl.setSpacing(12)

        title = QLabel("EliteCars\nRental Suite")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setStyleSheet("color: white;")
        sub = QLabel("Современная система аренды\nс ролью администратора и сотрудника.")
        sub.setObjectName("TopSub")
        bl.addWidget(title)
        bl.addWidget(sub)
        bl.addStretch()

        panel = QFrame()
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(32, 32, 32, 32)
        pl.setSpacing(16)

        header = QLabel("Вход в систему")
        header.setObjectName("TopTitle")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))

        self.email = QLineEdit()
        self.email.setPlaceholderText("Email")
        self.passw = QLineEdit()
        self.passw.setPlaceholderText("Пароль")
        self.passw.setEchoMode(QLineEdit.EchoMode.Password)

        login = QPushButton("Войти")
        login.clicked.connect(self._login)
        reg = QPushButton("Создать аккаунт")
        reg.clicked.connect(self._open_reg)

        pl.addWidget(header)
        pl.addSpacing(8)
        pl.addWidget(self.email)
        pl.addWidget(self.passw)
        pl.addSpacing(4)
        pl.addWidget(login)
        pl.addWidget(reg)
        pl.addStretch()

        root.addWidget(brand)
        root.addWidget(panel, 1)

    def _login(self):
        email = self.email.text().strip()
        pwd = self.passw.text().strip()
        if not email or not pwd:
            QMessageBox.warning(self, "Ошибка", "Заполните email и пароль")
            return

        active_flag = self.db.get_user_active_flag(email, pwd)
        if active_flag == 0:
            QMessageBox.warning(self, "Ошибка входа", "Ваша учетная запись заблокирована администратором")
            return

        user = self.db.verify_user(email, pwd)
        if not user:
            QMessageBox.warning(self, "Ошибка входа", "Неверные email или пароль")
            return

        user_id, display_name, role = user
        uid = str(user_id or "")
        name = str(display_name or "")
        r = str(role or "employee")
        self.login_success.emit(uid, name, r)

    def _open_reg(self):
        dlg = RegistrationDialog(self.db, self)
        if dlg.exec() == 1:
            QMessageBox.information(self, "Готово", "Регистрация завершена. Войдите под своими данными.")
            self.email.clear()
            self.passw.clear()
            self.email.setFocus()
