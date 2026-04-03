"""Generate realistic mock data for aviation operations database."""

import random
import sqlite3
from datetime import datetime, timedelta
from database.models import create_tables, get_connection, DB_PATH
import os

random.seed(42)

# --- Constants ---

ROUTES = [
    ("IST", "ESB"), ("ESB", "IST"),
    ("IST", "AYT"), ("AYT", "IST"),
    ("IST", "ADB"), ("ADB", "IST"),
    ("IST", "SAW"), ("SAW", "IST"),
    ("IST", "TZX"), ("TZX", "IST"),
    ("IST", "JFK"), ("JFK", "IST"),
    ("IST", "LHR"), ("LHR", "IST"),
    ("IST", "CDG"), ("CDG", "IST"),
    ("IST", "FRA"), ("FRA", "IST"),
    ("IST", "DXB"), ("DXB", "IST"),
]

DOMESTIC_ROUTES = [r for r in ROUTES if r[0] in ("IST","ESB","AYT","ADB","SAW","TZX") and r[1] in ("IST","ESB","AYT","ADB","SAW","TZX")]
INTERNATIONAL_ROUTES = [r for r in ROUTES if r not in DOMESTIC_ROUTES]

FLIGHT_DURATIONS = {
    ("IST", "ESB"): 65, ("ESB", "IST"): 65,
    ("IST", "AYT"): 75, ("AYT", "IST"): 75,
    ("IST", "ADB"): 70, ("ADB", "IST"): 70,
    ("IST", "SAW"): 30, ("SAW", "IST"): 30,
    ("IST", "TZX"): 90, ("TZX", "IST"): 90,
    ("IST", "JFK"): 660, ("JFK", "IST"): 600,
    ("IST", "LHR"): 240, ("LHR", "IST"): 210,
    ("IST", "CDG"): 225, ("CDG", "IST"): 195,
    ("IST", "FRA"): 195, ("FRA", "IST"): 180,
    ("IST", "DXB"): 270, ("DXB", "IST"): 255,
}

AIRCRAFT_TYPES = {
    "domestic": ["A321", "B737-800", "A320"],
    "international": ["B777-300ER", "A330-300", "A350-900", "B787-9"],
}

DELAY_REASONS = ["weather", "technical", "crew", "air_traffic", "operational"]

TURKISH_FIRST_NAMES = [
    "Ahmet", "Mehmet", "Ali", "Mustafa", "Hasan", "Hüseyin", "İbrahim", "Osman",
    "Yusuf", "Emre", "Burak", "Murat", "Serkan", "Fatih", "Kemal", "Cem",
    "Ayşe", "Fatma", "Elif", "Zeynep", "Merve", "Selin", "Deniz", "Gül",
    "Esra", "Sibel", "Derya", "Pınar", "Ceren", "Naz", "Ebru", "Burcu",
]

TURKISH_LAST_NAMES = [
    "Yılmaz", "Kaya", "Demir", "Çelik", "Şahin", "Yıldız", "Yıldırım", "Öztürk",
    "Aydın", "Özdemir", "Arslan", "Doğan", "Kılıç", "Aslan", "Çetin", "Koç",
    "Kurt", "Özkan", "Şimşek", "Polat", "Korkmaz", "Aktaş", "Erdoğan", "Güneş",
]

AIRCRAFT_REGISTRATIONS = [
    "TC-JRA", "TC-JRB", "TC-JRC", "TC-JRD", "TC-JRE",
    "TC-JSA", "TC-JSB", "TC-JSC", "TC-JSD", "TC-JSE",
    "TC-LJA", "TC-LJB", "TC-LJC", "TC-LJD", "TC-LJE",
    "TC-LNA", "TC-LNB", "TC-LNC", "TC-LND", "TC-LNE",
]

