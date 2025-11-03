from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
    QLineEdit, QAbstractItemView, QDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from dialogs import BaseDialog
from datetime import datetime

CAR_STATUS = {
    'available': 'Доступен',
    'rented': 'Арендован',
    'maintenance': 'На обслуживании',
    'unavailable': 'Недоступен'
}
AGR_STATUS = {'draft': 'Черновик', 'active': 'Активен', 'completed': 'Завершён', 'cancelled': 'Отменён'}
PAY_STATUS = {'pending': 'Ожидает', 'paid': 'Оплачен', 'failed': 'Ошибка', 'refunded': 'Возврат'}

def fmt_date(s):
    try:
        if not s:
            return ''
        return datetime.strptime(str(s)[:10], '%Y-%m-%d').strftime('%d.%m.%Y')
    except Exception:
        return str(s)

def fmt_money(v):
    try:
        return f"{float(v):,.2f}".replace(',', ' ').replace('.', ',')
    except Exception:
        return str(v)

def fmt_int_dots(v):
    try:
        return f"{int(v):,}".replace(',', '.')
    except Exception:
        return str(v)

def fmt_phone(v):
    s = ''.join(ch for ch in str(v or '') if ch.isdigit())
    if len(s) == 11:
        return f"+{s[0]}({s[1:4]}){s[4:7]}-{s[7:9]}-{s[9:11]}"
    return v or ''

