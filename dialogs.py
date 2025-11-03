from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QComboBox, QDateEdit,
                             QSpinBox, QTextEdit, QCheckBox, QMessageBox,
                             QFormLayout, QWidget, QGroupBox, QGridLayout, QCompleter)
from PyQt6.QtCore import QDate, Qt, QRegularExpression
from PyQt6.QtGui import QFont, QRegularExpressionValidator
from datetime import datetime
import re


PLATE_LETTERS = "АВЕКМНОРСТУХ"
MOSCOW_REGION_CODES = {"77","97","99","177","197","199","777","797","799"}
PLATE_REGEX = QRegularExpression(
    rf"^[{PLATE_LETTERS}]\s\d{{3}}\s[{PLATE_LETTERS}]{{2}}\s(77|97|99|177|197|199|777|797|799)$"
)

CAR_STATUS_EN2RU = {
    'available': 'Доступен',
    'rented': 'Арендован',
    'maintenance': 'На обслуживании',
    'unavailable': 'Недоступен'
}
CAR_STATUS_RU2EN = {v: k for k, v in CAR_STATUS_EN2RU.items()}

AGREEMENT_STATUS_EN2RU = {
    'draft': 'Черновик',
    'active': 'Активен',
    'completed': 'Завершён',
    'cancelled': 'Отменён'
}
AGREEMENT_STATUS_RU2EN = {v: k for k, v in AGREEMENT_STATUS_EN2RU.items()}

PAYMENT_STATUS_EN2RU = {
    'pending': 'В ожидании',
    'paid': 'Оплачен',
    'completed': 'Оплачен',
    'failed': 'Ошибка',
    'refunded': 'Возврат'
}
PAYMENT_STATUS_RU2EN = {v: k for k, v in PAYMENT_STATUS_EN2RU.items()}

def _normalize_plate_text(s: str) -> str:
    s = (s or "").strip().upper()
    return " ".join(s.split())

def _fmt_date_ymd_to_dmy(s: str) -> str:
    if not s:
        return ''
    try:
        return datetime.strptime(s, '%Y-%m-%d').strftime('%d.%m.%Y')
    except Exception:
        return str(s)

def _fmt_int_with_dots(n) -> str:
    try:
        return f"{int(n):,}".replace(',', '.')
    except Exception:
        return '' if n is None else str(n)

def _fmt_money_with_dots(n) -> str:
    try:
        return f"{int(n):,}".replace(',', '.') + ".00"
    except Exception:
        return '' if n is None else str(n)

def _digits_only(s: str) -> str:
    return ''.join(ch for ch in (s or '') if ch.isdigit())

def _fmt_phone_from_digits(d: str) -> str:
    d = _digits_only(d)
    if len(d) != 11:
        return d or ''
    return f"+{d[0]}({d[1:4]}){d[4:7]}-{d[7:9]}-{d[9:11]}"

def _set(lbl: QLabel, val) -> None:
    """Безопасно закинуть текст в QLabel с приведением к str."""
    lbl.setText('' if val is None else str(val))


def _recalc_rental_cost(self):
    if not hasattr(self, 'start_datetime') or not hasattr(self, 'end_datetime'):
        return
    start = self.start_datetime.date()
    end = self.end_datetime.date()
    days = max(1, start.daysTo(end))
    car_id = self._get_selected_car_id()

    price = 0
    if car_id:
        row = self.db_manager.fetch_one(
            "SELECT rental_price_per_day FROM cars WHERE id_car=?", (car_id,)
        )
        try:
            price = int(row[0]) if row and row[0] is not None else 0
        except Exception:
            price = 0

    try:
        self.total_days.blockSignals(True)
        self.total_cost.blockSignals(True)
        self.total_days.setValue(int(days))
        self.total_cost.setValue(int(days * price))
    finally:
        self.total_days.blockSignals(False)
        self.total_cost.blockSignals(False)