REG_TO_TYPE = {}
for i, reg in enumerate(AIRCRAFT_REGISTRATIONS):
    if i < 5:
        REG_TO_TYPE[reg] = "A321"
    elif i < 10:
        REG_TO_TYPE[reg] = "B737-800"
    elif i < 15:
        REG_TO_TYPE[reg] = "B777-300ER"
    else:
        REG_TO_TYPE[reg] = "A330-300"

COMPLAINT_TEMPLATES = {
    ("baggage", "lost_baggage"): [
        "Bagajım uçuşta kayboldu, 3 gündür haber alamıyorum.",
        "Bavulum teslim edilmedi, acil ihtiyacım var.",
        "Bagajım başka bir uçuşa gönderilmiş, hâlâ teslim alamadım.",
        "Valizim kayıp, içinde değerli eşyalarım vardı.",
    ],
    ("baggage", "damaged_baggage"): [
        "Valizim hasarlı teslim edildi, tekerleği kırılmış.",
        "Bagajım ezilmiş durumda geldi, içindeki eşyalar zarar görmüş.",
        "Bavulumun fermuarı kırılmış, eşyalarım dağılmış.",
    ],
    ("delay", "long_delay"): [
        "Uçuş 2 saatten fazla rötar yaptı, hiçbir bilgilendirme yapılmadı.",
        "Saatlerce bekledik, rötar nedeni hakkında bilgi verilmedi.",
        "Aktarma uçuşumu kaçırdım, rötar çok uzun sürdü.",
        "Uzun rötar nedeniyle toplantımı kaçırdım, çok mağdur oldum.",
        "3 saat rötar sonrası uçabildik, yolculara yeterli ilgi gösterilmedi.",
    ],
    ("delay", "short_delay"): [
        "30 dakika rötar yaşandı, bilgilendirme geç yapıldı.",
        "Kısa bir rötar oldu ama nedeni açıklanmadı.",
    ],
    ("service", "rude_staff"): [
        "Kabin ekibi çok ilgisizdi, taleplerimiz karşılanmadı.",
        "Yer hizmetleri personeli kaba davrandı.",
        "Check-in sırasında personel çok yavaş ve ilgisizdi.",
        "Kabin ekibinden yardım istedim, geç ve isteksiz karşılık aldım.",
    ],
    ("service", "poor_service"): [
        "Uçuş boyunca servis çok yavaştı.",
        "Eğlence sistemi çalışmıyordu, uzun uçuşta çok sıkıldık.",
    ],
    ("food", "quality"): [
        "Yemek kalitesi çok düşüktü, yenilebilir değildi.",
        "Özel diyet talebim karşılanmadı.",
        "Yemekler soğuk servis edildi.",
    ],
    ("food", "variety"): [
        "Yemek seçenekleri çok kısıtlıydı.",
        "İkram edilen atıştırmalıklar yetersizdi.",
    ],
    ("seat", "comfort"): [
        "Koltuk çok dardı, diz mesafesi yetersizdi.",
        "Koltuk arkalığı kırıktı, yatmıyordu.",
        "Yanımdaki koltukla aramda mesafe çok azdı.",
    ],
    ("seat", "assignment"): [
        "Online seçtiğim koltuk değiştirilmişti.",
        "Ailemle yan yana oturamadık, koltuk ataması hatalıydı.",
    ],
    ("cancellation", "no_notification"): [
        "Uçuş iptal edildi ama zamanında bilgilendirilmedim.",
        "İptal bildirimi çok geç geldi, alternatif uçuş bulamadım.",
    ],
    ("cancellation", "rebooking"): [
        "İptal sonrası verilen alternatif uçuş saati uygun değildi.",
        "İptal edilen uçuş için yeniden rezervasyon yapılamadı.",
    ],
}

CANCEL_REASONS_WEIGHTS = {
    "weather": 0.2,
    "personal": 0.35,
    "schedule_change": 0.2,
    "medical": 0.1,
    "price": 0.15,
}

