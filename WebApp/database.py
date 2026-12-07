import sqlite3
import os
import pandas as pd
import hashlib

# The database file is saved next to this file, inside the WebApp folder
DB_FILE = os.path.join(os.path.dirname(__file__), "PulseFit.db")

def connect():
    return sqlite3.connect(DB_FILE)

def create_tables():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS classes (
                class_id         INTEGER PRIMARY KEY AUTOINCREMENT,
                class_name       TEXT NOT NULL,
                class_instructor TEXT NOT NULL,
                class_date       TEXT NOT NULL,
                class_time       TEXT NOT NULL,
                class_capacity   INTEGER NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS members (
                member_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                member_name   TEXT NOT NULL,
                member_phone  TEXT NOT NULL,
                member_email  TEXT NOT NULL,
                join_date     TEXT NOT NULL,
                member_plan   TEXT NOT NULL,
                member_status TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                booking_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id      INTEGER NOT NULL,
                class_id       INTEGER NOT NULL,
                booking_date   TEXT NOT NULL,
                booking_status TEXT NOT NULL,
                attendance     TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id      INTEGER NOT NULL,
                booking_id     INTEGER NOT NULL,
                amount         REAL NOT NULL,
                payment_date   TEXT NOT NULL,
                payment_status TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS maintenance (
                equipment_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                equipment_name TEXT NOT NULL,
                status         TEXT NOT NULL,
                last_service   TEXT NOT NULL,
                notes          TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username      TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                role          TEXT NOT NULL
            )
        """)
    
def add_class(name, instructor, date, time, capacity):
    with connect() as conn:
        conn.execute(
            "INSERT INTO classes (class_name, class_instructor, class_date, class_time, class_capacity) VALUES (?, ?, ?, ?, ?)",
            (name, instructor, date, time, capacity)
        )

def get_classes():
    with connect() as conn:
        return pd.read_sql("SELECT * FROM classes", conn)

def add_member(name, phone, email, join_date, plan, status):
    with connect() as conn:
        conn.execute(
            "INSERT INTO members (member_name, member_phone, member_email, join_date, member_plan, member_status) VALUES (?, ?, ?, ?, ?, ?)",
            (name, phone, email, join_date, plan, status)
        )


def get_members():
    with connect() as conn:
        return pd.read_sql("SELECT * FROM members", conn)

def add_booking(member_id, class_id, booking_date):
    with connect() as conn:
        # 1. Has this member already booked this class?
        already = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE member_id = ? AND class_id = ?",
            (member_id, class_id)
        ).fetchone()[0]
        if already > 0:
            return "duplicate"

        # 2. How many seats are there, and how many are taken?
        capacity = conn.execute(
            "SELECT class_capacity FROM classes WHERE class_id = ?",
            (class_id,)
        ).fetchone()[0]
        taken = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE class_id = ? AND booking_status = 'confirmed'",
            (class_id,)
        ).fetchone()[0]

        # 3. Seat free = confirmed, class full = waitlisted
        if taken < capacity:
            status = "confirmed"
        else:
            status = "waitlisted"

        conn.execute(
            "INSERT INTO bookings (member_id, class_id, booking_date, booking_status, attendance) VALUES (?, ?, ?, ?, ?)",
            (member_id, class_id, booking_date, status, "pending")
        )
        return status

def get_bookings():
    with connect() as conn:
        return pd.read_sql("""
            SELECT b.booking_id, m.member_name, c.class_name, c.class_date,
                   b.booking_status, b.attendance
            FROM bookings b
            JOIN members m ON b.member_id = m.member_id
            JOIN classes c ON b.class_id = c.class_id
        """, conn)
def add_payment(member_id, booking_id, amount, payment_date, status):
    with connect() as conn:
        conn.execute(
            "INSERT INTO payments (member_id, booking_id, amount, payment_date, payment_status) VALUES (?, ?, ?, ?, ?)",
            (member_id, booking_id, amount, payment_date, status)
        )

def get_payments():
    with connect() as conn:
        return pd.read_sql("""
            SELECT p.payment_id, m.member_name, p.booking_id,
                   p.amount, p.payment_date, p.payment_status
            FROM payments p
            JOIN members m ON p.member_id = m.member_id
        """, conn)
def get_booking_choices():
    with connect() as conn:
        return pd.read_sql("""
            SELECT b.booking_id, b.member_id, m.member_name, c.class_name
            FROM bookings b
            JOIN members m ON b.member_id = m.member_id
            JOIN classes c ON b.class_id = c.class_id
        """, conn)
def add_equipment(name, status, last_service, notes):
    with connect() as conn:
        conn.execute(
            "INSERT INTO maintenance (equipment_name, status, last_service, notes) VALUES (?, ?, ?, ?)",
            (name, status, last_service, notes)
        )

def get_equipment():
    with connect() as conn:
        return pd.read_sql("SELECT * FROM maintenance", conn)
def count_rows(table):
    with connect() as conn:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]

def get_payment_totals():
    with connect() as conn:
        paid = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE payment_status = 'paid'"
        ).fetchone()[0]
        pending = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE payment_status = 'pending'"
        ).fetchone()[0]
        return paid, pending
def get_class_availability():
    with connect() as conn:
        df = pd.read_sql("""
            SELECT c.class_id, c.class_name, c.class_instructor,
                   c.class_capacity, COUNT(b.booking_id) AS booked
            FROM classes c
            LEFT JOIN bookings b
                ON b.class_id = c.class_id AND b.booking_status = 'confirmed'
            GROUP BY c.class_id
        """, conn)
    df["slots_left"] = df["class_capacity"] - df["booked"]
    return df
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def add_user(username, password, role):
    with connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username, hash_password(password), role)
        )

def check_login(username, password):
    with connect() as conn:
        row = conn.execute(
            "SELECT role FROM users WHERE username = ? AND password_hash = ?",
            (username, hash_password(password))
        ).fetchone()
    if row is None:
        return None
    return row[0]
