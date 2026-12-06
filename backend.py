import csv
import os
import sqlite3
from datetime import datetime
from zk import ZK

DB_NAME = "hospital_attendance.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS employees (
            emp_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            department TEXT DEFAULT 'عام',
            shift_start TEXT DEFAULT '08:00',
            shift_end TEXT DEFAULT '14:00'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            emp_id TEXT NOT NULL,
            leave_date TEXT NOT NULL,
            leave_type TEXT NOT NULL,
            notes TEXT DEFAULT ''
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            status TEXT DEFAULT '0',
            device_ip TEXT DEFAULT ''
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            ip_address TEXT NOT NULL UNIQUE,
            port INTEGER DEFAULT 4370,
            force_udp INTEGER DEFAULT 0
        )
    """)

    conn.commit()
    conn.close()


def add_or_update_device(name: str, ip_address: str, port: int = 4370, force_udp: bool = False):
    name = name.strip()
    ip_address = ip_address.strip()
    if not name or not ip_address:
        return False, "يرجى إدخال اسم الجهاز وعنوان IP"

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO devices (name, ip_address, port, force_udp)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(ip_address) DO UPDATE SET
            name = excluded.name,
            port = excluded.port,
            force_udp = excluded.force_udp
    """, (name, ip_address, int(port), 1 if force_udp else 0))
    conn.commit()
    conn.close()
    return True, f"تم حفظ الجهاز ({name} - {ip_address}) بنجاح"


def get_devices():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, ip_address, port, force_udp FROM devices ORDER BY id ASC")
    rows = cursor.fetchall()
    conn.close()
    return rows


def delete_device(device_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM devices WHERE id = ?", (device_id,))
    conn.commit()
    conn.close()


def add_or_update_employee(emp_id: str, full_name: str, department: str, shift_start: str, shift_end: str):
    emp_id = emp_id.strip()
    full_name = full_name.strip()
    if not emp_id or not full_name:
        return False, "يرجى إدخال رقم الموظف والاسم الكامل"

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO employees (emp_id, full_name, department, shift_start, shift_end)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(emp_id) DO UPDATE SET
            full_name = excluded.full_name,
            department = excluded.department,
            shift_start = excluded.shift_start,
            shift_end = excluded.shift_end
    """, (emp_id, full_name, department.strip() or "عام", shift_start.strip() or "08:00", shift_end.strip() or "14:00"))
    conn.commit()
    conn.close()
    return True, f"تم حفظ بيانات الموظف ({full_name}) بنجاح"


def get_employees(search_query: str = ""):
    conn = get_connection()
    cursor = conn.cursor()
    q = f"%{search_query.strip()}%"
    if search_query.strip():
        cursor.execute("""
            SELECT emp_id, full_name, department, shift_start, shift_end
            FROM employees
            WHERE emp_id LIKE ? OR full_name LIKE ? OR department LIKE ?
            ORDER BY full_name ASC
        """, (q, q, q))
    else:
        cursor.execute("""
            SELECT emp_id, full_name, department, shift_start, shift_end
            FROM employees
            ORDER BY full_name ASC
        """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def add_leave(emp_id: str, leave_date: str, leave_type: str, notes: str = ""):
    emp_id = emp_id.strip()
    leave_date = leave_date.strip()
    if not emp_id or not leave_date:
        return False, "يرجى إدخال رقم الموظف وتاريخ الإجازة (YYYY-MM-DD)"

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO leaves (emp_id, leave_date, leave_type, notes)
        VALUES (?, ?, ?, ?)
    """, (emp_id, leave_date, leave_type.strip() or "اعتيادية", notes.strip()))
    conn.commit()
    conn.close()
    return True, "تم تسجيل الإجازة بنجاح"