MAINTENANCE_DESCRIPTIONS = [
    "Motor sensörü değişimi",
    "İniş takımı hidrolik kontrolü",
    "Kabin basınç sistemi bakımı",
    "Aviyonik sistem güncellemesi",
    "APU (Yardımcı Güç Ünitesi) bakımı",
    "Yakıt sistemi sızıntı kontrolü",
    "Lastik değişimi",
    "Kanat ucu onarımı",
    "İletişim sistemi arıza giderme",
    "Klima sistemi filtre değişimi",
    "Kokpit cam değişimi",
    "Kuyruk dümen mekanizması kontrolü",
    "Elektrik jeneratör bakımı",
    "Oksijen sistemi testi",
    "Yangın söndürme sistemi kontrolü",
    "Fren sistemi bakımı",
    "Gövde yapısal inspeksiyon",
    "Kabin aydınlatma sistemi onarımı",
]

WEATHER_AIRPORTS = ["IST", "ESB", "AYT", "ADB"]


def generate_flights(conn: sqlite3.Connection, base_date: datetime, num_days: int = 60):
    """Generate flight records."""
    flights = []
    flight_counter = 1000

    for day_offset in range(num_days):
        current_date = base_date + timedelta(days=day_offset)
        num_flights_today = random.randint(2, 4)

        for _ in range(num_flights_today):
            flight_counter += 1
            flight_number = f"TK-{flight_counter}"

            is_international = random.random() < 0.3
            if is_international:
                route = random.choice(INTERNATIONAL_ROUTES)
                aircraft_type = random.choice(AIRCRAFT_TYPES["international"])
            else:
                route = random.choice(DOMESTIC_ROUTES)
                aircraft_type = random.choice(AIRCRAFT_TYPES["domestic"])

            origin, destination = route
            duration_min = FLIGHT_DURATIONS.get((origin, destination), 120)

            hour = random.choice([6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 19, 20, 21])
            minute = random.choice([0, 15, 30, 45])
            dep_time = current_date.replace(hour=hour, minute=minute, second=0)
            arr_time = dep_time + timedelta(minutes=duration_min)

            # Determine status
            roll = random.random()
            if roll < 0.10:
                status = "cancelled"
                delay_minutes = 0
                delay_reason = None
                crew_issues = 0
            elif roll < 0.40:
                status = "delayed"
                delay_minutes = random.choice([15, 20, 30, 45, 60, 90, 120, 150, 180, 240])
                delay_reason = random.choice(DELAY_REASONS)
                crew_issues = 1 if delay_reason == "crew" else (1 if random.random() < 0.05 else 0)
                arr_time += timedelta(minutes=delay_minutes)
            else:
                status = random.choices(["on_time", "completed"], weights=[0.5, 0.5])[0]
                delay_minutes = 0
                delay_reason = None
                crew_issues = 0

            flights.append((
                flight_number, origin, destination,
                dep_time.strftime("%Y-%m-%d %H:%M:%S"),
                arr_time.strftime("%Y-%m-%d %H:%M:%S"),
                delay_minutes, delay_reason, aircraft_type,
                crew_issues, status
            ))

    conn.executemany(
        "INSERT INTO flights VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        flights
    )
    conn.commit()
    print(f"  {len(flights)} flights generated.")
    return [f[0] for f in flights]


