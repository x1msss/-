import sys, traceback
from PyQt6.QtWidgets import QApplication, QMessageBox
from auth_window import AuthWindow
from main_window import MainWindow
from database import DatabaseManager
from styles import DARK_STYLES


def excepthook(exc_type, exc, tb):
    msg = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        QMessageBox.critical(None, "Критическая ошибка", msg)
    finally:
        sys.__excepthook__(exc_type, exc, tb)

class CarRentalApp:
    def __init__(self):
        sys.excepthook = excepthook

        self.app = QApplication(sys.argv)
        self.app.setStyleSheet(DARK_STYLES)
        self.app.setApplicationName("Аренда автомобилей")

        self.db_manager = DatabaseManager()

        self.auth_window = AuthWindow(self.db_manager)
        self.main_window = None

        self.auth_window.login_success.connect(
            lambda user_id, full_name, role: self.show_main_window(user_id, full_name, role)
        )

        self.auth_window.show()

    def show_main_window(self, user_id: str, full_name: str, role: str):
        try:
            self.auth_window.hide()
        except Exception:
            pass
        try:
            self.main_window = MainWindow(self.db_manager, user_id, full_name, role or "employee")
            self.main_window.logout_requested.connect(self.show_auth_window)
            self.main_window.showMaximized()
        except Exception:
            excepthook(*sys.exc_info())
            self.show_auth_window()

    def show_auth_window(self):
        if self.main_window:
            try:
                self.main_window.hide()
            except Exception:
                pass
        self.auth_window.show()

    def run(self):
        sys.exit(self.app.exec())


if __name__ == "__main__":
    CarRentalApp().run()
