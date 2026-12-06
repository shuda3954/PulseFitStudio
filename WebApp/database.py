import sqlite3
import os
import pandas as pd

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
    
def add_class(name, instructor, date, time, capacity):
    with connect() as conn:
        conn.execute(
            "INSERT INTO classes (class_name, class_instructor, class_date, class_time, class_capacity) VALUES (?, ?, ?, ?, ?)",
            (name, instructor, date, time, capacity)
        )

def get_classes():
    with connect() as conn:
        return pd.read_sql("SELECT * FROM classes", conn)