def generate_complaints(conn: sqlite3.Connection, flight_numbers: list, base_date: datetime):
    """Generate passenger complaints linked to flights."""
    complaints = []
    customer_counter = 50000

    # Get delayed/cancelled flights for more complaints
    cursor = conn.execute(
        "SELECT flight_number, status, delay_minutes, departure_time FROM flights WHERE status IN ('delayed', 'cancelled')"
    )
    problem_flights = cursor.fetchall()

    # Generate complaints for problem flights (higher rate)
    for pf in problem_flights:
        fn = pf[0]
        num_complaints = random.randint(1, 3)
        dep_time = datetime.strptime(pf[3], "%Y-%m-%d %H:%M:%S")

        for _ in range(num_complaints):
            customer_counter += 1
            customer_id = f"C-{customer_counter}"

            if pf[1] == "cancelled":
                cat_sub = random.choice([
                    ("cancellation", "no_notification"),
                    ("cancellation", "rebooking"),
                    ("delay", "long_delay"),
                ])
            else:
                cat_sub = random.choice([
                    ("delay", "long_delay"),
                    ("delay", "short_delay"),
                    ("baggage", "lost_baggage"),
                    ("service", "rude_staff"),
                ])

            category, subcategory = cat_sub
            templates = COMPLAINT_TEMPLATES.get((category, subcategory), ["Genel şikayet."])
            description = random.choice(templates)

            priority = random.choices(
                ["low", "medium", "high", "critical"],
                weights=[0.1, 0.3, 0.4, 0.2]
            )[0]
            status = random.choices(
                ["open", "in_progress", "resolved", "closed"],
                weights=[0.25, 0.25, 0.3, 0.2]
            )[0]

            created_at = dep_time + timedelta(hours=random.randint(1, 48))
            resolved_at = None
            if status in ("resolved", "closed"):
                resolved_at = created_at + timedelta(hours=random.randint(12, 120))

            complaints.append((
                fn, customer_id, category, subcategory, description,
                status, priority,
                created_at.strftime("%Y-%m-%d %H:%M:%S"),
                resolved_at.strftime("%Y-%m-%d %H:%M:%S") if resolved_at else None,
            ))

    # Also generate some random complaints for on-time flights
    on_time_flights = [fn for fn in flight_numbers if fn not in [pf[0] for pf in problem_flights]]
    for fn in random.sample(on_time_flights, min(30, len(on_time_flights))):
        customer_counter += 1
        customer_id = f"C-{customer_counter}"

        cat_sub = random.choice([
            ("baggage", "lost_baggage"), ("baggage", "damaged_baggage"),
            ("service", "rude_staff"), ("service", "poor_service"),
            ("food", "quality"), ("food", "variety"),
            ("seat", "comfort"), ("seat", "assignment"),
        ])
        category, subcategory = cat_sub
        templates = COMPLAINT_TEMPLATES.get((category, subcategory), ["Genel şikayet."])
        description = random.choice(templates)

        priority = random.choices(["low", "medium", "high", "critical"], weights=[0.3, 0.4, 0.2, 0.1])[0]
        status = random.choices(["open", "in_progress", "resolved", "closed"], weights=[0.2, 0.3, 0.3, 0.2])[0]

        cursor = conn.execute("SELECT departure_time FROM flights WHERE flight_number = ?", (fn,))
        row = cursor.fetchone()
        dep_time = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S")
        created_at = dep_time + timedelta(hours=random.randint(1, 72))
        resolved_at = None
        if status in ("resolved", "closed"):
            resolved_at = created_at + timedelta(hours=random.randint(12, 120))

        complaints.append((
            fn, customer_id, category, subcategory, description,
            status, priority,
            created_at.strftime("%Y-%m-%d %H:%M:%S"),
            resolved_at.strftime("%Y-%m-%d %H:%M:%S") if resolved_at else None,
        ))

    conn.executemany(
        "INSERT INTO passenger_complaints (flight_number, customer_id, category, subcategory, description, status, priority, created_at, resolved_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        complaints
    )
    conn.commit()
    print(f"  {len(complaints)} complaints generated.")


