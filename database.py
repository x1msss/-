import sqlite3
from datetime import datetime, date, timedelta
import hashlib
from typing import Any, Iterable, Optional, Sequence, Tuple


class DatabaseManager:
    def __init__(self, db_path: str = "elite_cars.db"):
        self.db_path = db_path
        self.init_database()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def execute_query(self, query: str, params: Sequence[Any] = ()) -> None:
        conn = self.get_connection()
        try:
            conn.execute(query, params)
            conn.commit()
        finally:
            conn.close()

    def fetch_all(self, query: str, params: Sequence[Any] = ()) -> list[Tuple]:
        conn = self.get_connection()
        try:
            cur = conn.execute(query, params)
            return cur.fetchall()
        finally:
            conn.close()

    def fetch_one(self, query: str, params: Sequence[Any] = ()) -> Optional[Tuple]:
        conn = self.get_connection()
        try:
            cur = conn.execute(query, params)
            return cur.fetchone()
        finally:
            conn.close()

    def get_table_columns(self, table_name: str) -> list[str]:
        conn = self.get_connection()
        try:
            cur = conn.execute(f"PRAGMA table_info({table_name})")
            return [r[1] for r in cur.fetchall()]
        finally:
            conn.close()

    def init_database(self) -> None:
        self.create_tables()
        self.migrate_users_table()
        self.migrate_cars_add_plate()
        # никаких автосидов

    def create_tables(self) -> None:
        conn = self.get_connection()
        try:
            cur = conn.cursor()

            # users
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id_user INTEGER PRIMARY KEY AUTOINCREMENT,
                    surname VARCHAR(50),
                    name VARCHAR(50),
                    middle_name VARCHAR(50),
                    full_name VARCHAR(160),
                    email VARCHAR(120) UNIQUE,
                    password_hash VARCHAR(128),
                    role VARCHAR(20) DEFAULT 'employee',
                    is_active INTEGER DEFAULT 1,
                    registration_date DATE,
                    birth_date DATE
                )
            """)

            # clients
            cur.execute("""
                CREATE TABLE IF NOT EXISTS clients (
                    id_client INTEGER PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(50) NOT NULL,
                    surname VARCHAR(50) NOT NULL,
                    middle_name VARCHAR(50),
                    driver_license_series CHAR(4),
                    driver_license_number CHAR(6),
                    passport_series CHAR(4),
                    passport_number CHAR(6),
                    contact_phone CHAR(11),
                    email VARCHAR(100),
                    is_blacklisted INTEGER DEFAULT 0,
                    date_registration DATE
                )
            """)

            # cars
            cur.execute("""
                CREATE TABLE IF NOT EXISTS cars (
                    id_car INTEGER PRIMARY KEY AUTOINCREMENT,
                    vin CHAR(17) UNIQUE,
                    brand VARCHAR(50) NOT NULL,
                    model VARCHAR(50) NOT NULL,
                    year CHAR(4),
                    plate VARCHAR(20),
                    color VARCHAR(30),
                    car_class VARCHAR(40),
                    horse_power INTEGER,
                    transmission VARCHAR(40),
                    status VARCHAR(40) DEFAULT 'available',
                    rental_price_per_day INTEGER,
                    insurance_date DATE,
                    mileage INTEGER
                )
            """)

            # rental agreements
            cur.execute("""
                CREATE TABLE IF NOT EXISTS rental_agreements (
                    id_agreement INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_client INTEGER NOT NULL,
                    id_car INTEGER NOT NULL,
                    start_datetime DATE,
                    end_datetime DATE,
                    actual_end_datetime DATE,
                    total_days INTEGER,
                    total_cost INTEGER,
                    security_deposit INTEGER,
                    agreement_status VARCHAR(20),
                    mileage_start INTEGER,
                    mileage_end INTEGER,
                    signed_at DATE,
                    FOREIGN KEY (id_client) REFERENCES clients(id_client) ON DELETE CASCADE,
                    FOREIGN KEY (id_car) REFERENCES cars(id_car) ON DELETE CASCADE
                )
            """)

            # service logs
            cur.execute("""
                CREATE TABLE IF NOT EXISTS service_logs (
                    id_log INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_car INTEGER NOT NULL,
                    id_agreement INTEGER,
                    log_type VARCHAR(40),
                    log_date DATE,
                    cost INTEGER,
                    mileage INTEGER,
                    description VARCHAR(1000),
                    mechanic_notes VARCHAR(1000),
                    FOREIGN KEY (id_car) REFERENCES cars(id_car) ON DELETE CASCADE,
                    FOREIGN KEY (id_agreement) REFERENCES rental_agreements(id_agreement) ON DELETE CASCADE
                )
            """)

            # payments
            cur.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    id_payment INTEGER PRIMARY KEY AUTOINCREMENT,
                    id_agreement INTEGER,
                    payment_type VARCHAR(30),
                    amount INTEGER,
                    status VARCHAR(15),
                    payment_method VARCHAR(15),
                    transaction_date DATE,
                    description VARCHAR(100),
                    FOREIGN KEY (id_agreement) REFERENCES rental_agreements(id_agreement) ON DELETE CASCADE
                )
            """)

            conn.commit()
        finally:
            conn.close()

    def migrate_users_table(self) -> None:
        """Добавить недостающие поля и привести роль/ФИО."""
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(users)")
            cols = {r[1] for r in cur.fetchall()}

            def add_col(sql: str) -> None:
                cur.execute(sql)
                conn.commit()

            if "role" not in cols:
                add_col("ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'employee'")
            if "is_active" not in cols:
                add_col("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1")
            if "registration_date" not in cols:
                add_col("ALTER TABLE users ADD COLUMN registration_date DATE")
            if "full_name" not in cols:
                add_col("ALTER TABLE users ADD COLUMN full_name VARCHAR(160)")
            if "birth_date" not in cols:
                add_col("ALTER TABLE users ADD COLUMN birth_date DATE")
            if "password_hash" not in cols:
                add_col("ALTER TABLE users ADD COLUMN password_hash VARCHAR(128)")

            cur.execute("""
                UPDATE users
                SET full_name = TRIM(COALESCE(surname,'') || ' ' || COALESCE(name,'') || ' ' || COALESCE(middle_name,''))
                WHERE (full_name IS NULL OR full_name='')
            """)
            conn.commit()
        finally:
            conn.close()

    def migrate_cars_add_plate(self) -> None:
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA table_info(cars)")
            cols = {r[1] for r in cur.fetchall()}
            if "plate" not in cols:
                cur.execute("ALTER TABLE cars ADD COLUMN plate VARCHAR(20)")
                conn.commit()
        finally:
            conn.close()

    def has_sample_data(self) -> bool:
        try:
            row = self.fetch_one("SELECT COUNT(*) FROM clients")
            return bool(row and row[0] > 0)
        except Exception:
            return False

    @staticmethod
    def hash_password(password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    def email_exists(self, email: str) -> bool:
        return self.fetch_one("SELECT 1 FROM users WHERE email=?", (email,)) is not None

    def verify_user(self, email: str, password: str) -> Optional[Tuple[int, str, str]]:
        """Возвращает (id_user, display_name, role) только для активных."""
        pwd = self.hash_password(password)
        row = self.fetch_one(
            """
            SELECT id_user,
                   COALESCE(full_name, TRIM(COALESCE(surname,'')||' '||COALESCE(name,'')||' '||COALESCE(middle_name,''))) AS display_name,
                   COALESCE(role,'employee') AS role
            FROM users
            WHERE email=? AND password_hash=? AND is_active=1
            """,
            (email, pwd),
        )
        return row

    def get_user_active_flag(self, email: str, password: str) -> Optional[int]:
        """1/0 если найден пользователь с этими данными, иначе None."""
        pwd = self.hash_password(password)
        row = self.fetch_one(
            "SELECT is_active FROM users WHERE email=? AND password_hash=?",
            (email, pwd),
        )
        if row is None:
            return None
        try:
            return int(row[0])
        except Exception:
            return None

    def delete_record(self, table: str, rec_id: int) -> bool:
        key = {
            "clients": "id_client",
            "cars": "id_car",
            "rental_agreements": "id_agreement",
            "service_logs": "id_log",
            "payments": "id_payment",
            "users": "id_user",
        }.get(table)
        if not key:
            return False
        self.execute_query(f"DELETE FROM {table} WHERE {key}=?", (rec_id,))
        return True

    def get_related_client_info(self, client_id: int) -> str:
        row = self.fetch_one(
            "SELECT surname, name, COALESCE(middle_name,'') FROM clients WHERE id_client=?",
            (client_id,),
        )
        if row:
            return " ".join([p for p in row if p]).strip()
        return str(client_id)

    def get_related_car_info(self, car_id: int, with_plate: bool = True) -> str:
        row = self.fetch_one(
            "SELECT brand, model, COALESCE(plate,'') FROM cars WHERE id_car=?",
            (car_id,),
        )
        if row:
            brand, model, plate = row
            return f"{brand} {model} ({plate})" if (with_plate and plate) else f"{brand} {model}"
        return str(car_id)

    def get_related_agreement_info(self, agreement_id: int) -> str:
        ag = self.fetch_one(
            "SELECT id_agreement, id_client, id_car FROM rental_agreements WHERE id_agreement=?",
            (agreement_id,),
        )
        if not ag:
            return "Неизвестный договор"
        client_name = self.get_related_client_info(ag[1])
        car_info = self.get_related_car_info(ag[2], with_plate=True)
        return f"Договор #{ag[0]} - {client_name} - {car_info}"

    def reset_all_data(self) -> None:
        """Очищает предметные таблицы и сбрасывает AUTOINCREMENT. Пользователи не трогаются."""
        conn = self.get_connection()
        try:
            cur = conn.cursor()
            cur.execute("PRAGMA foreign_keys=OFF")
            for t in ("payments", "service_logs", "rental_agreements", "clients", "cars"):
                cur.execute(f"DELETE FROM {t}")
            try:
                cur.execute(
                    "DELETE FROM sqlite_sequence WHERE name IN "
                    "('payments','service_logs','rental_agreements','clients','cars')"
                )
            except Exception:
                pass
            conn.commit()
        finally:
            try:
                conn.execute("PRAGMA foreign_keys=ON")
            except Exception:
                pass
            conn.close()

    def seed_small5_ru(self) -> None:
        """Добавляет по 5 записей в clients/cars/rental_agreements/service_logs/payments. Русские подписи."""
        conn = self.get_connection()
        cur = conn.cursor()
        try:
            clients = [
                ("Олег",   "Постоленко", "Петрович",   "5411", "112233", "4809", "334455", "79990001111", "o.postolenko@example.com", 0, "2024-02-14"),
                ("Армен",  "Петросян",   "Гургенович", "5512", "223344", "4907", "556677", "79990002222", "armen.petrosyan@example.com", 0, "2024-02-28"),
                ("Мария",  "Сидорова",   "Ивановна",   "5234", "987654", "4010", "654321", "79990003333", "m.sidorova@example.com", 0, "2024-03-05"),
                ("Алексей","Козлов",     "Владимирович","5310","789012", "4708", "789012", "79990004444", "a.kozlov@example.com", 0, "2024-03-18"),
                ("Дарья",  "Орлова",     "Алексеевна", "6010", "878787", "4617", "232323", "79990005555", "d.orlova@example.com", 0, "2024-04-03"),
            ]
            cur.executemany("""
                INSERT INTO clients
                (name, surname, middle_name, driver_license_series, driver_license_number,
                 passport_series, passport_number, contact_phone, email, is_blacklisted, date_registration)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """, clients)

            cars = [
                ("WP0ZZZ99ZPS123456", "Porsche",       "911 Turbo S",    "2023", "М 376 КВ 77",  "Белый",      "Спорткар", 650, "Автомат", "available", 50000, "2025-12-31", 1200),
                ("WBS8Y9100PA123456", "BMW",           "M8 Competition", "2023", "Р 307 МС 199", "Синий",      "Спорткар", 625, "Автомат", "available", 45000, "2025-11-30",  800),
                ("WDD2239801A654321", "Mercedes-Benz", "S 580 4MATIC",   "2022", "Е 222 ЕЕ 177", "Чёрный",     "Люкс",     503, "Автомат", "available", 38000, "2025-09-30", 15000),
                ("SCBCE63W0LC000777", "Bentley",       "Continental GT", "2020", "Х 444 ХХ 199", "Серебристый","Люкс",     626, "Автомат", "available", 70000, "2025-12-31", 14000),
                ("SALLAAAN8NA123999", "Land Rover",    "Range Rover",    "2022", "В 505 ВВ 797", "Зелёный",    "Люкс",     530, "Автомат", "available", 42000, "2025-12-31", 18000),
            ]
            cur.executemany("""
                INSERT INTO cars
                (vin, brand, model, year, plate, color, car_class, horse_power, transmission, status,
                 rental_price_per_day, insurance_date, mileage)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
            """, cars)

            car_rows = cur.execute("SELECT id_car, rental_price_per_day, mileage FROM cars ORDER BY id_car").fetchall()
            car_price   = {r[0]: int(r[1] or 0) for r in car_rows}
            car_mileage = {r[0]: int(r[2] or 0) for r in car_rows}
            client_ids  = [r[0] for r in cur.execute("SELECT id_client FROM clients ORDER BY id_client").fetchall()]
            car_ids     = [r[0] for r in cur.execute("SELECT id_car FROM cars ORDER BY id_car").fetchall()]

            def days_inclusive(a: date, b: date) -> int:
                return (b - a).days + 1

            agreements = []
            active_cars = set()

            def add_ag(cid, car, start: date, end: date, status: str, m_start: int, m_end: Optional[int]):
                total_days = days_inclusive(start, end)
                total_cost = total_days * car_price[car]
                deposit = 50000 if car_price[car] >= 20000 else 20000
                actual_end = end.isoformat() if status == "completed" else None
                agreements.append((
                    cid, car,
                    start.isoformat(), end.isoformat(), actual_end,
                    total_days, total_cost, deposit, status,
                    m_start, m_end, start.isoformat()
                ))
                if status == "active":
                    active_cars.add(car)
                if status == "completed" and m_end and m_end > car_mileage[car]:
                    car_mileage[car] = m_end

            add_ag(client_ids[0], car_ids[0], date(2025,3,1),  date(2025,3,7),  "completed",
                   car_mileage[car_ids[0]] + 20, car_mileage[car_ids[0]] + 20 + 7*150)
            add_ag(client_ids[2], car_ids[1], date(2025,3,5),  date(2025,3,12), "active",
                   car_mileage[car_ids[1]] + 20, None)
            add_ag(client_ids[3], car_ids[2], date(2025,2,10), date(2025,2,15), "completed",
                   car_mileage[car_ids[2]] + 100, car_mileage[car_ids[2]] + 100 + 5*120)
            add_ag(client_ids[4], car_ids[3], date(2025,1,20), date(2025,1,25), "completed",
                   car_mileage[car_ids[3]] + 50, car_mileage[car_ids[3]] + 50 + 5*100)
            add_ag(client_ids[1], car_ids[4], date(2025,3,10), date(2025,3,18), "active",
                   car_mileage[car_ids[4]] + 75, None)

            cur.executemany("""
                INSERT INTO rental_agreements
                (id_client,id_car,start_datetime,end_datetime,actual_end_datetime,total_days,total_cost,
                 security_deposit,agreement_status,mileage_start,mileage_end,signed_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
            """, agreements)

            for car in car_ids:
                cur.execute("UPDATE cars SET mileage=? WHERE id_car=?", (car_mileage[car], car))
                cur.execute("UPDATE cars SET status=? WHERE id_car=?",
                            ("rented" if car in active_cars else "available", car))

            ag_rows = cur.execute("SELECT id_agreement, id_car, end_datetime FROM rental_agreements ORDER BY id_agreement").fetchall()
            A1_id, A2_id, A3_id, A4_id, A5_id = [r[0] for r in ag_rows[:5]]
            idcar = {r[0]: r[1] for r in ag_rows[:5]}
            enddt = {r[0]: r[2] for r in ag_rows[:5]}

            logs = [
                (idcar[A1_id], A1_id, "Осмотр после аренды", enddt[A1_id], 0,   car_mileage[idcar[A1_id]], "Осмотр после аренды", "Без замечаний"),
                (idcar[A1_id], A1_id, "Замена масла",        "2025-03-06", 8000, max(0, car_mileage[idcar[A1_id]]-150), "Замена масла", "Масло 5W-30"),
                (idcar[A3_id], A3_id, "Плановое ТО",         "2025-02-14",12000, max(0, car_mileage[idcar[A3_id]]-100), "Плановое ТО", "Фильтры и жидкости"),
                (idcar[A3_id], A3_id, "Осмотр после аренды", enddt[A3_id], 0,   car_mileage[idcar[A3_id]], "Осмотр после аренды", "Без замечаний"),
                (idcar[A4_id], A4_id, "Осмотр после аренды", enddt[A4_id], 0,   car_mileage[idcar[A4_id]], "Осмотр после аренды", "Без замечаний"),
            ]
            cur.executemany("""
                INSERT INTO service_logs
                (id_car, id_agreement, log_type, log_date, cost, mileage, description, mechanic_notes)
                VALUES (?,?,?,?,?,?,?,?)
            """, logs)

            pays = []
            for ag_id, start, total in cur.execute(
                "SELECT id_agreement, start_datetime, total_cost FROM rental_agreements ORDER BY id_agreement"
            ).fetchall():
                pays.append((ag_id, "Аренда", int(total or 0), "paid", "Карта", start, "Оплата аренды"))
            cur.executemany("""
                INSERT INTO payments
                (id_agreement, payment_type, amount, status, payment_method, transaction_date, description)
                VALUES (?,?,?,?,?,?,?)
            """, pays)

            conn.commit()
        finally:
            conn.close()

    def reset_and_seed_small5_ru(self) -> None:
        """Сброс всех предметных таблиц и загрузка малого набора по 5 записей."""
        self.reset_all_data()
        self.seed_small5_ru()

    def insert_realistic_sample_data(self) -> None:
        """Старый большой сид. Оставлен для совместимости. Не используется автоматически."""
        pass

    def seed_demo_small_ru(self) -> None:
        """Старый мини-демо (3/2/3). Оставлен для совместимости. Не используется автоматически."""
        pass