class TableViewer(QWidget):
    """Просмотр таблиц с ролевыми правами. Сотрудник: нет удаления, нет добавления автомобилей."""
    def __init__(self, db_manager, *args, **kwargs):
        super().__init__()
        self.db = db_manager
        self.actor_id = kwargs.get('actor_id')
        self.role = kwargs.get('actor_role') or kwargs.get('role') or 'employee'

        self.current_table = None
        self.current_data = []
        self.current_row = -1
        self.display_columns = []

        self._build()

    def _fetch_all(self, sql, params=None):
        try:
            return self.db.fetch_all(sql) if params is None else self.db.fetch_all(sql, params)
        except Exception:
            return []

    def _fetch_one(self, sql, params=None):
        try:
            return self.db.fetch_one(sql) if params is None else self.db.fetch_one(sql, params)
        except Exception:
            return None

    def _columns(self, table):
        try:
            cols = self.db.get_table_columns(table)
            return cols or []
        except Exception:
            return []

    def _build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)

        top = QHBoxLayout()
        self.table_label = QLabel("Таблица")
        self.table_label.setFont(QFont('Segoe UI', 14, QFont.Weight.Bold))

        self.search = QLineEdit()
        self.search.setPlaceholderText("Поиск…")
        self.search.returnPressed.connect(lambda: self.search_data(self.search.text()))
        btn_clear = QPushButton('Очистить'); btn_clear.clicked.connect(self.clear_search)
        self.btn_add = QPushButton('+ Добавить запись'); self.btn_add.clicked.connect(self.add_record)

        top.addWidget(self.table_label); top.addStretch()
        top.addWidget(self.search); top.addWidget(btn_clear); top.addWidget(self.btn_add)

        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setAlternatingRowColors(True)
        self.table.cellClicked.connect(self._on_row)
        self.table.cellDoubleClicked.connect(self._on_cell_dbl)
        self.table.verticalHeader().setVisible(False)
        try: self.table.setCornerButtonEnabled(False)
        except Exception: pass

        bottom = QHBoxLayout()
        self.edit_btn = QPushButton('✏ Редактировать'); self.edit_btn.setEnabled(False)
        self.view_btn = QPushButton('👁 Просмотр');     self.view_btn.setEnabled(False)
        self.del_btn  = QPushButton('🗑 Удалить');      self.del_btn.setEnabled(False)
        self.edit_btn.clicked.connect(self.edit_record)
        self.view_btn.clicked.connect(self.view_record)
        self.del_btn.clicked.connect(self.delete_record)
        bottom.addWidget(self.edit_btn); bottom.addWidget(self.view_btn); bottom.addWidget(self.del_btn); bottom.addStretch()

        layout.addLayout(top); layout.addWidget(self.table); layout.addLayout(bottom)

    def _rights(self, table):
        is_admin = (self.role == 'admin')
        if table == 'users':
            return {'add': False, 'edit': is_admin, 'delete': False, 'view': True}
        add_ok = True if is_admin else (table != 'cars')
        edit_ok = True
        delete_ok = True if is_admin else False
        return {'add': add_ok, 'edit': edit_ok, 'delete': delete_ok, 'view': True}

    def _update_buttons(self):
        rights = self._rights(self.current_table) if self.current_table else {'add':False,'edit':False,'delete':False,'view':False}
        has_sel = self.current_row >= 0
        self.btn_add.setEnabled(bool(rights['add']))
        self.view_btn.setEnabled(has_sel and rights['view'])
        self.edit_btn.setEnabled(has_sel and rights['edit'])
        self.del_btn.setEnabled(has_sel and rights['delete'])

    def _desired_order(self, table_name):
        if table_name == 'clients':
            return ['id_client','surname','name','middle_name',
                    'driver_license_series','driver_license_number',
                    'passport_series','passport_number',
                    'contact_phone','email','is_blacklisted','date_registration']
        if table_name == 'cars':
            return ['id_car','vin','brand','model','year','plate','color',
                    'car_class','horse_power','transmission','status',
                    'rental_price_per_day','insurance_date','mileage']
        if table_name == 'service_logs':
            # сначала № договора, затем автомобиль (с маркой/моделью)
            return ['id_log','id_agreement','id_car','log_type','log_date',
                    'cost','mileage','description','mechanic_notes']
        if table_name == 'users':
            return ['id_user','surname','name','middle_name','email','role','is_active','registration_date','full_name','birth_date']
        return []

    def _ordered_columns(self, table_name, columns):
        order = self._desired_order(table_name)
        if not order:
            return columns[:]
        out = [c for c in order if c in columns]
        out += [c for c in columns if c not in out]
        return out

    def _select_for_columns(self, table_name, cols):
        cols_sql = ', '.join(cols)
        return f"SELECT {cols_sql} FROM {table_name}"

    def load_table(self, table_name):
        try:
            allowed = {'clients','cars','rental_agreements','service_logs','payments','users'}
            if table_name not in allowed:
                QMessageBox.warning(self, 'Ошибка', f'Неизвестная таблица: {table_name}')
                return

            self.current_table = table_name
            self.table_label.setText(self._display_name(table_name))

            base_cols = self._columns(table_name)
            if table_name == 'users' and 'password_hash' in base_cols:
                base_cols = [c for c in base_cols if c != 'password_hash']
            self.display_columns = self._ordered_columns(table_name, base_cols)

            data = self._fetch_all(self._select_for_columns(table_name, base_cols))
            self.current_data = data

            headers = [self._ru_headers(table_name).get(c, c) for c in self.display_columns]
            self.table.setRowCount(len(data))
            self.table.setColumnCount(len(self.display_columns))
            self.table.setHorizontalHeaderLabels(headers)

            idx = {c: i for i, c in enumerate(base_cols)}
            for r, row in enumerate(data):
                for c, col_name in enumerate(self.display_columns):
                    val = row[idx[col_name]]
                    text, stored_id, clickable = self._format_cell(table_name, col_name, val)
                    it = QTableWidgetItem(text)
                    if clickable:
                        it.setForeground(Qt.GlobalColor.cyan)
                        it.setToolTip("Двойной клик — открыть связанную запись")
                    if stored_id is not None:
                        it.setData(Qt.ItemDataRole.UserRole, stored_id)
                    self.table.setItem(r, c, it)

            self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
            self._apply_custom_widths()
            self.current_row = -1
            self._update_buttons()

        except Exception as e:
            QMessageBox.critical(self, 'Ошибка', f'Не удалось загрузить таблицу: {e}')

    def _format_cell(self, table, col, val):
        if val is None:
            return ('', None, False)

        # FK: клиент
        if table == 'rental_agreements' and col == 'id_client':
            try:
                cid = int(val)
                row = self._fetch_one("SELECT surname, name, COALESCE(middle_name,'') FROM clients WHERE id_client=?", (cid,))
                if row:
                    return (f"{row[0]} {row[1]} {row[2]}".strip(), cid, True)
            except Exception:
                pass
            return (str(val), None, False)

        if (table == 'rental_agreements' and col == 'id_car') or (table == 'service_logs' and col == 'id_car'):
            try:
                car = int(val)
                row = self._fetch_one("SELECT brand, model, COALESCE(plate,'') FROM cars WHERE id_car=?", (car,))
                if row:
                    label = f"{row[0]} {row[1]} ({row[2]})" if row[2] else f"{row[0]} {row[1]}"
                    return (label, car, True)
            except Exception:
                pass
            return (str(val), None, False)

        if (table == 'service_logs' and col == 'id_agreement') or (table == 'payments' and col == 'id_agreement'):
            try:
                ag = int(val)
                return (str(ag), ag, True)
            except Exception:
                return (str(val), None, True)

        if table == 'cars' and col == 'status':
            return (CAR_STATUS.get(str(val), str(val)), None, False)
        if table == 'rental_agreements' and col == 'agreement_status':
            return (AGR_STATUS.get(str(val), str(val)), None, False)
        if table == 'payments' and col == 'status':
            return (PAY_STATUS.get(str(val), str(val)), None, False)
        if table == 'users' and col == 'role':
            return ({'admin':'Администратор','employee':'Сотрудник'}.get(str(val), str(val)), None, False)
        if table == 'users' and col == 'is_active':
            try:
                return ('Активен' if int(val) else 'Заблокирован', None, False)
            except Exception:
                return (str(val), None, False)

        if col in {'start_datetime','end_datetime','actual_end_datetime','signed_at',
                   'insurance_date','log_date','transaction_date','date_registration','registration_date', 'birth_date'}:
            return (fmt_date(val), None, False)

        # деньги
        if (table, col) in {
            ('cars','rental_price_per_day'),
            ('rental_agreements','total_cost'),
            ('rental_agreements','security_deposit'),
            ('service_logs','cost'),
            ('payments','amount')
        }:
            return (fmt_money(val), None, False)

        # целые с точками
        if (table, col) in {
            ('cars','mileage'),
            ('service_logs','mileage'),
            ('rental_agreements','mileage_start'),
            ('rental_agreements','mileage_end')
        }:
            return (fmt_int_dots(val), None, False)

        # телефон
        if table == 'clients' and col == 'contact_phone':
            return (fmt_phone(val), None, False)

        # bool
        if table == 'clients' and col == 'is_blacklisted':
            try:
                return ('Да' if int(val) else 'Нет', None, False)
            except Exception:
                return (str(val), None, False)

        return (str(val), None, False)

    def _on_cell_dbl(self, row, col_idx):
        try:
            if row < 0 or col_idx < 0:
                return
            item = self.table.item(row, col_idx)
            if not item:
                return
            stored_id = item.data(Qt.ItemDataRole.UserRole)

            col_name = self.display_columns[col_idx] if col_idx < len(self.display_columns) else None
            target = {
                'rental_agreements': {'id_client': 'clients', 'id_car': 'cars'},
                'service_logs': {'id_car': 'cars', 'id_agreement': 'rental_agreements'},
                'payments': {'id_agreement': 'rental_agreements'}
            }.get(self.current_table, {}).get(col_name)

            if stored_id is not None and target:
                dlg = BaseDialog(target, 'view', int(stored_id), self.db)
                dlg.exec()
        except Exception as e:
            QMessageBox.warning(self, 'Ошибка', f'Переход невозможен: {e}')

    def _on_row(self, row, col):
        self.current_row = row
        self._update_buttons()

    def search_data(self, text):
        text = (text or '').strip().lower()
        if not self.current_table:
            return
        base_cols = self._columns(self.current_table)
        if self.current_table == 'users' and 'password_hash' in base_cols:
            base_cols = [c for c in base_cols if c != 'password_hash']
        self.display_columns = self._ordered_columns(self.current_table, base_cols)

        data = self._fetch_all(self._select_for_columns(self.current_table, base_cols))
        if text:
            data = [row for row in data if any(text in str(v).lower() for v in row)]
        self.current_data = data

        self.table.setRowCount(len(data))
        self.table.setColumnCount(len(self.display_columns))
        self.table.setHorizontalHeaderLabels([self._ru_headers(self.current_table).get(c, c) for c in self.display_columns])

        idx = {c: i for i, c in enumerate(base_cols)}
        for r, row in enumerate(data):
            for c, col_name in enumerate(self.display_columns):
                val = row[idx[col_name]]
                t, sid, click = self._format_cell(self.current_table, col_name, val)
                it = QTableWidgetItem(t)
                if click:
                    it.setForeground(Qt.GlobalColor.cyan)
                    it.setToolTip("Двойной клик — открыть связанную запись")
                if sid is not None:
                    it.setData(Qt.ItemDataRole.UserRole, sid)
                self.table.setItem(r, c, it)

        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._apply_custom_widths()
        self.current_row = -1
        self._update_buttons()

    def clear_search(self):
        self.search.clear()
        self.load_table(self.current_table)

    def add_record(self):
        if not self.current_table:
            return
        rights = self._rights(self.current_table)
        if not rights['add']:
            if self.current_table == 'cars' and self.role != 'admin':
                QMessageBox.information(self, 'Недостаточно прав', 'Добавление автомобилей доступно только администратору.')
            else:
                QMessageBox.information(self, 'Недостаточно прав', 'Добавление недоступно для вашей роли.')
            return
        if self.current_table == 'users':
            QMessageBox.information(self, 'Недоступно', 'Добавление пользователей выполняется через регистрацию.')
            return
        try:
            dlg = BaseDialog(self.current_table, 'add', None, self.db)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self.load_table(self.current_table)
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка', f'Добавление не удалось: {e}')

    def edit_record(self):
        if self.current_row < 0 or not self.current_table:
            return
        rights = self._rights(self.current_table)
        if not rights['edit']:
            QMessageBox.information(self, 'Недостаточно прав', 'Редактирование недоступно для вашей роли.')
            return
        try:
            rec_id = self.current_data[self.current_row][0]
            dlg = BaseDialog(self.current_table, 'edit', rec_id, self.db)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self.load_table(self.current_table)
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка', f'Редактирование не удалось: {e}')

    def view_record(self):
        if self.current_row < 0 or not self.current_table:
            return
        try:
            rec_id = self.current_data[self.current_row][0]
            dlg = BaseDialog(self.current_table, 'view', rec_id, self.db)
            dlg.exec()
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка', f'Просмотр не удалось: {e}')

    def delete_record(self):
        if self.current_row < 0 or not self.current_table:
            return
        rights = self._rights(self.current_table)
        if not rights['delete']:
            QMessageBox.information(self, 'Недостаточно прав', 'Удаление недоступно для вашей роли.')
            return
        if self.current_table == 'users':
            QMessageBox.warning(self, 'Недоступно', 'Удаление пользователей запрещено.')
            return
        try:
            rec_id = self.current_data[self.current_row][0]
            ok = False
            try:
                ok = bool(self.db.delete_record(self.current_table, rec_id))
            except Exception:
                ok = False
            if ok:
                self.load_table(self.current_table)
            else:
                QMessageBox.critical(self, 'Ошибка', 'Удаление невозможно или не поддерживается.')
        except Exception as e:
            QMessageBox.critical(self, 'Ошибка', f'Удаление не удалось: {e}')

    # ----- локализация -----
    def _display_name(self, t):
        return {
            'clients': 'Клиенты',
            'cars': 'Автомобили',
            'rental_agreements': 'Договоры аренды',
            'service_logs': 'Сервисные записи',
            'payments': 'Платежи',
            'users': 'Пользователи'
        }.get(t, t)

    def _ru_headers(self, t):
        return {
            'clients': {
                'id_client': '№ Клиента', 'name': 'Имя', 'surname': 'Фамилия', 'middle_name': 'Отчество',
                'driver_license_series': 'Серия прав', 'driver_license_number': 'Номер прав',
                'passport_series': 'Серия паспорта', 'passport_number': 'Номер паспорта',
                'contact_phone': 'Телефон', 'email': 'Email', 'is_blacklisted': 'Черный список',
                'date_registration': 'Дата регистрации'
            },
            'cars': {
                'id_car': '№ Авто', 'vin': 'VIN код', 'brand': 'Марка', 'model': 'Модель',
                'year': 'Год выпуска', 'plate': 'Гос. номер',
                'color': 'Цвет', 'car_class': 'Класс автомобиля', 'horse_power': 'Мощность (л.с.)',
                'transmission': 'Коробка передач', 'status': 'Статус',
                'rental_price_per_day': 'Цена аренды (в день)', 'insurance_date': 'Дата страховки', 'mileage': 'Пробег (км)'
            },
            'rental_agreements': {
                'id_agreement': '№ Договора', 'id_client': 'Клиент', 'id_car': 'Автомобиль',
                'start_datetime': 'Дата начала', 'end_datetime': 'Дата окончания',
                'actual_end_datetime': 'Фактическая дата окончания', 'total_days': 'Всего дней',
                'total_cost': 'Общая стоимость', 'security_deposit': 'Залог', 'agreement_status': 'Статус договора',
                'mileage_start': 'Пробег начальный', 'mileage_end': 'Пробег конечный', 'signed_at': 'Подписан'
            },
            'service_logs': {
                'id_log': '№ Записи', 'id_agreement': '№ Договора', 'id_car': 'Автомобиль',
                'log_type': 'Тип записи', 'log_date': 'Дата обслуживания', 'cost': 'Стоимость', 'mileage': 'Пробег',
                'description': 'Описание', 'mechanic_notes': 'Заметки механика'
            },
            'payments': {
                'id_payment': '№ Платежа', 'id_agreement': '№ Договора', 'payment_type': 'Тип платежа',
                'amount': 'Сумма', 'status': 'Статус', 'payment_method': 'Метод оплаты',
                'transaction_date': 'Дата транзакции', 'description': 'Описание'
            },
            'users': {
                'id_user': '№ Пользователя', 'surname': 'Фамилия', 'name': 'Имя', 'middle_name': 'Отчество',
                'email': 'Email', 'role': 'Роль', 'is_active': 'Состояние',
                'registration_date': 'Создан', 'full_name': 'ФИО', 'birth_date': 'Дата рождения'
            }
        }.get(t, {})

    # ----- ширины -----
    def _apply_custom_widths(self):
        """Узкие колонки для договоров, чтобы убрать нижнюю прокрутку."""
        try:
            header = self.table.horizontalHeader()
            header.setTextElideMode(Qt.TextElideMode.ElideRight)
            header.setMinimumSectionSize(40)
            if self.current_table == 'rental_agreements':
                name_to_idx = {n: i for i, n in enumerate(self.display_columns)}
                for col, w in (('id_agreement', 70), ('actual_end_datetime', 120)):
                    if col in name_to_idx:
                        idx = name_to_idx[col]
                        header.setSectionResizeMode(idx, QHeaderView.ResizeMode.Fixed)
                        self.table.setColumnWidth(idx, w)
        except Exception:
            pass
