"""SQLite database schema for aviation operations."""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "aviation.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS flights (
            flight_number TEXT PRIMARY KEY,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL,
            departure_time DATETIME NOT NULL,
            arrival_time DATETIME NOT NULL,
            delay_minutes INTEGER DEFAULT 0,
            delay_reason TEXT,
            aircraft_type TEXT NOT NULL,
            crew_issues BOOLEAN DEFAULT 0,
            status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS passenger_complaints (
            complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
            flight_number TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            category TEXT NOT NULL,
            subcategory TEXT,
            description TEXT NOT NULL,
            status TEXT NOT NULL,
            priority TEXT NOT NULL,
            created_at DATETIME NOT NULL,
            resolved_at DATETIME,
            FOREIGN KEY (flight_number) REFERENCES flights(flight_number)
        );

        CREATE TABLE IF NOT EXISTS ticket_cancellations (
            ticket_id TEXT PRIMARY KEY,
            flight_number TEXT NOT NULL,
            customer_id TEXT NOT NULL,
            cancel_reason TEXT NOT NULL,
            refund_status TEXT NOT NULL,
            refund_amount REAL NOT NULL,
            cancel_date DATETIME NOT NULL,
            FOREIGN KEY (flight_number) REFERENCES flights(flight_number)
        );

        CREATE TABLE IF NOT EXISTS weather_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            airport_code TEXT NOT NULL,
            report_date DATE NOT NULL,
            condition TEXT NOT NULL,
            visibility_km REAL,
            wind_speed_knots INTEGER,
            temperature_c REAL,
            is_disruptive BOOLEAN DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS maintenance_logs (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            aircraft_reg TEXT NOT NULL,
            aircraft_type TEXT NOT NULL,
            maintenance_type TEXT NOT NULL,
            description TEXT NOT NULL,
            start_time DATETIME NOT NULL,
            end_time DATETIME,
            status TEXT NOT NULL,
            affected_flights TEXT
        );

        CREATE TABLE IF NOT EXISTS crew_assignments (
            assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
            flight_number TEXT NOT NULL,
            crew_member_id TEXT NOT NULL,
            crew_name TEXT NOT NULL,
            role TEXT NOT NULL,
            status TEXT NOT NULL,
            replacement_id TEXT,
            FOREIGN KEY (flight_number) REFERENCES flights(flight_number)
        );
    """)

    # Indexes for query performance
    cursor.executescript("""
        CREATE INDEX IF NOT EXISTS idx_flights_status ON flights(status);
        CREATE INDEX IF NOT EXISTS idx_flights_delay_reason ON flights(delay_reason);
        CREATE INDEX IF NOT EXISTS idx_flights_departure ON flights(departure_time);
        CREATE INDEX IF NOT EXISTS idx_flights_origin_dest ON flights(origin, destination);

        CREATE INDEX IF NOT EXISTS idx_complaints_flight ON passenger_complaints(flight_number);
        CREATE INDEX IF NOT EXISTS idx_complaints_category ON passenger_complaints(category);
        CREATE INDEX IF NOT EXISTS idx_complaints_status ON passenger_complaints(status);
        CREATE INDEX IF NOT EXISTS idx_complaints_created ON passenger_complaints(created_at);

        CREATE INDEX IF NOT EXISTS idx_cancellations_flight ON ticket_cancellations(flight_number);
        CREATE INDEX IF NOT EXISTS idx_cancellations_reason ON ticket_cancellations(cancel_reason);
        CREATE INDEX IF NOT EXISTS idx_cancellations_refund ON ticket_cancellations(refund_status);

        CREATE INDEX IF NOT EXISTS idx_weather_airport_date ON weather_reports(airport_code, report_date);
        CREATE INDEX IF NOT EXISTS idx_weather_disruptive ON weather_reports(is_disruptive);

        CREATE INDEX IF NOT EXISTS idx_maintenance_aircraft ON maintenance_logs(aircraft_reg);
        CREATE INDEX IF NOT EXISTS idx_maintenance_type ON maintenance_logs(maintenance_type);

        CREATE INDEX IF NOT EXISTS idx_crew_flight ON crew_assignments(flight_number);
        CREATE INDEX IF NOT EXISTS idx_crew_status ON crew_assignments(status);
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print("Tables created successfully.")