def get_leaves(search_query: str = ""):
    conn = get_connection()
    cursor = conn.cursor()
    if search_query.strip():
        q = f"%{search_query.strip()}%"
        cursor.execute("""
            SELECT l.id, l.emp_id, COALESCE(e.full_name, 'غير مسجل'), l.leave_date, l.leave_type, l.notes
            FROM leaves l
            LEFT JOIN employees e ON l.emp_id = e.emp_id
            WHERE l.emp_id LIKE ? OR COALESCE(e.full_name, '') LIKE ? OR l.leave_date LIKE ?
            ORDER BY l.leave_date DESC, l.id DESC
        """, (q, q, q))
    else:
        cursor.execute("""
            SELECT l.id, l.emp_id, COALESCE(e.full_name, 'غير مسجل'), l.leave_date, l.leave_type, l.notes
            FROM leaves l
            LEFT JOIN employees e ON l.emp_id = e.emp_id
            ORDER BY l.leave_date DESC, l.id DESC
        """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def delete_leave(leave_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM leaves WHERE id = ?", (leave_id,))
    conn.commit()
    conn.close()


def pull_attendance_from_device(ip_address: str, port: int = 4370, force_udp: bool = False):
    ip_address = ip_address.strip()
    if not ip_address:
        return False, "يرجى إدخال عنوان IP صحيح للجهاز"

    zk = ZK(ip_address, port=int(port), timeout=10, password=0, force_udp=force_udp, ommit_ping=False)
    conn = None
    try:
        conn = zk.connect()
        conn.disable_device()
        attendances = conn.get_attendance()

        db = get_connection()
        cursor = db.cursor()
        inserted = 0
        skipped = 0

        for att in attendances:
            uid = str(att.user_id).strip()
            ts = str(att.timestamp).strip()
            st = str(att.status).strip()

            cursor.execute(
                "SELECT 1 FROM logs WHERE user_id = ? AND timestamp = ? LIMIT 1",
                (uid, ts)
            )
            if cursor.fetchone():
                skipped += 1
                continue

            cursor.execute(
                "INSERT INTO logs (user_id, timestamp, status, device_ip) VALUES (?, ?, ?, ?)",
                (uid, ts, st, ip_address)
            )
            inserted += 1

        db.commit()
        db.close()
        conn.enable_device()
        return True, f"تمت إضافة {inserted} بصمة جديدة (تجاوز {skipped} مكررة)"
    except Exception as e:
        return False, f"تعذر الاتصال ({ip_address}): {str(e)}"
    finally:
        if conn:
            try:
                conn.disconnect()
            except Exception:
                pass


def pull_from_all_devices():
    devices = get_devices()
    if not devices:
        return False, "لا توجد أجهزة مضافة في القائمة بعد."

    ok_count = 0
    fail_count = 0
    details = []

    for _, name, ip_addr, port, force_udp in devices:
        success, msg = pull_attendance_from_device(ip_addr, port=int(port), force_udp=bool(force_udp))
        if success:
            ok_count += 1
        else:
            fail_count += 1
        details.append(f"• {name} ({ip_addr}): {msg}")

    summary_line = f"اكتمل سحب {ok_count} جهاز وفشل {fail_count} جهاز."
    return (ok_count > 0), summary_line + "\n" + "\n".join(details)


def get_attendance_records(search_query: str = "", date_filter: str = ""):
    conn = get_connection()
    cursor = conn.cursor()

    query = """
        SELECT
            l.id,
            l.user_id,
            COALESCE(e.full_name, 'غير مسجل'),
            COALESCE(e.department, '-'),
            l.timestamp,
            l.status,
            l.device_ip
        FROM logs l
        LEFT JOIN employees e ON l.user_id = e.emp_id
        WHERE 1=1
    """
    params = []

    if search_query.strip():
        q = f"%{search_query.strip()}%"
        query += " AND (l.user_id LIKE ? OR COALESCE(e.full_name, '') LIKE ? OR COALESCE(e.department, '') LIKE ?)"
        params.extend([q, q, q])

    if date_filter.strip():
        d = f"{date_filter.strip()}%"
        query += " AND l.timestamp LIKE ?"
        params.append(d)

    query += " ORDER BY l.timestamp DESC, l.id DESC LIMIT 200"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return rows


def build_daily_summary(target_date: str = ""):
    if not target_date.strip():
        target_date = datetime.now().strftime("%Y-%m-%d")
    target_date = target_date.strip()

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT emp_id, full_name, department, shift_start FROM employees ORDER BY full_name ASC")
    employees = cursor.fetchall()

    cursor.execute("SELECT DISTINCT emp_id, leave_type FROM leaves WHERE leave_date = ?", (target_date,))
    leave_map = {row[0]: row[1] for row in cursor.fetchall()}

    cursor.execute("""
        SELECT user_id, MIN(timestamp), MAX(timestamp), COUNT(*)
        FROM logs
        WHERE timestamp LIKE ?
        GROUP BY user_id
    """, (f"{target_date}%",))
    log_map = {row[0]: (row[1], row[2], row[3]) for row in cursor.fetchall()}

    conn.close()

    summary = []
    for emp_id, name, dept, shift_start in employees:
        if emp_id in log_map:
            first_ts, last_ts, punches = log_map[emp_id]
            status_label = "حاضر"
            late_minutes = 0
            try:
                actual_time = datetime.strptime(str(first_ts)[11:19], "%H:%M:%S").time()
                sched_parts = shift_start.split(":")
                sched_time = actual_time.replace(hour=int(sched_parts[0]), minute=int(sched_parts[1]), second=0)
                diff_sec = (
                    datetime.combine(datetime.today(), actual_time)
                    - datetime.combine(datetime.today(), sched_time)
                ).total_seconds()
                if diff_sec > 0:
                    late_minutes = int(diff_sec // 60)
                    status_label = f"متأخر ({late_minutes} د)"
            except Exception:
                pass

            summary.append({
                "emp_id": emp_id,
                "name": name,
                "dept": dept,
                "first_punch": str(first_ts)[11:19] if first_ts else "-",
                "last_punch": str(last_ts)[11:19] if last_ts else "-",
                "punches": punches,
                "status": status_label,
                "late_minutes": late_minutes,
            })
        elif emp_id in leave_map:
            summary.append({
                "emp_id": emp_id,
                "name": name,
                "dept": dept,
                "first_punch": "-",
                "last_punch": "-",
                "punches": 0,
                "status": f"إجازة ({leave_map[emp_id]})",
                "late_minutes": 0,
            })
        else:
            summary.append({
                "emp_id": emp_id,
                "name": name,
                "dept": dept,
                "first_punch": "-",
                "last_punch": "-",
                "punches": 0,
                "status": "غائب",
                "late_minutes": 0,
            })

    return target_date, summary


def export_summary_to_csv(target_date: str):
    date_str, rows = build_daily_summary(target_date)
    filename = f"attendance_report_{date_str}.csv"
    filepath = os.path.join(os.getcwd(), filename)

    with open(filepath, mode="w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["التاريخ", "رقم الموظف", "الاسم", "القسم", "أول بصمة", "آخر بصمة", "عدد الحركات", "الحالة", "دقائق التأخير"])
        for r in rows:
            writer.writerow([
                date_str,
                r["emp_id"],
                r["name"],
                r["dept"],
                r["first_punch"],
                r["last_punch"],
                r["punches"],
                r["status"],
                r["late_minutes"],
            ])

    return True, f"تم حفظ التقرير: {filename}"