class BaseDialog(QDialog):
    def __init__(self, table_name, mode, record_id, db_manager):
        super().__init__()
        self.table_name = table_name
        self.mode = mode
        self.record_id = record_id
        self.db_manager = db_manager
        self.setup_ui()

    def _car_label_with_plate(self, car_id):
        try:
            row = self.db_manager.fetch_one(
                "SELECT brand, model, COALESCE(plate,'') FROM cars WHERE id_car=?",
                (int(car_id),)
            )
            if row:
                return f"{row[0]} {row[1]} ({row[2]})" if row[2] else f"{row[0]} {row[1]}"
        except Exception:
            pass
        return str(car_id or '')

    def _get_selected_car_id(self):
        """Вернуть id выбранного авто из комбобокса или None."""
        if not hasattr(self, 'car_cb'):
            return None
        idx = self.car_cb.currentIndex()
        if idx >= 0:
            try:
                return int(self.car_cb.itemData(idx))
            except Exception:
                pass
        txt = (self.car_cb.currentText() or '').strip()
        idx = self.car_cb.findText(txt, Qt.MatchFlag.MatchFixedString)
        if idx >= 0:
            try:
                return int(self.car_cb.itemData(idx))
            except Exception:
                return None
        return None

    def _recalc_rental_cost(self):
        """Пересчёт дней и стоимости аренды. Работает только в форме договоров."""
        need = all(hasattr(self, a) for a in
                   ('start_datetime', 'end_datetime', 'total_days', 'total_cost'))
        if not need:
            return

        start = self.start_datetime.date()
        end = self.end_datetime.date()
        days = start.daysTo(end)
        if days <= 0:
            days = 1

        price = 0
        car_id = self._get_selected_car_id()
        if car_id:
            row = self.db_manager.fetch_one(
                "SELECT rental_price_per_day FROM cars WHERE id_car=?",
                (car_id,)
            )
            try:
                price = int(row[0]) if row and row[0] is not None else 0
            except Exception:
                price = 0

        try:
            self.total_days.blockSignals(True)
            self.total_cost.blockSignals(True)
            self.total_days.setValue(int(days))
            self.total_cost.setValue(int(days * price))
        finally:
            self.total_days.blockSignals(False)
            self.total_cost.blockSignals(False)

    def setup_ui(self):
        self.setWindowTitle(
            f"{'Просмотр' if self.mode=='view' else ('Редактирование' if self.mode=='edit' else 'Добавление')} {self.get_table_title()}"
        )
        self.setMinimumWidth(560)

        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Форма
        self.form_widget = self.create_form()
        layout.addWidget(self.form_widget)

        # Кнопки
        button_layout = QHBoxLayout()
        if self.mode == 'view':
            close_btn = QPushButton('Закрыть')
            close_btn.clicked.connect(self.reject)
            button_layout.addStretch(); button_layout.addWidget(close_btn)
        else:
            save_btn = QPushButton('Сохранить'); save_btn.clicked.connect(self.save_data)
            cancel_btn = QPushButton('Отмена');   cancel_btn.clicked.connect(self.reject)
            button_layout.addStretch(); button_layout.addWidget(save_btn); button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)
        self.setLayout(layout)

        if self.mode != 'add':
            self.load_data()

    def create_related_info_group(self):
        related_data = self.get_related_data()
        if not related_data:
            return None
        group = QGroupBox("Связанные записи")
        layout = QGridLayout()
        for r, (label_text, value) in enumerate(related_data):
            l = QLabel(label_text + ":"); l.setStyleSheet("color: #9fb4d6;")
            v = QLabel(value);           v.setStyleSheet("color: #e5edff;")
            layout.addWidget(l, r, 0); layout.addWidget(v, r, 1)
        group.setLayout(layout)
        return group

    def get_related_data(self):
        data = []
        if self.table_name == 'rental_agreements' and self.record_id:
            q = """
                SELECT c.surname || ' ' || c.name || ' ' || COALESCE(c.middle_name,'') AS client_name,
                       cars.brand || ' ' || cars.model AS car_name
                FROM rental_agreements ra
                LEFT JOIN clients c ON c.id_client = ra.id_client
                LEFT JOIN cars   ON cars.id_car    = ra.id_car
                WHERE ra.id_agreement=?
            """
            row = self.db_manager.fetch_one(q, (self.record_id,))
            if row:
                data.append(("Клиент", row[0] or ''))
                data.append(("Автомобиль", row[1] or ''))
        return data

    def get_primary_key_name(self):
        return {
            'clients': 'id_client',
            'cars': 'id_car',
            'rental_agreements': 'id_agreement',
            'service_logs': 'id_log',
            'payments': 'id_payment',
            'users': 'id_user'
        }.get(self.table_name, 'id')

    def get_table_title(self):
        return {
            'clients': 'Клиента',
            'cars': 'Автомобиля',
            'rental_agreements': 'Договора аренды',
            'service_logs': 'Сервисной записи',
            'payments': 'Платежа',
            'users': 'Пользователя'
        }.get(self.table_name, self.table_name)

    def create_form(self):
        widget = QWidget()
        layout = QFormLayout(); layout.setVerticalSpacing(8); layout.setHorizontalSpacing(15)

        if self.table_name == 'clients':
            self.setup_clients_form(layout)
        elif self.table_name == 'cars':
            self.setup_cars_form(layout)
        elif self.table_name == 'rental_agreements':
            self.setup_rental_form(layout)
        elif self.table_name == 'service_logs':
            self.setup_service_form(layout)
        elif self.table_name == 'payments':
            self.setup_payments_form(layout)
        elif self.table_name == 'users':
            self.setup_users_form(layout)

        widget.setLayout(layout)
        return widget

    # === Клиенты ===
    def setup_clients_form(self, layout):
        if self.mode == 'view':
            st = "font-size: 13px; padding: 3px;"
            self.name_label = QLabel(); self.name_label.setStyleSheet(st)
            self.surname_label = QLabel(); self.surname_label.setStyleSheet(st)
            self.middle_name_label = QLabel(); self.middle_name_label.setStyleSheet(st)
            self.driver_license_series_label = QLabel(); self.driver_license_series_label.setStyleSheet(st)
            self.driver_license_number_label = QLabel(); self.driver_license_number_label.setStyleSheet(st)
            self.passport_series_label = QLabel(); self.passport_series_label.setStyleSheet(st)
            self.passport_number_label = QLabel(); self.passport_number_label.setStyleSheet(st)
            self.contact_phone_label = QLabel(); self.contact_phone_label.setStyleSheet(st)
            self.email_label = QLabel(); self.email_label.setStyleSheet(st)
            self.is_blacklisted_label = QLabel(); self.is_blacklisted_label.setStyleSheet(st)
            self.date_registration_label = QLabel(); self.date_registration_label.setStyleSheet(st)

            layout.addRow('Имя:', self.name_label)
            layout.addRow('Фамилия:', self.surname_label)
            layout.addRow('Отчество:', self.middle_name_label)
            layout.addRow('Серия В/У:', self.driver_license_series_label)
            layout.addRow('Номер В/У:', self.driver_license_number_label)
            layout.addRow('Серия паспорта:', self.passport_series_label)
            layout.addRow('Номер паспорта:', self.passport_number_label)
            layout.addRow('Телефон:', self.contact_phone_label)
            layout.addRow('Email:', self.email_label)
            layout.addRow('Черный список:', self.is_blacklisted_label)
            layout.addRow('Дата регистрации:', self.date_registration_label)
        else:
            self.surname_edit = QLineEdit()
            self.name_edit = QLineEdit()
            self.middle_name_edit = QLineEdit()
            self.driver_license_series = QLineEdit(); self.driver_license_series.setMaxLength(4)
            self.driver_license_number = QLineEdit(); self.driver_license_number.setMaxLength(6)
            self.passport_series = QLineEdit(); self.passport_series.setMaxLength(4)
            self.passport_number = QLineEdit(); self.passport_number.setMaxLength(6)

            re4 = QRegularExpression(r"\d{0,4}")
            re6 = QRegularExpression(r"\d{0,6}")
            self.driver_license_series.setValidator(QRegularExpressionValidator(re4))
            self.driver_license_number.setValidator(QRegularExpressionValidator(re6))
            self.passport_series.setValidator(QRegularExpressionValidator(re4))
            self.passport_number.setValidator(QRegularExpressionValidator(re6))

            self.contact_phone = QLineEdit()
            self.email = QLineEdit()
            self.is_blacklisted = QCheckBox()
            self.date_registration = QDateEdit(); self.date_registration.setCalendarPopup(True); self.date_registration.setDate(QDate.currentDate())

            layout.addRow('Фамилия:*', self.surname_edit)
            layout.addRow('Имя:*', self.name_edit)
            layout.addRow('Отчество:', self.middle_name_edit)
            layout.addRow('Серия паспорта:*', self.passport_series)
            layout.addRow('Номер паспорта:', self.passport_number)
            layout.addRow('Серия В/У:*', self.driver_license_series)
            layout.addRow('Номер В/У:', self.driver_license_number)
            layout.addRow('Телефон:*', self.contact_phone)
            layout.addRow('Email:', self.email)
            layout.addRow('В черном списке:', self.is_blacklisted)
            layout.addRow('Дата регистрации:', self.date_registration)

    # === Автомобили ===
    def setup_cars_form(self, layout):
        if self.mode == 'view':
            st = "font-size: 13px; padding: 3px;"
            self.vin_label = QLabel();
            self.vin_label.setStyleSheet(st)
            self.brand_label = QLabel();
            self.brand_label.setStyleSheet(st)
            self.model_label = QLabel();
            self.model_label.setStyleSheet(st)
            self.year_label = QLabel();
            self.year_label.setStyleSheet(st)
            self.plate_label = QLabel();
            self.plate_label.setStyleSheet(st)  # ГОС. НОМЕР
            self.color_label = QLabel();
            self.color_label.setStyleSheet(st)
            self.car_class_label = QLabel();
            self.car_class_label.setStyleSheet(st)
            self.horse_power_label = QLabel();
            self.horse_power_label.setStyleSheet(st)
            self.transmission_label = QLabel();
            self.transmission_label.setStyleSheet(st)
            self.status_label = QLabel();
            self.status_label.setStyleSheet(st)
            self.rental_price_label = QLabel();
            self.rental_price_label.setStyleSheet(st)
            self.insurance_date_label = QLabel();
            self.insurance_date_label.setStyleSheet(st)
            self.mileage_label = QLabel();
            self.mileage_label.setStyleSheet(st)

            layout.addRow('VIN:', self.vin_label)
            layout.addRow('Марка:', self.brand_label)
            layout.addRow('Модель:', self.model_label)
            layout.addRow('Год выпуска:', self.year_label)
            layout.addRow('Гос. номер:', self.plate_label)  # после года
            layout.addRow('Цвет:', self.color_label)
            layout.addRow('Класс:', self.car_class_label)
            layout.addRow('Мощность (л.с.):', self.horse_power_label)
            layout.addRow('Коробка передач:', self.transmission_label)
            layout.addRow('Статус:', self.status_label)
            layout.addRow('Цена аренды (в день):', self.rental_price_label)
            layout.addRow('Дата страховки:', self.insurance_date_label)
            layout.addRow('Пробег (км):', self.mileage_label)
        else:
            self.vin = QLineEdit();
            self.vin.setMaxLength(17)
            self.brand = QLineEdit()
            self.model = QLineEdit()
            self.year = QLineEdit();
            self.year.setMaxLength(4)

            # Гос. номер с валидацией формата: "М 332 ММ 199"
            self.plate = QLineEdit()
            self.plate.setPlaceholderText('М 332 ММ 199')
            self.plate.setMaxLength(20)
            try:
                self.plate.setValidator(QRegularExpressionValidator(PLATE_REGEX))
            except Exception:
                pass

            self.color = QLineEdit()
            self.car_class = QComboBox();
            self.car_class.addItems(
                ['Эконом', 'Стандарт', 'Бизнес', 'Премиум', 'Спорт', 'Внедорожник', 'Минивэн', 'Люкс', 'Спорткар']
            )
            self.horse_power = QSpinBox();
            self.horse_power.setRange(0, 2000)
            self.transmission = QComboBox();
            self.transmission.addItems(['Механика', 'Автомат', 'Вариатор', 'Робот'])
            self.status = QComboBox();
            self.status.addItems(list(CAR_STATUS_EN2RU.values()))
            self.rental_price = QSpinBox();
            self.rental_price.setRange(0, 10000000)
            self.insurance_date = QDateEdit();
            self.insurance_date.setCalendarPopup(True)
            self.mileage = QSpinBox();
            self.mileage.setRange(0, 10_000_000)

            layout.addRow('VIN:*', self.vin)
            layout.addRow('Марка:*', self.brand)
            layout.addRow('Модель:*', self.model)
            layout.addRow('Год выпуска:*', self.year)
            layout.addRow('Гос. номер:*', self.plate)  # после года
            layout.addRow('Цвет:*', self.color)
            layout.addRow('Класс:*', self.car_class)
            layout.addRow('Мощность (л.с.):*', self.horse_power)
            layout.addRow('Коробка передач:*', self.transmission)
            layout.addRow('Статус:*', self.status)
            layout.addRow('Цена аренды (в день):*', self.rental_price)
            layout.addRow('Дата страховки:*', self.insurance_date)
            layout.addRow('Пробег (км):*', self.mileage)

    # === Договоры аренды ===
    def setup_rental_form(self, layout):
        if self.mode == 'view':
            st = "font-size: 13px; padding: 3px;"
            self.id_client_label = QLabel();
            self.id_client_label.setStyleSheet(st)
            self.id_car_label = QLabel();
            self.id_car_label.setStyleSheet(st)
            self.start_datetime_label = QLabel();
            self.start_datetime_label.setStyleSheet(st)
            self.end_datetime_label = QLabel();
            self.end_datetime_label.setStyleSheet(st)
            self.actual_end_datetime_label = QLabel();
            self.actual_end_datetime_label.setStyleSheet(st)
            self.total_days_label = QLabel();
            self.total_days_label.setStyleSheet(st)
            self.total_cost_label = QLabel();
            self.total_cost_label.setStyleSheet(st)
            self.security_deposit_label = QLabel();
            self.security_deposit_label.setStyleSheet(st)
            self.agreement_status_label = QLabel();
            self.agreement_status_label.setStyleSheet(st)
            self.mileage_start_label = QLabel();
            self.mileage_start_label.setStyleSheet(st)
            self.mileage_end_label = QLabel();
            self.mileage_end_label.setStyleSheet(st)

            layout.addRow('Клиент:', self.id_client_label)
            layout.addRow('Автомобиль:', self.id_car_label)
            layout.addRow('Дата начала:', self.start_datetime_label)
            layout.addRow('Дата окончания:', self.end_datetime_label)
            layout.addRow('Фактическая дата окончания:', self.actual_end_datetime_label)
            layout.addRow('Всего дней:', self.total_days_label)
            layout.addRow('Общая стоимость:', self.total_cost_label)
            layout.addRow('Залог:', self.security_deposit_label)
            layout.addRow('Статус договора:', self.agreement_status_label)
            layout.addRow('Начальный пробег:', self.mileage_start_label)
            layout.addRow('Конечный пробег:', self.mileage_end_label)
            return

        # ----- режим добавления/редактирования -----
        # Клиент: ФИО с автодополнением
        self.client_cb = QComboBox()
        self.client_cb.setEditable(True)
        self.client_cb.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        clients = self.db_manager.fetch_all(
            "SELECT id_client, surname, name, COALESCE(middle_name,'') "
            "FROM clients ORDER BY surname, name"
        ) or []
        for cid, s, n, m in clients:
            self.client_cb.addItem(f"{s} {n} {m}".strip(), cid)
        comp_clients = QCompleter([self.client_cb.itemText(i) for i in range(self.client_cb.count())])
        comp_clients.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        comp_clients.setFilterMode(Qt.MatchFlag.MatchStartsWith)
        self.client_cb.setCompleter(comp_clients)

        # Авто: Марка Модель (Гос. номер) с автодополнением
        self.car_cb = QComboBox()
        self.car_cb.setEditable(True)
        self.car_cb.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        cars = self.db_manager.fetch_all(
            "SELECT id_car, brand, model, COALESCE(plate,'') "
            "FROM cars ORDER BY brand, model"
        ) or []
        for car_id, b, m, p in cars:
            label = f"{b} {m} ({p})" if p else f"{b} {m}"
            self.car_cb.addItem(label, car_id)
        comp_cars = QCompleter([self.car_cb.itemText(i) for i in range(self.car_cb.count())])
        comp_cars.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        comp_cars.setFilterMode(Qt.MatchFlag.MatchStartsWith)
        self.car_cb.setCompleter(comp_cars)

        # Остальные поля
        self.start_datetime = QDateEdit();
        self.start_datetime.setCalendarPopup(True)
        self.end_datetime = QDateEdit();
        self.end_datetime.setCalendarPopup(True)
        self.actual_end_datetime = QDateEdit();
        self.actual_end_datetime.setCalendarPopup(True)

        self.total_days = QSpinBox();
        self.total_days.setRange(1, 365)
        self.total_cost = QSpinBox();
        self.total_cost.setRange(0, 10_000_000)
        self.security_deposit = QSpinBox();
        self.security_deposit.setRange(0, 1_000_000)

        self.agreement_status = QComboBox()
        if self.mode == 'add':
            self.agreement_status.addItems(['Активен', 'Завершён'])
        else:
            self.agreement_status.addItems(list(AGREEMENT_STATUS_EN2RU.values()))

        self.mileage_start = QSpinBox();
        self.mileage_start.setRange(0, 1_000_000)
        self.mileage_end = QSpinBox();
        self.mileage_end.setRange(0, 1_000_000)

        layout.addRow('Клиент:*', self.client_cb)
        layout.addRow('Автомобиль:*', self.car_cb)
        layout.addRow('Дата начала:*', self.start_datetime)
        layout.addRow('Дата окончания:*', self.end_datetime)
        self.lbl_actual_end = QLabel('Фактическая дата окончания:')
        layout.addRow(self.lbl_actual_end, self.actual_end_datetime)
        layout.addRow('Всего дней:*', self.total_days)
        layout.addRow('Общая стоимость:*', self.total_cost)
        layout.addRow('Залог:*', self.security_deposit)
        layout.addRow('Статус договора:*', self.agreement_status)
        layout.addRow('Начальный пробег:*', self.mileage_start)
        layout.addRow('Конечный пробег:', self.mileage_end)

        # Логика показа/скрытия
        self.agreement_status.currentTextChanged.connect(self._on_status_change)
        self._on_status_change(self.agreement_status.currentText())

        # Пересчёт стоимости и проставление начального пробега из БД авто
        self.car_cb.currentIndexChanged.connect(self._recalc_rental_cost)
        self.car_cb.editTextChanged.connect(self._recalc_rental_cost)
        self.start_datetime.dateChanged.connect(self._recalc_rental_cost)
        self.end_datetime.dateChanged.connect(self._recalc_rental_cost)

        self.car_cb.currentIndexChanged.connect(self._sync_mileage_start_from_car)
        self.car_cb.editTextChanged.connect(self._sync_mileage_start_from_car)

        # Первый расчёт
        self._recalc_rental_cost()
        self._sync_mileage_start_from_car()

    def _sync_mileage_start_from_car(self):
        """В режиме добавления ставит 'Начальный пробег' = mileage из БД выбранного авто."""
        if self.mode != 'add' or not hasattr(self, 'mileage_start'):
            return
        car_id = self._get_selected_car_id()
        if not car_id:
            return
        row = self.db_manager.fetch_one("SELECT mileage FROM cars WHERE id_car=?", (car_id,))
        try:
            km = int(row[0]) if row and row[0] is not None else 0
        except Exception:
            km = 0
        self.mileage_start.setValue(km)

    def _on_status_change(self, text: str):
        active = (text.strip().lower() == 'активен')
        self.actual_end_datetime.setVisible(not active)
        if hasattr(self, 'lbl_actual_end'):
            self.lbl_actual_end.setVisible(not active)

    # === Сервисные записи ===
    def setup_service_form(self, layout):
        if self.mode == 'view':
            st = "font-size: 13px; padding: 3px;"
            self.id_car_label = QLabel(); self.id_car_label.setStyleSheet(st)
            self.id_agreement_label = QLabel(); self.id_agreement_label.setStyleSheet(st)
            self.log_type_label = QLabel(); self.log_type_label.setStyleSheet(st)
            self.log_date_label = QLabel(); self.log_date_label.setStyleSheet(st)
            self.cost_label = QLabel(); self.cost_label.setStyleSheet(st)
            self.mileage_label = QLabel(); self.mileage_label.setStyleSheet(st)
            self.description_label = QLabel(); self.description_label.setStyleSheet(st)
            self.mechanic_notes_label = QLabel(); self.mechanic_notes_label.setStyleSheet(st)

            layout.addRow('№ Автомобиля:', self.id_car_label)
            layout.addRow('№ Договора:', self.id_agreement_label)
            layout.addRow('Тип записи:', self.log_type_label)
            layout.addRow('Дата обслуживания:', self.log_date_label)
            layout.addRow('Стоимость:', self.cost_label)
            layout.addRow('Пробег:', self.mileage_label)
            layout.addRow('Описание:', self.description_label)
            layout.addRow('Заметки механика:', self.mechanic_notes_label)
        else:
            self.id_car = QSpinBox(); self.id_car.setRange(1, 1000000)
            self.id_agreement = QSpinBox(); self.id_agreement.setRange(0, 1000000)
            self.log_type = QComboBox(); self.log_type.addItems(['Техническое обслуживание','Замена масла','Диагностика','Ремонт','Шиномонтаж','Мойка','Прочее'])
            self.log_date = QDateEdit(); self.log_date.setCalendarPopup(True); self.log_date.setDate(QDate.currentDate())
            self.cost = QSpinBox(); self.cost.setRange(0, 100000000)
            self.mileage = QSpinBox(); self.mileage.setRange(0, 10000000)
            self.description = QTextEdit(); self.description.setMaximumHeight(60)
            self.mechanic_notes = QTextEdit(); self.mechanic_notes.setMaximumHeight(60)

            layout.addRow('№ Автомобиля:*', self.id_car)
            layout.addRow('№ Договора:', self.id_agreement)
            layout.addRow('Тип записи:*', self.log_type)
            layout.addRow('Дата обслуживания:*', self.log_date)
            layout.addRow('Стоимость:', self.cost)
            layout.addRow('Пробег:', self.mileage)
            layout.addRow('Описание:', self.description)
            layout.addRow('Заметки механика:', self.mechanic_notes)

    # === Платежи ===
    def setup_payments_form(self, layout):
        if self.mode == 'view':
            st = "font-size: 13px; padding: 3px;"
            self.id_agreement_label = QLabel(); self.id_agreement_label.setStyleSheet(st)
            self.payment_type_label = QLabel(); self.payment_type_label.setStyleSheet(st)
            self.amount_label = QLabel(); self.amount_label.setStyleSheet(st)
            self.status_label = QLabel(); self.status_label.setStyleSheet(st)
            self.payment_method_label = QLabel(); self.payment_method_label.setStyleSheet(st)
            self.transaction_date_label = QLabel(); self.transaction_date_label.setStyleSheet(st)
            self.description_label = QLabel(); self.description_label.setStyleSheet(st)

            layout.addRow('№ Договора:', self.id_agreement_label)
            layout.addRow('Тип платежа:', self.payment_type_label)
            layout.addRow('Сумма:', self.amount_label)
            layout.addRow('Статус:', self.status_label)
            layout.addRow('Метод оплаты:', self.payment_method_label)
            layout.addRow('Дата транзакции:', self.transaction_date_label)
            layout.addRow('Описание:', self.description_label)
        else:
            self.id_agreement = QSpinBox(); self.id_agreement.setRange(1, 10000)
            self.payment_type = QComboBox(); self.payment_type.addItems(['Аренда', 'Залог', 'Штраф', 'Дополнительные услуги'])
            self.amount = QSpinBox(); self.amount.setRange(0, 10000000)
            self.status = QComboBox(); self.status.addItems(list(PAYMENT_STATUS_EN2RU.values()))
            self.payment_method = QComboBox(); self.payment_method.addItems(['Наличные', 'Карта', 'Перевод', 'Другое'])
            self.transaction_date = QDateEdit(); self.transaction_date.setDate(QDate.currentDate()); self.transaction_date.setCalendarPopup(True)
            self.description = QTextEdit(); self.description.setMaximumHeight(60)

            layout.addRow('№ Договора:*', self.id_agreement)
            layout.addRow('Тип платежа:*', self.payment_type)
            layout.addRow('Сумма:*', self.amount)
            layout.addRow('Статус:*', self.status)
            layout.addRow('Метод оплаты:*', self.payment_method)
            layout.addRow('Дата транзакции:*', self.transaction_date)
            layout.addRow('Описание:', self.description)

    # === Пользователи ===
    def setup_users_form(self, layout):
        if self.mode == 'view':
            st = "font-size: 13px; padding: 3px;"
            self.uid_label = QLabel(); self.uid_label.setStyleSheet(st)
            self.surname_label = QLabel(); self.surname_label.setStyleSheet(st)
            self.name_label = QLabel(); self.name_label.setStyleSheet(st)
            self.middle_name_label = QLabel(); self.middle_name_label.setStyleSheet(st)
            self.email_label = QLabel(); self.email_label.setStyleSheet(st)
            self.role_label = QLabel(); self.role_label.setStyleSheet(st)
            self.status_label = QLabel(); self.status_label.setStyleSheet(st)
            self.created_label = QLabel(); self.created_label.setStyleSheet(st)

            layout.addRow('ID:', self.uid_label)
            layout.addRow('Фамилия:', self.surname_label)
            layout.addRow('Имя:', self.name_label)
            layout.addRow('Отчество:', self.middle_name_label)
            layout.addRow('Email:', self.email_label)
            layout.addRow('Роль:', self.role_label)
            layout.addRow('Состояние:', self.status_label)
            layout.addRow('Создан:', self.created_label)
        else:
            self.role_combo = QComboBox(); self.role_combo.addItems(['Администратор','Сотрудник'])
            self.status_combo = QComboBox(); self.status_combo.addItems(['Активен','Заблокирован'])

            self.uid_label = QLabel()
            self.surname_label = QLabel()
            self.name_label = QLabel()
            self.middle_name_label = QLabel()
            self.email_label = QLabel()

            layout.addRow('ID:', self.uid_label)
            layout.addRow('Фамилия:', self.surname_label)
            layout.addRow('Имя:', self.name_label)
            layout.addRow('Отчество:', self.middle_name_label)
            layout.addRow('Email:', self.email_label)
            layout.addRow('Новая роль:*', self.role_combo)
            layout.addRow('Статус входа:*', self.status_combo)

    # ---------- Загрузка ----------
    def load_data(self):
        if not self.record_id:
            return
        pk = self.get_primary_key_name()
        q = f"SELECT * FROM {self.table_name} WHERE {pk} = ?"
        try:
            data = self.db_manager.fetch_one(q, (self.record_id,))
            if not data:
                QMessageBox.warning(self, 'Ошибка', 'Запись не найдена!')
                return

            if self.table_name == 'clients':
                self.fill_clients_data(data)
            elif self.table_name == 'cars':
                self.fill_cars_data(data)
            elif self.table_name == 'rental_agreements':
                self.fill_rental_data(data)
            elif self.table_name == 'service_logs':
                self.fill_service_data(data)
            elif self.table_name == 'payments':
                self.fill_payments_data(data)
            elif self.table_name == 'users':
                self.fill_users_data(data)
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка', f'Ошибка при загрузке данных: {e}')

    # ----- fill_* -----
    def fill_clients_data(self, d):
        if self.mode == 'view':
            _set(self.name_label, d[1])
            _set(self.surname_label, d[2])
            _set(self.middle_name_label, d[3])
            _set(self.driver_license_series_label, d[4])
            _set(self.driver_license_number_label, d[5])
            _set(self.passport_series_label, d[6])
            _set(self.passport_number_label, d[7])
            _set(self.contact_phone_label, _fmt_phone_from_digits(d[8] or ''))
            _set(self.email_label, d[9])
            _set(self.is_blacklisted_label, 'Да' if d[10] else 'Нет')
            _set(self.date_registration_label, _fmt_date_ymd_to_dmy(d[11] or ''))
        else:
            self.surname_edit.setText(d[2] or '')
            self.name_edit.setText(d[1] or '')
            self.middle_name_edit.setText(d[3] or '')
            self.driver_license_series.setText(str(d[4] or ''))
            self.driver_license_number.setText(str(d[5] or ''))
            self.passport_series.setText(str(d[6] or ''))
            self.passport_number.setText(str(d[7] or ''))
            self.contact_phone.setText(_fmt_phone_from_digits(d[8] or ''))
            self.email.setText(d[9] or '')
            self.is_blacklisted.setChecked(bool(d[10]))
            if d[11]:
                self.date_registration.setDate(QDate.fromString(str(d[11]), 'yyyy-MM-dd'))

    def fill_cars_data(self, d):
        """
        Не полагаемся на порядок колонок. Берём индексы по именам из БД.
        Поддерживает схему, где plate добавлен в конец (ALTER TABLE) и схему, где plate после year.
        """
        cols = []
        try:
            cols = self.db_manager.get_table_columns('cars') or []
        except Exception:
            pass
        idx = {c: i for i, c in enumerate(cols)}

        def val(name, default=None):
            try:
                return d[idx[name]] if name in idx else default
            except Exception:
                return default

        if self.mode == 'view':
            _set(self.vin_label, val('vin'))
            _set(self.brand_label, val('brand'))
            _set(self.model_label, val('model'))
            _set(self.year_label, val('year'))
            _set(self.plate_label, val('plate'))  # может быть None
            _set(self.color_label, val('color'))
            _set(self.car_class_label, val('car_class'))
            _set(self.horse_power_label, val('horse_power'))
            _set(self.transmission_label, val('transmission'))
            st = val('status')
            _set(self.status_label, CAR_STATUS_EN2RU.get(st or '', st or ''))
            _set(self.rental_price_label, _fmt_money_with_dots(val('rental_price_per_day', 0)))
            _set(self.insurance_date_label, _fmt_date_ymd_to_dmy(val('insurance_date') or ''))
            _set(self.mileage_label, _fmt_int_with_dots(val('mileage', 0)))
        else:
            self.vin.setText(val('vin') or '')
            self.brand.setText(val('brand') or '')
            self.model.setText(val('model') or '')
            self.year.setText(str(val('year') or ''))
            # plate
            if hasattr(self, 'plate'):
                self.plate.setText(val('plate') or '')
            self.color.setText(val('color') or '')

            cc = str(val('car_class') or '')
            i = self.car_class.findText(cc, Qt.MatchFlag.MatchExactly)
            if i >= 0: self.car_class.setCurrentIndex(i)

            try:
                self.horse_power.setValue(int(val('horse_power') or 0))
            except Exception:
                self.horse_power.setValue(0)

            tr = str(val('transmission') or '')
            i = self.transmission.findText(tr, Qt.MatchFlag.MatchExactly)
            if i >= 0: self.transmission.setCurrentIndex(i)

            st = str(val('status') or '')
            ru_st = CAR_STATUS_EN2RU.get(st, st)
            i = self.status.findText(ru_st, Qt.MatchFlag.MatchExactly)
            if i >= 0: self.status.setCurrentIndex(i)

            try:
                self.rental_price.setValue(int(val('rental_price_per_day') or 0))
            except Exception:
                self.rental_price.setValue(0)

            ins = val('insurance_date')
            if ins:
                self.insurance_date.setDate(QDate.fromString(str(ins), 'yyyy-MM-dd'))

            try:
                self.mileage.setValue(int(val('mileage') or 0))
            except Exception:
                self.mileage.setValue(0)

    def fill_rental_data(self, d):
        try:
            cols = self.db_manager.get_table_columns('rental_agreements') or []
        except Exception:
            cols = []
        idx = {c: i for i, c in enumerate(cols)}

        def rval(name, default=None):
            try:
                return d[idx[name]] if name in idx else default
            except Exception:
                return default

        if self.mode == 'view':
            client_id = rval('id_client');
            car_id = rval('id_car')

            # ФИО клиента
            try:
                row = self.db_manager.fetch_one(
                    "SELECT surname, name, COALESCE(middle_name,'') FROM clients WHERE id_client=?",
                    (client_id,)
                )
                fio = " ".join([x for x in row if x]).strip() if row else str(client_id or '')
            except Exception:
                fio = str(client_id or '')
            _set(self.id_client_label, fio)

            # Автомобиль с номером
            _set(self.id_car_label, self._car_label_with_plate(car_id))

            _set(self.start_datetime_label, _fmt_date_ymd_to_dmy(rval('start_datetime') or ''))
            _set(self.end_datetime_label, _fmt_date_ymd_to_dmy(rval('end_datetime') or ''))
            _set(self.actual_end_datetime_label, _fmt_date_ymd_to_dmy(rval('actual_end_datetime') or ''))
            _set(self.total_days_label, _fmt_int_with_dots(rval('total_days')))
            _set(self.total_cost_label, _fmt_money_with_dots(rval('total_cost')))
            _set(self.security_deposit_label, _fmt_money_with_dots(rval('security_deposit')))
            st = rval('agreement_status');
            _set(self.agreement_status_label, AGREEMENT_STATUS_EN2RU.get(st or '', st or ''))
            _set(self.mileage_start_label, _fmt_int_with_dots(rval('mileage_start')))
            _set(self.mileage_end_label, _fmt_int_with_dots(rval('mileage_end')))
        else:
            cid = rval('id_client') or 0
            i = self.client_cb.findData(cid)
            if i >= 0: self.client_cb.setCurrentIndex(i)
            car = rval('id_car') or 0
            j = self.car_cb.findData(car)
            if j >= 0: self.car_cb.setCurrentIndex(j)
            sd = rval('start_datetime');
            ed = rval('end_datetime');
            ad = rval('actual_end_datetime')
            if sd: self.start_datetime.setDate(QDate.fromString(str(sd), 'yyyy-MM-dd'))
            if ed: self.end_datetime.setDate(QDate.fromString(str(ed), 'yyyy-MM-dd'))
            if ad: self.actual_end_datetime.setDate(QDate.fromString(str(ad), 'yyyy-MM-dd'))
            self.total_days.setValue(int(rval('total_days') or 0))
            self.total_cost.setValue(int(rval('total_cost') or 0))
            self.security_deposit.setValue(int(rval('security_deposit') or 0))
            ru = AGREEMENT_STATUS_EN2RU.get(rval('agreement_status') or '', rval('agreement_status') or '')
            k = self.agreement_status.findText(ru, Qt.MatchFlag.MatchExactly)
            if k >= 0: self.agreement_status.setCurrentIndex(k)
            self.mileage_start.setValue(int(rval('mileage_start') or 0))
            self.mileage_end.setValue(int(rval('mileage_end') or 0))
            if hasattr(self, '_recalc_rental_cost'):
                self._recalc_rental_cost()

    def fill_service_data(self, d):
        if self.mode == 'view':
            _set(self.id_car_label, d[1])
            _set(self.id_agreement_label, d[2])
            _set(self.log_type_label, d[3])
            _set(self.log_date_label, _fmt_date_ymd_to_dmy(d[4] or ''))
            _set(self.cost_label, _fmt_money_with_dots(d[5]))
            _set(self.mileage_label, _fmt_int_with_dots(d[6]))
            _set(self.description_label, d[7])
            _set(self.mechanic_notes_label, d[8])
        else:
            self.id_car.setValue(int(d[1] or 0))
            self.id_agreement.setValue(int(d[2] or 0))
            idx = self.log_type.findText(d[3] or '')
            if idx >= 0: self.log_type.setCurrentIndex(idx)
            if d[4]: self.log_date.setDate(QDate.fromString(str(d[4]), 'yyyy-MM-dd'))
            self.cost.setValue(int(d[5] or 0))
            self.mileage.setValue(int(d[6] or 0))
            self.description.setPlainText(d[7] or '')
            self.mechanic_notes.setPlainText(d[8] or '')

    def fill_service_logs_data(self, d):
        # читаем по именам колонок
        try:
            cols = self.db_manager.get_table_columns('service_logs') or []
        except Exception:
            cols = []
        idx = {c: i for i, c in enumerate(cols)}

        def val(name, default=None):
            try:
                return d[idx[name]] if name in idx else default
            except Exception:
                return default

        if self.mode == 'view':
            # Автомобиль: "Марка Модель (Гос. номер)"
            if hasattr(self, 'id_car_label'):
                _set(self.id_car_label, self._car_label_with_plate(val('id_car')))
            if hasattr(self, 'id_agreement_label'):
                _set(self.id_agreement_label, str(val('id_agreement') or ''))
            if hasattr(self, 'log_type_label'):
                _set(self.log_type_label, str(val('log_type') or ''))
            if hasattr(self, 'log_date_label'):
                _set(self.log_date_label, _fmt_date_ymd_to_dmy(val('log_date') or ''))
            if hasattr(self, 'cost_label'):
                _set(self.cost_label, _fmt_money_with_dots(val('cost') or 0))
            if hasattr(self, 'mileage_label'):
                _set(self.mileage_label, _fmt_int_with_dots(val('mileage') or 0))
            if hasattr(self, 'description_label'):
                _set(self.description_label, str(val('description') or ''))
            if hasattr(self, 'mechanic_notes_label'):
                _set(self.mechanic_notes_label, str(val('mechanic_notes') or ''))
        else:
            # редактирование
            try:
                self.id_car.setValue(int(val('id_car') or 0))
            except Exception:
                pass
            try:
                self.id_agreement.setValue(int(val('id_agreement') or 0))
            except Exception:
                pass
            if val('log_date'):
                self.log_date.setDate(QDate.fromString(str(val('log_date')), 'yyyy-MM-dd'))
            if hasattr(self, 'log_type'):
                i = self.log_type.findText(str(val('log_type') or ''), Qt.MatchFlag.MatchExactly)
                if i >= 0:
                    self.log_type.setCurrentIndex(i)
            try:
                self.cost.setValue(int(val('cost') or 0))
            except Exception:
                pass
            try:
                self.mileage.setValue(int(val('mileage') or 0))
            except Exception:
                pass
            if hasattr(self, 'description'):
                self.description.setPlainText(str(val('description') or ''))
            if hasattr(self, 'mechanic_notes'):
                self.mechanic_notes.setPlainText(str(val('mechanic_notes') or ''))

    def fill_payments_data(self, d):
        if self.mode == 'view':
            _set(self.id_agreement_label, d[1])
            _set(self.payment_type_label, d[2])
            _set(self.amount_label, _fmt_money_with_dots(d[3]))
            _set(self.status_label, PAYMENT_STATUS_EN2RU.get(d[4] or '', d[4] or ''))
            _set(self.payment_method_label, d[5])
            _set(self.transaction_date_label, _fmt_date_ymd_to_dmy(d[6] or ''))
            _set(self.description_label, d[7])
        else:
            self.id_agreement.setValue(int(d[1] or 0))
            idx = self.payment_type.findText(d[2] or '')
            if idx >= 0: self.payment_type.setCurrentIndex(idx)
            self.amount.setValue(int(d[3] or 0))
            idx = self.status.findText(PAYMENT_STATUS_EN2RU.get(d[4] or '', d[4] or ''))
            if idx >= 0: self.status.setCurrentIndex(idx)
            idx = self.payment_method.findText(d[5] or '')
            if idx >= 0: self.payment_method.setCurrentIndex(idx)
            if d[6]: self.transaction_date.setDate(QDate.fromString(str(d[6]), 'yyyy-MM-dd'))
            self.description.setPlainText(d[7] or '')

    def fill_users_data(self, d):
        # users: id_user, surname, name, middle_name, full_name, birth_date, email, password_hash, role, registration_date, is_active
        if self.mode == 'view':
            _set(self.uid_label, d[0])
            _set(self.surname_label, d[1])
            _set(self.name_label, d[2])
            _set(self.middle_name_label, d[3])
            _set(self.email_label, d[6])
            _set(self.role_label, 'Администратор' if (d[8] or '')=='admin' else 'Сотрудник')
            created = d[9] or ''
            if isinstance(created, str) and len(created) >= 10:
                created = created[:10].replace('-', '.')
            _set(self.created_label, created)
            _set(self.status_label, 'Активен' if (d[10]==1 or str(d[10])=='1') else 'Заблокирован')
        else:
            _set(self.uid_label, d[0])
            _set(self.surname_label, d[1])
            _set(self.name_label, d[2])
            _set(self.middle_name_label, d[3])
            _set(self.email_label, d[6])
            role_text = 'Администратор' if (d[8] or '')=='admin' else 'Сотрудник'
            i = self.role_combo.findText(role_text)
            if i >= 0: self.role_combo.setCurrentIndex(i)
            st_text = 'Активен' if (d[10]==1 or str(d[10])=='1') else 'Заблокирован'
            i2 = self.status_combo.findText(st_text)
            if i2 >= 0: self.status_combo.setCurrentIndex(i2)

    # ---------- Сохранение ----------
    def save_data(self):
        try:
            if self.table_name == 'clients':
                self.save_clients_data()
            elif self.table_name == 'cars':
                self.save_cars_data()
            elif self.table_name == 'rental_agreements':
                self.save_rental_data()
            elif self.table_name == 'service_logs':
                self.save_service_data()
            elif self.table_name == 'payments':
                self.save_payments_data()
            elif self.table_name == 'users':
                self.save_users_data()
            self.accept()
            QMessageBox.information(self, 'Успех', 'Данные успешно сохранены!')
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка', f'Ошибка при сохранении: {e}')

    # ----- save_* -----
    def save_clients_data(self):
        if not self.surname_edit.text() or not self.name_edit.text() or not self.contact_phone.text():
            raise ValueError("Заполните обязательные поля (Фамилия, Имя, Телефон)")
        if len(_digits_only(self.passport_series.text())) != 4 or len(_digits_only(self.driver_license_series.text())) != 4:
            raise ValueError("Серия паспорта и серия В/У должны содержать ровно 4 цифры")
        phone_digits = _digits_only(self.contact_phone.text())
        if len(phone_digits) != 11:
            raise ValueError("Телефон должен содержать 11 цифр в формате +7(XXX)XXX-XX-XX")

        if self.mode == 'add':
            q = """
                INSERT INTO clients (name, surname, middle_name, driver_license_series, driver_license_number,
                passport_series, passport_number, contact_phone, email, is_blacklisted, date_registration)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            p = (self.name_edit.text(), self.surname_edit.text(), self.middle_name_edit.text(),
                 self.driver_license_series.text(), self.driver_license_number.text(),
                 self.passport_series.text(), self.passport_number.text(),
                 phone_digits, self.email.text(),
                 1 if self.is_blacklisted.isChecked() else 0,
                 self.date_registration.date().toString('yyyy-MM-dd'))
        else:
            q = """
                UPDATE clients SET name=?, surname=?, middle_name=?, driver_license_series=?, driver_license_number=?,
                passport_series=?, passport_number=?, contact_phone=?, email=?, is_blacklisted=?, date_registration=?
                WHERE id_client=?
            """
            p = (self.name_edit.text(), self.surname_edit.text(), self.middle_name_edit.text(),
                 self.driver_license_series.text(), self.driver_license_number.text(),
                 self.passport_series.text(), self.passport_number.text(),
                 phone_digits, self.email.text(),
                 1 if self.is_blacklisted.isChecked() else 0,
                 self.date_registration.date().toString('yyyy-MM-dd'), self.record_id)
        self.db_manager.execute_query(q, p)

    def save_cars_data(self):
        status_code = CAR_STATUS_RU2EN.get(self.status.currentText(), self.status.currentText())

        # нормализуем пробелы и регистр для plate
        def _norm_plate(s: str) -> str:
            s = (s or '').strip().upper()
            s = ' '.join(s.split())
            return s

        plate = _norm_plate(self.plate.text()) if hasattr(self, 'plate') else ''

        if self.mode == 'add':
            q = """
                INSERT INTO cars (vin, brand, model, year, plate, color, car_class, horse_power, transmission,
                                  status, rental_price_per_day, insurance_date, mileage)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            p = (self.vin.text(), self.brand.text(), self.model.text(), self.year.text(), plate, self.color.text(),
                 self.car_class.currentText(), self.horse_power.value(), self.transmission.currentText(),
                 status_code, self.rental_price.value(),
                 self.insurance_date.date().toString('yyyy-MM-dd'), self.mileage.value())
        else:
            q = """
                UPDATE cars SET vin=?, brand=?, model=?, year=?, plate=?, color=?, car_class=?, horse_power=?, transmission=?,
                                status=?, rental_price_per_day=?, insurance_date=?, mileage=?
                WHERE id_car=?
            """
            p = (self.vin.text(), self.brand.text(), self.model.text(), self.year.text(), plate, self.color.text(),
                 self.car_class.currentText(), self.horse_power.value(), self.transmission.currentText(),
                 status_code, self.rental_price.value(),
                 self.insurance_date.date().toString('yyyy-MM-dd'),
                 self.mileage.value(), self.record_id)
        self.db_manager.execute_query(q, p)

    def save_rental_data(self):
        status_code = AGREEMENT_STATUS_RU2EN.get(self.agreement_status.currentText(),
                                                 self.agreement_status.currentText())

        def _selected_id(cb: QComboBox, err: str) -> int:
            txt = (cb.currentText() or '').strip()
            idx = cb.findText(txt, Qt.MatchFlag.MatchFixedString)
            if idx < 0:
                raise ValueError(err)
            return int(cb.itemData(idx))

        client_id = _selected_id(self.client_cb, "Выберите клиента из списка")
        car_id = _selected_id(self.car_cb, "Выберите автомобиль из списка")

        actual_end = None if status_code == 'active' else self.actual_end_datetime.date().toString('yyyy-MM-dd')

        if self.mode == 'add':
            q = """
                INSERT INTO rental_agreements (id_client, id_car, start_datetime, end_datetime,
                actual_end_datetime, total_days, total_cost, security_deposit, agreement_status,
                mileage_start, mileage_end, signed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            p = (
                client_id, car_id,
                self.start_datetime.date().toString('yyyy-MM-dd'),
                self.end_datetime.date().toString('yyyy-MM-dd'),
                actual_end,
                self.total_days.value(), self.total_cost.value(), self.security_deposit.value(),
                status_code, self.mileage_start.value(), self.mileage_end.value(),
                datetime.now().strftime('%Y-%m-%d')
            )
        else:
            q = """
                UPDATE rental_agreements SET id_client=?, id_car=?, start_datetime=?, end_datetime=?,
                actual_end_datetime=?, total_days=?, total_cost=?, security_deposit=?, agreement_status=?,
                mileage_start=?, mileage_end=? WHERE id_agreement=?
            """
            p = (
                client_id, car_id,
                self.start_datetime.date().toString('yyyy-MM-dd'),
                self.end_datetime.date().toString('yyyy-MM-dd'),
                actual_end,
                self.total_days.value(), self.total_cost.value(), self.security_deposit.value(),
                status_code, self.mileage_start.value(), self.mileage_end.value(),
                self.record_id
            )

        self.db_manager.execute_query(q, p)

        # Если договор завершён и указан конечный пробег — обновляем пробег авто в БД
        try:
            if status_code == 'completed' and car_id and int(self.mileage_end.value()) > 0:
                new_km = int(self.mileage_end.value())
                row = self.db_manager.fetch_one("SELECT mileage FROM cars WHERE id_car=?", (car_id,))
                old_km = int(row[0]) if row and row[0] is not None else 0
                if new_km > old_km:
                    self.db_manager.execute_query("UPDATE cars SET mileage=? WHERE id_car=?", (new_km, car_id))
        except Exception:
            # тихо игнорируем, чтобы сохранение договора не падало
            pass

    def save_service_data(self):
        if self.mode == 'add':
            q = """
                INSERT INTO service_logs (id_car, id_agreement, log_type, log_date, cost, mileage, description, mechanic_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
            p = (self.id_car.value(), self.id_agreement.value() or None, self.log_type.currentText(),
                 self.log_date.date().toString('yyyy-MM-dd'),
                 self.cost.value(), self.mileage.value(),
                 self.description.toPlainText(), self.mechanic_notes.toPlainText())
        else:
            q = """
                UPDATE service_logs SET id_car=?, id_agreement=?, log_type=?, log_date=?, cost=?, mileage=?, 
                description=?, mechanic_notes=? WHERE id_log=?
            """
            p = (self.id_car.value(), self.id_agreement.value() or None, self.log_type.currentText(),
                 self.log_date.date().toString('yyyy-MM-dd'),
                 self.cost.value(), self.mileage.value(),
                 self.description.toPlainText(), self.mechanic_notes.toPlainText(), self.record_id)
        self.db_manager.execute_query(q, p)

    def save_payments_data(self):
        status_code = PAYMENT_STATUS_RU2EN.get(self.status.currentText(), self.status.currentText())
        if self.mode == 'add':
            q = """
                INSERT INTO payments (id_agreement, payment_type, amount, status, payment_method, transaction_date, description)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            p = (self.id_agreement.value(), self.payment_type.currentText(), self.amount.value(),
                 status_code, self.payment_method.currentText(),
                 self.transaction_date.date().toString('yyyy-MM-dd'),
                 self.description.toPlainText())
        else:
            q = """
                UPDATE payments SET id_agreement=?, payment_type=?, amount=?, status=?, payment_method=?, 
                transaction_date=?, description=?
                WHERE id_payment=?
            """
            p = (self.id_agreement.value(), self.payment_type.currentText(), self.amount.value(),
                 status_code, self.payment_method.currentText(),
                 self.transaction_date.date().toString('yyyy-MM-dd'),
                 self.description.toPlainText(), self.record_id)
        self.db_manager.execute_query(q, p)

    def save_users_data(self):
        role_map = {'Администратор':'admin', 'Сотрудник':'employee'}
        role_code = role_map.get(self.role_combo.currentText(), 'employee') if hasattr(self, 'role_combo') else None
        is_active_val = 1 if (hasattr(self, 'status_combo') and self.status_combo.currentText() == 'Активен') else 0
        q = "UPDATE users SET role=?, is_active=? WHERE id_user=?"
        p = (role_code, is_active_val, self.record_id)
        self.db_manager.execute_query(q, p)
