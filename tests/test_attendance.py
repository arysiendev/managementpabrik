import tempfile
import unittest
from pathlib import Path

import database as db


class AttendanceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_data_dir = db.DATA_DIR
        self.original_db_path = db.DB_PATH
        db.DATA_DIR = Path(self.temp_dir.name)
        db.DB_PATH = db.DATA_DIR / "test_silika.db"
        db.init_db()
        self.shift_id = db.create_shift("Reguler", "08:00", "17:00", 10)
        self.employee_id = db.add_employee(
            "KRY001", "Karyawan Uji", "Produksi", "Operator",
            join_date="2026-01-01", shift_id=self.shift_id,
        )

    def tearDown(self):
        db.DATA_DIR = self.original_data_dir
        db.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_lateness_is_calculated_after_grace_period(self):
        db.save_attendance(self.employee_id, "2026-12-02", "Hadir", "08:20", "17:00")
        row = db.attendance_report_rows("2026-12-02", "2026-12-02")[0]
        self.assertEqual(row["late_minutes"], 10)
        self.assertEqual(row["work_hours"], 8.67)

    def test_attendance_is_upserted_per_employee_and_date(self):
        db.save_attendance(self.employee_id, "2026-12-02", "Hadir", "08:10", "")
        db.save_attendance(self.employee_id, "2026-12-02", "Hadir", "08:05", "17:00")
        with db.session() as con:
            count = con.execute(
                "SELECT COUNT(*) FROM attendance_records WHERE employee_id=? AND attendance_date=?",
                (self.employee_id, "2026-12-02"),
            ).fetchone()[0]
        self.assertEqual(count, 1)
        row = db.attendance_report_rows("2026-12-02", "2026-12-02")[0]
        self.assertEqual(row["check_in"], "08:05")

    def test_leave_status_does_not_accept_clock_times(self):
        with self.assertRaises(ValueError):
            db.save_attendance(self.employee_id, "2026-12-02", "Izin", "08:00", "")

    def test_present_status_requires_check_in(self):
        with self.assertRaises(ValueError):
            db.save_attendance(self.employee_id, "2026-12-02", "Hadir", "", "")

    def test_overnight_shift_work_hours(self):
        night_shift = db.create_shift("Malam", "22:00", "06:00", 0)
        night_employee = db.add_employee(
            "KRY002", "Karyawan Malam", shift_id=night_shift,
        )
        db.save_attendance(night_employee, "2026-12-02", "Hadir", "22:00", "06:00")
        rows = db.attendance_report_rows("2026-12-02", "2026-12-02")
        night_row = next(row for row in rows if row["employee_code"] == "KRY002")
        self.assertEqual(night_row["work_hours"], 8.0)

    def test_duplicate_employee_code_is_rejected(self):
        with self.assertRaises(Exception):
            db.add_employee("KRY001", "Nama Duplikat")


if __name__ == "__main__":
    unittest.main()
