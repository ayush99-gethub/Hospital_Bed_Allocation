
import mysql.connector
from mysql.connector import Error
from tkinter import messagebox


DB_CONFIG = {
    "host": "localhost",
    "user": "hospital_user",   # Change if needed
    "password": "999888",      # Change if needed
    "database": "hospital_db",
}

# -----------------------------
# Database Connection
# -----------------------------
def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        print("[OK] Connected to MySQL Database.")
        return conn
    except Error as e:
        messagebox.showerror("Database Error", f"Could not connect to MySQL: {e}")
        return None


# -----------------------------
# Initialize & Load Data
# -----------------------------
def init_db(wards, patients, patient_names):
    """Load ward and patient data from MySQL into memory"""
    conn = get_db_connection()
    if not conn:
        return
    try:
        cur = conn.cursor()

        # Ensure tables exist
        cur.execute("""
        CREATE TABLE IF NOT EXISTS wards (
            ward_name VARCHAR(100) PRIMARY KEY,
            capacity INT NOT NULL,
            occupied INT NOT NULL DEFAULT 0
        );
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(255) NOT NULL,
            name_key VARCHAR(255) NOT NULL,
            ward_name VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (ward_name) REFERENCES wards(ward_name) ON DELETE SET NULL
        );
        """)

        # Insert defaults if table empty
        cur.execute("SELECT COUNT(*) FROM wards;")
        (count,) = cur.fetchone()
        if count == 0:
            defaults = [
                ("ICU", 5, 2),
                ("General Ward", 10, 4),
                ("Emergency", 6, 3),
                ("Maternity", 6, 1),
            ]
            cur.executemany("INSERT INTO wards VALUES (%s,%s,%s)", defaults)
            conn.commit()
            print("[INFO] Default ward data inserted.")

        # Load wards
        cur.execute("SELECT ward_name, capacity, occupied FROM wards;")
        for ward_name, capacity, occupied in cur.fetchall():
            wards[ward_name] = {"capacity": capacity, "occupied": occupied}

        # Load patients
        cur.execute("SELECT id, name, name_key, ward_name FROM patients ORDER BY name_key;")
        for pid, name, name_key, ward_name in cur.fetchall():
            patients.append({"id": pid, "name": name, "ward": ward_name})
            patient_names.append(name_key)

        print("[OK] Loaded data from MySQL successfully.")
    except Error as e:
        messagebox.showerror("DB Init Error", str(e))
    finally:
        cur.close()
        conn.close()


# -----------------------------
# Add & Remove Patients
# -----------------------------
def add_patient_to_db(name, name_key, ward_name):
    conn = get_db_connection()
    if not conn:
        return None
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO patients (name, name_key, ward_name) VALUES (%s,%s,%s)", (name, name_key, ward_name))
        cur.execute("UPDATE wards SET occupied = occupied + 1 WHERE ward_name = %s", (ward_name,))
        conn.commit()
        print(f"[DB] Added patient {name} to {ward_name}")
    except Error as e:
        messagebox.showerror("DB Insert Error", str(e))
    finally:
        cur.close()
        conn.close()


def discharge_patient_from_db(name_key):
    conn = get_db_connection()
    if not conn:
        return
    try:
        cur = conn.cursor()
        cur.execute("SELECT ward_name FROM patients WHERE name_key = %s", (name_key,))
        result = cur.fetchone()
        if result:
            ward = result[0]
            cur.execute("DELETE FROM patients WHERE name_key = %s", (name_key,))
            cur.execute("UPDATE wards SET occupied = occupied - 1 WHERE ward_name = %s", (ward,))
            conn.commit()
            print(f"[DB] Discharged {name_key} from {ward}")
    except Error as e:
        messagebox.showerror("DB Delete Error", str(e))
    finally:
        cur.close()
        conn.close()