def generate_cancellations(conn: sqlite3.Connection, flight_numbers: list):
    """Generate ticket cancellations."""
    cancellations = []
    ticket_counter = 900000

    for fn in random.sample(flight_numbers, min(120, len(flight_numbers))):
        cursor = conn.execute("SELECT departure_time, status FROM flights WHERE flight_number = ?", (fn,))
        row = cursor.fetchone()
        dep_time = datetime.strptime(row[0], "%Y-%m-%d %H:%M:%S")

        num_cancels = 1 if row[1] != "cancelled" else random.randint(2, 4)

        for _ in range(num_cancels):
            ticket_counter += 1
            ticket_id = f"T-{ticket_counter}"
            customer_id = f"C-{random.randint(50000, 51000)}"

            reasons = list(CANCEL_REASONS_WEIGHTS.keys())
            weights = list(CANCEL_REASONS_WEIGHTS.values())
            if row[1] == "cancelled":
                weights[0] = 0.5  # weather more likely for cancelled flights
            cancel_reason = random.choices(reasons, weights=weights)[0]

            refund_status = random.choices(
                ["pending", "approved", "rejected", "completed"],
                weights=[0.2, 0.25, 0.1, 0.45]
            )[0]
            refund_amount = round(random.uniform(500, 15000), 2)
            cancel_date = dep_time - timedelta(days=random.randint(0, 14))

            cancellations.append((
                ticket_id, fn, customer_id, cancel_reason,
                refund_status, refund_amount,
                cancel_date.strftime("%Y-%m-%d %H:%M:%S"),
            ))

    conn.executemany(
        "INSERT INTO ticket_cancellations VALUES (?, ?, ?, ?, ?, ?, ?)",
        cancellations
    )
    conn.commit()
    print(f"  {len(cancellations)} ticket cancellations generated.")


def generate_weather(conn: sqlite3.Connection, base_date: datetime, num_days: int = 60):
    """Generate weather reports for airports."""
    reports = []

    for day_offset in range(num_days):
        current_date = base_date + timedelta(days=day_offset)

        for airport in WEATHER_AIRPORTS:
            is_disruptive = random.random() < 0.15

            if is_disruptive:
                condition = random.choice(["snow", "fog", "storm", "thunderstorm"])
                visibility = round(random.uniform(0.5, 3.0), 1)
                wind_speed = random.randint(25, 55)
            else:
                condition = random.choices(
                    ["clear", "rain", "snow", "fog"],
                    weights=[0.5, 0.3, 0.1, 0.1]
                )[0]
                visibility = round(random.uniform(5.0, 15.0), 1)
                wind_speed = random.randint(5, 20)

            month = current_date.month
            if month in (12, 1, 2):
                temp = round(random.uniform(-5, 8), 1)
            elif month in (6, 7, 8):
                temp = round(random.uniform(22, 38), 1)
            else:
                temp = round(random.uniform(8, 22), 1)

            reports.append((
                airport, current_date.strftime("%Y-%m-%d"),
                condition, visibility, wind_speed, temp,
                1 if is_disruptive else 0,
            ))

    conn.executemany(
        "INSERT INTO weather_reports (airport_code, report_date, condition, visibility_km, wind_speed_knots, temperature_c, is_disruptive) VALUES (?, ?, ?, ?, ?, ?, ?)",
        reports
    )
    conn.commit()
    print(f"  {len(reports)} weather reports generated.")


def generate_maintenance(conn: sqlite3.Connection, flight_numbers: list, base_date: datetime, num_days: int = 60):
    """Generate maintenance logs."""
    logs = []

    # Get delayed flights with technical reasons
    cursor = conn.execute(
        "SELECT flight_number, aircraft_type, departure_time FROM flights WHERE delay_reason = 'technical'"
    )
    technical_flights = cursor.fetchall()

    for tf in technical_flights:
        reg = random.choice([r for r, t in REG_TO_TYPE.items() if t == tf[1]] or [random.choice(AIRCRAFT_REGISTRATIONS)])
        dep_time = datetime.strptime(tf[2], "%Y-%m-%d %H:%M:%S")
        start = dep_time - timedelta(hours=random.randint(1, 12))
        end = dep_time + timedelta(hours=random.randint(1, 6))
        m_type = random.choice(["unscheduled", "aog"])

        logs.append((
            reg, tf[1], m_type,
            random.choice(MAINTENANCE_DESCRIPTIONS),
            start.strftime("%Y-%m-%d %H:%M:%S"),
            end.strftime("%Y-%m-%d %H:%M:%S"),
            "completed",
            tf[0],
        ))

    # Scheduled maintenance
    for _ in range(40):
        reg = random.choice(AIRCRAFT_REGISTRATIONS)
        ac_type = REG_TO_TYPE[reg]
        day_offset = random.randint(0, num_days - 1)
        start = (base_date + timedelta(days=day_offset)).replace(
            hour=random.choice([22, 23, 0, 1]),
            minute=0, second=0
        )
        end = start + timedelta(hours=random.randint(4, 10))
        status = random.choices(["completed", "in_progress", "pending"], weights=[0.7, 0.15, 0.15])[0]

        logs.append((
            reg, ac_type, "scheduled",
            random.choice(MAINTENANCE_DESCRIPTIONS),
            start.strftime("%Y-%m-%d %H:%M:%S"),
            end.strftime("%Y-%m-%d %H:%M:%S") if status != "pending" else None,
            status, None,
        ))

    conn.executemany(
        "INSERT INTO maintenance_logs (aircraft_reg, aircraft_type, maintenance_type, description, start_time, end_time, status, affected_flights) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        logs
    )
    conn.commit()
    print(f"  {len(logs)} maintenance logs generated.")


def generate_crew(conn: sqlite3.Connection, flight_numbers: list):
    """Generate crew assignments for all flights."""
    assignments = []
    crew_counter = 2000

    # Create crew pool
    crew_pool = []
    for _ in range(100):
        crew_counter += 1
        name = f"{random.choice(TURKISH_FIRST_NAMES)} {random.choice(TURKISH_LAST_NAMES)}"
        crew_pool.append((f"CR-{crew_counter}", name))

    for fn in flight_numbers:
        cursor = conn.execute(
            "SELECT aircraft_type, crew_issues FROM flights WHERE flight_number = ?", (fn,)
        )
        row = cursor.fetchone()
        ac_type = row[0]
        crew_issues = row[1]

        # Determine crew size
        if ac_type in ("B777-300ER", "A350-900", "B787-9", "A330-300"):
            num_cabin = random.randint(6, 10)
        else:
            num_cabin = random.randint(2, 4)

        roles = ["captain", "first_officer", "cabin_chief"] + ["cabin_crew"] * num_cabin
        selected_crew = random.sample(crew_pool, min(len(roles), len(crew_pool)))

        for i, role in enumerate(roles):
            if i >= len(selected_crew):
                break
            crew_id, crew_name = selected_crew[i]

            if crew_issues and role in ("captain", "first_officer") and random.random() < 0.3:
                status = random.choice(["sick", "replaced"])
                replacement = random.choice([c for c in crew_pool if c[0] != crew_id])
                replacement_id = replacement[0]
            else:
                status = "assigned"
                replacement_id = None

            assignments.append((fn, crew_id, crew_name, role, status, replacement_id))

    conn.executemany(
        "INSERT INTO crew_assignments (flight_number, crew_member_id, crew_name, role, status, replacement_id) VALUES (?, ?, ?, ?, ?, ?)",
        assignments
    )
    conn.commit()
    print(f"  {len(assignments)} crew assignments generated.")


def seed():
    """Main seeding function."""
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("Existing database removed.")

    create_tables()
    print("Tables created.")

    conn = get_connection()
    conn.execute("PRAGMA foreign_keys = OFF")

    from datetime import date
    today = date.today()
    base_date = datetime(today.year, today.month, today.day) - timedelta(days=60)

    print("Generating data...")
    flight_numbers = generate_flights(conn, base_date)
    generate_complaints(conn, flight_numbers, base_date)
    generate_cancellations(conn, flight_numbers)
    generate_weather(conn, base_date)
    generate_maintenance(conn, flight_numbers, base_date)
    generate_crew(conn, flight_numbers)

    conn.close()
    print("Database seeded successfully!")


if __name__ == "__main__":
    seed()
