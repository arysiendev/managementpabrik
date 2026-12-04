from __future__ import annotations

import csv
import shutil
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
from pathlib import Path

import database as db


def today():
    return date.today().isoformat()


def num(value, label="Angka"):
    try:
        return float(str(value).replace(",", "").strip() or 0)
    except ValueError:
        raise ValueError(f"{label} harus berupa angka.")


def money(value):
    return "Rp " + f"{float(value or 0):,.0f}".replace(",", ".")


def tons(value):
    return f"{float(value or 0):,.3f}".replace(",", "X").replace(".", ",").replace("X", ".")


class SilikaApp(tk.Tk):
    def __init__(self):
        super().__init__()
        db.init_db()
        self.title("Silika Plant Manager")
        self.geometry("1280x820")
        self.minsize(1080, 680)
        self.configure(bg="#f3f5f8")
        self._setup_style()
        self._build_shell()
        self.refresh_all()

    def _setup_style(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("TFrame", background="#f3f5f8")
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("TLabel", background="#f3f5f8", foreground="#172033", font=("Segoe UI", 9))
        style.configure("Title.TLabel", font=("Segoe UI", 19, "bold"), foreground="#172033")
        style.configure("Sub.TLabel", font=("Segoe UI", 9), foreground="#667085")
        style.configure("CardTitle.TLabel", background="#ffffff", foreground="#667085", font=("Segoe UI", 9))
        style.configure("CardValue.TLabel", background="#ffffff", foreground="#172033", font=("Segoe UI", 18, "bold"))
        style.configure("TButton", font=("Segoe UI", 9), padding=(10, 6))
        style.configure("Primary.TButton", background="#1f5eff", foreground="#ffffff")
        style.map("Primary.TButton", background=[("active", "#174bd0")], foreground=[("active", "#ffffff")])
        style.configure("Treeview", rowheight=27, font=("Segoe UI", 9), background="#ffffff", fieldbackground="#ffffff")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e9edf4")
        style.configure("TNotebook", background="#f3f5f8", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(12, 8), font=("Segoe UI", 9, "bold"))

    def _build_shell(self):
        header = ttk.Frame(self, padding=(18, 14, 18, 8))
        header.pack(fill="x")
        left = ttk.Frame(header)
        left.pack(side="left", fill="x", expand=True)
        ttk.Label(left, text="Silika Plant Manager", style="Title.TLabel").pack(anchor="w")
        ttk.Label(left, text="Sistem manajemen operasional pabrik grading pasir silika", style="Sub.TLabel").pack(anchor="w", pady=(2, 0))
        actions = ttk.Frame(header)
        actions.pack(side="right")
        ttk.Button(actions, text="Backup Database", command=self.backup_db).pack(side="left", padx=4)
        ttk.Button(actions, text="Restore Database", command=self.restore_db).pack(side="left", padx=4)

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(4, 8))
        self.pages = {}
        for key, title in [
            ("dashboard", "Dashboard"), ("attendance", "Absensi"), ("master", "Master Data"), ("purchase", "Pembelian"),
            ("production", "Produksi"), ("qc", "Quality Control"), ("stock", "Stok"),
            ("sales", "Penjualan"), ("expenses", "Pengeluaran"), ("maintenance", "Maintenance"),
            ("reports", "Laporan"),
        ]:
            frame = ttk.Frame(self.notebook, padding=12)
            self.notebook.add(frame, text=title)
            self.pages[key] = frame

        self._build_dashboard()
        self._build_attendance()
        self._build_master()
        self._build_purchase()
        self._build_production()
        self._build_qc()
        self._build_stock()
        self._build_sales()
        self._build_expenses()
        self._build_maintenance()
        self._build_reports()
        footer = ttk.Frame(self, padding=(18, 0, 18, 10))
        footer.pack(fill="x")
        self.status_var = tk.StringVar(value=f"Database lokal: {db.DB_PATH}")
        ttk.Label(footer, textvariable=self.status_var, style="Sub.TLabel").pack(anchor="w")

    def _page_title(self, parent, title, subtitle=""):
        ttk.Label(parent, text=title, style="Title.TLabel").pack(anchor="w")
        if subtitle:
            ttk.Label(parent, text=subtitle, style="Sub.TLabel").pack(anchor="w", pady=(2, 10))
        else:
            ttk.Frame(parent, height=8).pack()

    def _entry(self, parent, label, var=None, width=18):
        wrap = ttk.Frame(parent)
        ttk.Label(wrap, text=label).pack(anchor="w", pady=(0, 3))
        ent = ttk.Entry(wrap, textvariable=var, width=width)
        ent.pack(fill="x")
        return wrap, ent

    def _combo(self, parent, label, var, values=(), width=24):
        wrap = ttk.Frame(parent)
        ttk.Label(wrap, text=label).pack(anchor="w", pady=(0, 3))
        combo = ttk.Combobox(wrap, textvariable=var, values=list(values), width=width, state="readonly")
        combo.pack(fill="x")
        return wrap, combo

    def _text(self, parent, label, height=3, width=40):
        wrap = ttk.Frame(parent)
        ttk.Label(wrap, text=label).pack(anchor="w", pady=(0, 3))
        txt = tk.Text(wrap, height=height, width=width, font=("Segoe UI", 9), relief="solid", bd=1)
        txt.pack(fill="x")
        return wrap, txt

    def _tree(self, parent, columns, headings, height=10):
        holder = ttk.Frame(parent)
        holder.pack(fill="both", expand=True, pady=(10, 0))
        tree = ttk.Treeview(holder, columns=columns, show="headings", height=height)
        for col, heading, width in zip(columns, headings, [140] * len(columns)):
            tree.heading(col, text=heading)
            tree.column(col, width=width, anchor="w")
        yscroll = ttk.Scrollbar(holder, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=yscroll.set)
        tree.pack(side="left", fill="both", expand=True)
        yscroll.pack(side="right", fill="y")
        return tree

    def backup_db(self):
        target = filedialog.asksaveasfilename(defaultextension=".db", filetypes=[("SQLite database", "*.db")], initialfile=f"silika_backup_{today()}.db")
        if not target:
            return
        try:
            with db.session() as con:
                dest = sqlite3.connect(target)
                con.backup(dest)
                dest.close()
            messagebox.showinfo("Backup", "Backup database berhasil disimpan.")
        except Exception as exc:
            messagebox.showerror("Backup gagal", str(exc))

    def restore_db(self):
        source = filedialog.askopenfilename(filetypes=[("SQLite database", "*.db"), ("All files", "*.*")])
        if not source:
            return
        if not messagebox.askyesno("Konfirmasi restore", "Restore akan mengganti database aktif. Pastikan Anda sudah membuat backup. Lanjutkan?"):
            return
        try:
            test = sqlite3.connect(source)
            integrity = test.execute("PRAGMA integrity_check").fetchone()[0]
            test.close()
            if integrity != "ok":
                raise ValueError("File database tidak lolos pemeriksaan integritas.")
            db.DATA_DIR.mkdir(parents=True, exist_ok=True)
            # Remove stale SQLite sidecar files before replacing the database.
            Path(str(db.DB_PATH) + "-wal").unlink(missing_ok=True)
            Path(str(db.DB_PATH) + "-shm").unlink(missing_ok=True)
            shutil.copy2(source, db.DB_PATH)
            # Apply CREATE TABLE IF NOT EXISTS upgrades for backups from older versions.
            db.init_db()
            self.refresh_all()
            messagebox.showinfo("Restore", "Database berhasil dipulihkan.")
        except Exception as exc:
            messagebox.showerror("Restore gagal", str(exc))

    def refresh_all(self):
        self.refresh_dashboard()
        self.refresh_master()
        self.refresh_purchase()
        self.refresh_production()
        self.refresh_qc()
        self.refresh_stock()
        self.refresh_sales()
        self.refresh_expenses()
        self.refresh_maintenance()
        self.refresh_report_preview()
        self.refresh_combos()
        self.refresh_attendance()

    def refresh_combos(self):
        with db.session() as con:
            suppliers = con.execute("SELECT id,name FROM suppliers ORDER BY name").fetchall()
            customers = con.execute("SELECT id,name FROM customers ORDER BY name").fetchall()
            products = con.execute("SELECT id,code,name FROM products WHERE active=1 ORDER BY code").fetchall()
            invoices = con.execute(
                """SELECT s.id,s.invoice_no,s.total-COALESCE(p.paid,0) AS balance
                   FROM sales s
                   LEFT JOIN (SELECT sale_id,SUM(amount) AS paid FROM sale_payments GROUP BY sale_id) p
                     ON p.sale_id=s.id
                   WHERE s.total-COALESCE(p.paid,0)>0.000001
                   ORDER BY s.id DESC"""
            ).fetchall()
        self.supplier_map = {f"{r['id']} | {r['name']}": r['id'] for r in suppliers}
        self.customer_map = {f"{r['id']} | {r['name']}": r['id'] for r in customers}
        self.product_map = {f"{r['code']} | {r['name']}": r['id'] for r in products}
        values = list(self.product_map.keys())
        if hasattr(self, "purchase_supplier_combo"):
            self.purchase_supplier_combo["values"] = list(self.supplier_map.keys())
        if hasattr(self, "sale_customer_combo"):
            self.sale_customer_combo["values"] = list(self.customer_map.keys())
        if hasattr(self, "sale_product_combo"):
            self.sale_product_combo["values"] = values
        if hasattr(self, "prod_product_combos"):
            for combo in self.prod_product_combos:
                combo["values"] = values
        self.sale_invoice_map = {
            f"{r['invoice_no']} | Sisa {money(r['balance'])}": r["id"] for r in invoices
        }
        if hasattr(self, "payment_invoice_combo"):
            self.payment_invoice_combo["values"] = list(self.sale_invoice_map.keys())

    # Attendance
    def _build_attendance(self):
        p = self.pages["attendance"]
        self._page_title(p, "Absensi Karyawan", "Pencatatan manual oleh admin/operator, pengaturan shift, dan rekap keterlambatan.")
        self.attendance_notebook = ttk.Notebook(p)
        self.attendance_notebook.pack(fill="both", expand=True)

        daily = ttk.Frame(self.attendance_notebook, padding=8)
        employees = ttk.Frame(self.attendance_notebook, padding=8)
        shifts = ttk.Frame(self.attendance_notebook, padding=8)
        self.attendance_notebook.add(daily, text="Catat & Rekap")
        self.attendance_notebook.add(employees, text="Data Karyawan")
        self.attendance_notebook.add(shifts, text="Shift Kerja")

        self.attendance_vars = {k: tk.StringVar() for k in ("date", "employee", "status", "check_in", "check_out", "notes")}
        self.attendance_vars["date"].set(today())
        self.attendance_vars["status"].set("Hadir")
        self.attendance_shift_map = {}
        self.attendance_employee_map = {}

        form = ttk.LabelFrame(daily, text="Input absensi harian", padding=10)
        form.pack(fill="x")
        fields = [
            ("Tanggal (YYYY-MM-DD)", "date"),
            ("Karyawan", "employee"),
            ("Status", "status"),
            ("Jam masuk (HH:MM)", "check_in"),
            ("Jam pulang (HH:MM)", "check_out"),
        ]
        for i, (label, key) in enumerate(fields):
            if key == "employee":
                wrap, self.attendance_employee_combo = self._combo(form, label, self.attendance_vars[key], [], 25)
            elif key == "status":
                wrap, _ = self._combo(form, label, self.attendance_vars[key], ["Hadir", "Izin", "Sakit", "Cuti", "Alpa"], 16)
            else:
                wrap, _ = self._entry(form, label, self.attendance_vars[key], 20)
            wrap.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
        notes_wrap, _ = self._entry(form, "Catatan", self.attendance_vars["notes"], 70)
        notes_wrap.grid(row=1, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        ttk.Button(form, text="Simpan Absensi", style="Primary.TButton", command=self.save_attendance).grid(row=1, column=4, padx=5, pady=5, sticky="e")

        filters = ttk.Frame(daily)
        filters.pack(fill="x", pady=(12, 4))
        self.attendance_filter_vars = {
            "start": tk.StringVar(value=date.today().replace(day=1).isoformat()),
            "end": tk.StringVar(value=today()),
        }
        wrap, _ = self._entry(filters, "Dari tanggal", self.attendance_filter_vars["start"], 14)
        wrap.pack(side="left", padx=4)
        wrap, _ = self._entry(filters, "Sampai tanggal", self.attendance_filter_vars["end"], 14)
        wrap.pack(side="left", padx=4)
        ttk.Button(filters, text="Tampilkan Rekap", command=self.refresh_attendance_report).pack(side="left", padx=5, pady=(16, 0))
        ttk.Button(filters, text="Ekspor CSV", command=self.export_attendance).pack(side="left", padx=5, pady=(16, 0))
        self.attendance_tree = self._tree(
            daily,
            ("date", "code", "name", "department", "shift", "check_in", "check_out", "late", "hours", "status"),
            ("Tanggal", "NIK", "Nama", "Departemen", "Shift", "Masuk", "Pulang", "Terlambat", "Jam kerja", "Status"),
            14,
        )

        self.employee_vars = {k: tk.StringVar() for k in ("code", "name", "department", "position", "phone", "join_date", "shift")}
        self.employee_vars["join_date"].set(today())
        employee_form = ttk.LabelFrame(employees, text="Tambah karyawan", padding=10)
        employee_form.pack(fill="x")
        employee_fields = [
            ("NIK / kode", "code"), ("Nama lengkap", "name"), ("Departemen", "department"),
            ("Jabatan", "position"), ("Telepon", "phone"), ("Tanggal masuk", "join_date"),
        ]
        for i, (label, key) in enumerate(employee_fields):
            wrap, _ = self._entry(employee_form, label, self.employee_vars[key], 20)
            wrap.grid(row=0, column=i, padx=4, pady=4, sticky="ew")
        wrap, self.employee_shift_combo = self._combo(employee_form, "Shift default", self.employee_vars["shift"], [], 22)
        wrap.grid(row=1, column=0, padx=4, pady=4, sticky="ew")
        ttk.Button(employee_form, text="Tambah Karyawan", command=self.add_employee).grid(row=1, column=1, padx=4, pady=4, sticky="w")
        ttk.Button(employee_form, text="Aktifkan / Nonaktifkan Terpilih", command=self.toggle_selected_employee).grid(row=1, column=2, padx=4, pady=4, sticky="w")
        self.employee_tree = self._tree(
            employees,
            ("id", "code", "name", "department", "position", "shift", "status"),
            ("ID", "NIK", "Nama", "Departemen", "Jabatan", "Shift", "Status"),
            16,
        )

        self.shift_vars = {k: tk.StringVar() for k in ("name", "start", "end", "grace")}
        self.shift_vars["grace"].set("0")
        shift_form = ttk.LabelFrame(shifts, text="Tambah shift kerja", padding=10)
        shift_form.pack(fill="x")
        for i, (label, key) in enumerate([
            ("Nama shift", "name"), ("Jam masuk (HH:MM)", "start"),
            ("Jam pulang (HH:MM)", "end"), ("Toleransi terlambat (menit)", "grace"),
        ]):
            wrap, _ = self._entry(shift_form, label, self.shift_vars[key], 22)
            wrap.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
        ttk.Button(shift_form, text="Tambah Shift", command=self.add_shift).grid(row=0, column=4, padx=5, pady=5)
        self.shift_tree = self._tree(
            shifts,
            ("id", "name", "start", "end", "grace", "status"),
            ("ID", "Nama shift", "Jam masuk", "Jam pulang", "Toleransi (menit)", "Status"),
            16,
        )

    def add_shift(self):
        try:
            v = self.shift_vars
            db.create_shift(v["name"].get(), v["start"].get(), v["end"].get(), num(v["grace"].get() or 0, "Toleransi"))
            for key in v:
                v[key].set("0" if key == "grace" else "")
            self.refresh_all()
            messagebox.showinfo("Shift kerja", "Shift berhasil ditambahkan.")
        except Exception as exc:
            messagebox.showerror("Gagal menyimpan shift", str(exc))

    def add_employee(self):
        try:
            v = self.employee_vars
            shift_id = self.attendance_shift_map.get(v["shift"].get())
            db.add_employee(
                v["code"].get(), v["name"].get(), v["department"].get(),
                v["position"].get(), v["phone"].get(), v["join_date"].get(), shift_id,
            )
            for key in v:
                v[key].set(today() if key == "join_date" else "")
            self.refresh_all()
            messagebox.showinfo("Karyawan", "Data karyawan berhasil ditambahkan.")
        except Exception as exc:
            messagebox.showerror("Gagal menyimpan karyawan", str(exc))

    def toggle_selected_employee(self):
        selected = self.employee_tree.selection()
        if not selected:
            messagebox.showwarning("Pilih karyawan", "Pilih satu karyawan pada tabel terlebih dahulu.")
            return
        values = self.employee_tree.item(selected[0], "values")
        employee_id = int(values[0])
        currently_active = values[6] == "Aktif"
        action = "menonaktifkan" if currently_active else "mengaktifkan"
        if not messagebox.askyesno("Konfirmasi", f"Yakin ingin {action} karyawan {values[2]}?"):
            return
        try:
            db.set_employee_active(employee_id, not currently_active)
            self.refresh_all()
        except Exception as exc:
            messagebox.showerror("Gagal mengubah status", str(exc))

    def save_attendance(self):
        try:
            v = self.attendance_vars
            employee_id = self.attendance_employee_map.get(v["employee"].get())
            if not employee_id:
                raise ValueError("Pilih karyawan aktif terlebih dahulu.")
            status = v["status"].get()
            check_in = v["check_in"].get().strip() if status == "Hadir" else ""
            check_out = v["check_out"].get().strip() if status == "Hadir" else ""
            db.save_attendance(employee_id, v["date"].get(), status, check_in, check_out, v["notes"].get())
            v["check_in"].set("")
            v["check_out"].set("")
            v["notes"].set("")
            self.refresh_all()
            messagebox.showinfo("Absensi", "Catatan absensi berhasil disimpan.")
        except Exception as exc:
            messagebox.showerror("Gagal menyimpan absensi", str(exc))

    def refresh_attendance(self):
        if not hasattr(self, "attendance_tree"):
            return
        with db.session() as con:
            shifts = con.execute("SELECT id,name,start_time,end_time,grace_minutes,active FROM shifts ORDER BY name").fetchall()
            employees = con.execute(
                """SELECT e.id,e.employee_code,e.name,e.department,e.position,e.active,
                          COALESCE(s.name,'-') AS shift_name
                   FROM employees e LEFT JOIN shifts s ON s.id=e.shift_id
                   ORDER BY e.employee_code"""
            ).fetchall()
        self.attendance_shift_map = {
            f"{r['name']} | {r['start_time']}-{r['end_time']}": r["id"]
            for r in shifts if r["active"]
        }
        self.attendance_employee_map = {
            f"{r['employee_code']} | {r['name']}": r["id"]
            for r in employees if r["active"]
        }
        self.attendance_employee_combo["values"] = list(self.attendance_employee_map.keys())
        self.employee_shift_combo["values"] = [""] + list(self.attendance_shift_map.keys())

        self._fill_tree(
            self.employee_tree,
            [(r["id"], r["employee_code"], r["name"], r["department"], r["position"],
              r["shift_name"], "Aktif" if r["active"] else "Nonaktif") for r in employees],
        )
        self._fill_tree(
            self.shift_tree,
            [(r["id"], r["name"], r["start_time"], r["end_time"], r["grace_minutes"],
              "Aktif" if r["active"] else "Nonaktif") for r in shifts],
        )
        self.refresh_attendance_report()

    def refresh_attendance_report(self):
        if not hasattr(self, "attendance_tree"):
            return
        try:
            start = self.attendance_filter_vars["start"].get()
            end = self.attendance_filter_vars["end"].get()
            rows = db.attendance_report_rows(start, end)
            data = []
            for row in rows:
                late = "-" if row["late_minutes"] is None else f"{row['late_minutes']} menit"
                hours = "-" if row["work_hours"] is None else f"{row['work_hours']:.2f}"
                data.append((
                    row["date"], row["employee_code"], row["name"], row["department"],
                    row["shift"], row["check_in"] or "-", row["check_out"] or "-",
                    late, hours, row["status"],
                ))
            self._fill_tree(self.attendance_tree, data)
        except Exception as exc:
            messagebox.showerror("Gagal menampilkan rekap absensi", str(exc))

    def export_attendance(self):
        try:
            start = self.attendance_filter_vars["start"].get()
            end = self.attendance_filter_vars["end"].get()
            rows = db.attendance_report_rows(start, end)
            path = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV", "*.csv")],
                initialfile=f"rekap_absensi_{start}_{end}.csv",
            )
            if not path:
                return
            headers = ("Tanggal", "NIK", "Nama", "Departemen", "Shift", "Masuk", "Pulang",
                       "Terlambat (menit)", "Jam kerja", "Status", "Catatan")
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(headers)
                for row in rows:
                    writer.writerow((
                        row["date"], row["employee_code"], row["name"], row["department"],
                        row["shift"], row["check_in"], row["check_out"], row["late_minutes"],
                        row["work_hours"], row["status"], row["notes"],
                    ))
            messagebox.showinfo("Ekspor absensi", "Rekap absensi berhasil diekspor.")
        except Exception as exc:
            messagebox.showerror("Ekspor absensi gagal", str(exc))

    # Dashboard
    def _build_dashboard(self):
        p = self.pages["dashboard"]
        self._page_title(p, "Dashboard Operasional", "Ringkasan kondisi pabrik pada bulan berjalan.")
        self.dashboard_cards = ttk.Frame(p)
        self.dashboard_cards.pack(fill="x")
        self.card_vars = {}
        cards = [("production", "Produksi bulan ini", "0 ton"), ("raw", "Stok bahan baku", "0 ton"), ("finished", "Produk lolos QC", "0 ton"), ("sales", "Penjualan bulan ini", "Rp 0"), ("receivable", "Piutang berjalan", "Rp 0"), ("expenses", "Pengeluaran bulan ini", "Rp 0"), ("attendance", "Hadir hari ini", "0 karyawan")]
        for i, (key, label, default) in enumerate(cards):
            card = ttk.Frame(self.dashboard_cards, style="Card.TFrame", padding=12)
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=5, pady=5)
            ttk.Label(card, text=label, style="CardTitle.TLabel").pack(anchor="w")
            var = tk.StringVar(value=default)
            ttk.Label(card, textvariable=var, style="CardValue.TLabel").pack(anchor="w", pady=(8, 0))
            self.card_vars[key] = var
        for i in range(3):
            self.dashboard_cards.columnconfigure(i, weight=1)
        ttk.Label(p, text="Aktivitas terakhir", style="Title.TLabel").pack(anchor="w", pady=(18, 0))
        self.dashboard_tree = self._tree(p, ("date", "type", "reference", "description", "amount"), ("Tanggal", "Jenis", "Referensi", "Keterangan", "Nilai"), 12)

    def refresh_dashboard(self):
        if not hasattr(self, "card_vars"):
            return
        with db.session() as con:
            month = date.today().strftime("%Y-%m")
            prod = con.execute("SELECT COALESCE(SUM(raw_qty),0) FROM production_batches WHERE substr(production_date,1,7)=?", (month,)).fetchone()[0]
            raw = db.raw_balance(con)[0]
            finished = con.execute("SELECT COALESCE(SUM(qty_in-qty_out),0) FROM inventory_movements WHERE item_type='FG' AND qc_status='Passed'").fetchone()[0]
            sales = con.execute("SELECT COALESCE(SUM(total),0) FROM sales WHERE substr(sale_date,1,7)=?", (month,)).fetchone()[0]
            receivable = con.execute("SELECT COALESCE(SUM(s.total-COALESCE(p.paid,0)),0) FROM sales s LEFT JOIN (SELECT sale_id,SUM(amount) paid FROM sale_payments GROUP BY sale_id) p ON p.sale_id=s.id").fetchone()[0]
            expenses = con.execute("SELECT COALESCE(SUM(amount),0) FROM expenses WHERE substr(expense_date,1,7)=?", (month,)).fetchone()[0]
            self.card_vars["production"].set(f"{tons(prod)} ton")
            self.card_vars["raw"].set(f"{tons(raw)} ton")
            self.card_vars["finished"].set(f"{tons(finished)} ton")
            self.card_vars["sales"].set(money(sales))
            self.card_vars["receivable"].set(money(receivable))
            self.card_vars["expenses"].set(money(expenses))
            present_today = con.execute(
                "SELECT COUNT(*) FROM attendance_records WHERE attendance_date=? AND status='Hadir'",
                (date.today().isoformat(),),
            ).fetchone()[0]
            self.card_vars["attendance"].set(f"{present_today} karyawan")

            activities = con.execute(
                """SELECT event_date,event_type,reference,description,amount FROM (
                       SELECT purchase_date AS event_date,'Pembelian' AS event_type,purchase_no AS reference,
                              'Penerimaan bahan baku' AS description,total_cost AS amount FROM purchases
                       UNION ALL
                       SELECT production_date,'Produksi',batch_no,'Batch produksi',total_cost FROM production_batches
                       UNION ALL
                       SELECT sale_date,'Penjualan',invoice_no,'Invoice penjualan',total FROM sales
                       UNION ALL
                       SELECT expense_date,'Pengeluaran',CAST(id AS TEXT),category,amount FROM expenses
                       UNION ALL
                       SELECT maintenance_date,'Maintenance',CAST(id AS TEXT),asset || ': ' || activity,cost FROM maintenance_logs
                   ) ORDER BY event_date DESC LIMIT 12"""
            ).fetchall()
            self._fill_tree(
                self.dashboard_tree,
                [(r[0], r[1], r[2], r[3], money(r[4])) for r in activities],
            )

    # Master data
    def _build_master(self):
        p = self.pages["master"]
        self._page_title(p, "Master Data", "Kelola supplier, pelanggan, dan produk/grade pasir silika.")
        self.master_tabs = ttk.Notebook(p)
        self.master_tabs.pack(fill="both", expand=True)
        self.master_trees = {}
        for key, title, cols, heads in [("suppliers", "Supplier", ("id", "name", "phone", "address"), ("ID", "Nama", "Telepon", "Alamat")), ("customers", "Pelanggan", ("id", "name", "phone", "address"), ("ID", "Nama", "Telepon", "Alamat")), ("products", "Produk / Grade", ("id", "code", "name", "mesh", "min_stock"), ("ID", "Kode", "Nama", "Mesh", "Stok minimum"))]:
            tab = ttk.Frame(self.master_tabs, padding=8)
            self.master_tabs.add(tab, text=title)
            form = ttk.Frame(tab)
            form.pack(fill="x")
            vars_ = {name: tk.StringVar() for name in cols[1:]}
            for j, field in enumerate(cols[1:]):
                wrap, ent = self._entry(form, heads[j + 1], vars_[field], 22)
                wrap.grid(row=0, column=j, padx=4, pady=4, sticky="ew")
            ttk.Button(form, text="Tambah", command=lambda k=key, v=vars_: self.add_master(k, v)).grid(row=0, column=len(vars_), padx=5)
            self.master_trees[key] = self._tree(tab, cols, heads, 14)

    def add_master(self, table, vars_):
        try:
            values = {k: v.get().strip() for k, v in vars_.items()}
            if not values.get("name"):
                raise ValueError("Nama wajib diisi.")
            with db.session() as con:
                if table == "suppliers":
                    con.execute("INSERT INTO suppliers(name,phone,address) VALUES(?,?,?)", (values["name"], values.get("phone", ""), values.get("address", "")))
                elif table == "customers":
                    con.execute("INSERT INTO customers(name,phone,address) VALUES(?,?,?)", (values["name"], values.get("phone", ""), values.get("address", "")))
                else:
                    con.execute("INSERT INTO products(code,name,mesh,min_stock) VALUES(?,?,?,?)", (values["code"], values["name"], values.get("mesh", ""), num(values.get("min_stock", 0), "Stok minimum")))
            for v in vars_.values():
                v.set("")
            self.refresh_all()
        except Exception as exc:
            messagebox.showerror("Gagal menyimpan", str(exc))

    def refresh_master(self):
        if not hasattr(self, "master_trees"):
            return
        with db.session() as con:
            for table, tree in self.master_trees.items():
                for item in tree.get_children(): tree.delete(item)
                rows = con.execute(f"SELECT * FROM {table} ORDER BY id DESC").fetchall()
                for row in rows:
                    if table == "suppliers" or table == "customers": vals = (row["id"], row["name"], row["phone"], row["address"])
                    else: vals = (row["id"], row["code"], row["name"], row["mesh"], tons(row["min_stock"]))
                    tree.insert("", "end", values=vals)

    # Purchase
    def _build_purchase(self):
        p = self.pages["purchase"]
        self._page_title(p, "Pembelian Bahan Baku", "Catat penerimaan pasir silika, harga, dan ongkos angkut.")
        form = ttk.Frame(p); form.pack(fill="x")
        self.purchase_vars = {k: tk.StringVar() for k in ("date", "supplier", "vehicle", "net_ton", "price", "freight", "notes")}
        self.purchase_vars["date"].set(today())
        fields = [("Tanggal", "date"), ("Supplier", "supplier"), ("Kendaraan", "vehicle"), ("Berat bersih (ton)", "net_ton"), ("Harga/ton", "price"), ("Angkut/ton", "freight")]
        for i, (label, key) in enumerate(fields):
            if key == "supplier": wrap, self.purchase_supplier_combo = self._combo(form, label, self.purchase_vars[key], self.supplier_map if hasattr(self, "supplier_map") else [])
            else: wrap, _ = self._entry(form, label, self.purchase_vars[key], 18)
            wrap.grid(row=i // 3, column=i % 3, padx=5, pady=5, sticky="ew")
        ttk.Button(form, text="Simpan Pembelian", style="Primary.TButton", command=self.save_purchase).grid(row=2, column=0, padx=5, pady=8, sticky="w")
        self.purchase_tree = self._tree(p, ("no", "date", "supplier", "qty", "cost"), ("Nomor", "Tanggal", "Supplier", "Tonase", "Total biaya"), 14)

    def save_purchase(self):
        try:
            v = self.purchase_vars
            supplier = self.supplier_map.get(v["supplier"].get())
            if not supplier: raise ValueError("Pilih supplier terlebih dahulu.")
            qty, price, freight = num(v["net_ton"].get(), "Tonase"), num(v["price"].get(), "Harga"), num(v["freight"].get(), "Ongkos")
            if qty <= 0 or price < 0 or freight < 0: raise ValueError("Tonase harus positif dan biaya tidak boleh negatif.")
            db.create_purchase(v["date"].get() or today(), supplier, v["vehicle"].get(), qty, price, freight, v["notes"].get() if "notes" in v else "")
            self.refresh_all(); messagebox.showinfo("Pembelian", "Pembelian berhasil dicatat.")
        except Exception as exc: messagebox.showerror("Gagal menyimpan", str(exc))

    def refresh_purchase(self):
        if not hasattr(self, "purchase_tree"): return
        with db.session() as con:
            rows = con.execute("SELECT p.purchase_no,p.purchase_date,s.name,p.net_ton,p.total_cost FROM purchases p JOIN suppliers s ON s.id=p.supplier_id ORDER BY p.id DESC").fetchall()
        self._fill_tree(self.purchase_tree, [(r[0], r[1], r[2], tons(r[3]), money(r[4])) for r in rows])

    def _fill_tree(self, tree, rows):
        for item in tree.get_children(): tree.delete(item)
        for row in rows: tree.insert("", "end", values=row)

    # Production
    def _build_production(self):
        p = self.pages["production"]
        self._page_title(p, "Produksi per Batch", "Catat bahan baku yang diproses dan hasil per grade.")
        form = ttk.Frame(p); form.pack(fill="x")
        self.production_vars = {k: tk.StringVar() for k in ("date", "raw_qty", "electricity", "labor", "other", "notes")}
        self.production_vars["date"].set(today())
        for i, (label, key) in enumerate([("Tanggal", "date"), ("Bahan baku diproses (ton)", "raw_qty"), ("Listrik (Rp)", "electricity"), ("Tenaga kerja (Rp)", "labor"), ("Biaya lain (Rp)", "other")]):
            wrap, _ = self._entry(form, label, self.production_vars[key], 18); wrap.grid(row=0, column=i, padx=5, pady=5)
        ttk.Label(form, text="Hasil grade / tonase (status QC otomatis Pending)").grid(row=1, column=0, sticky="w", padx=5, pady=(10, 2))
        self.prod_product_combos = []; self.prod_qty_vars = []; self.prod_status_vars = []
        self.prod_rows = ttk.Frame(p); self.prod_rows.pack(fill="x")
        for i in range(4):
            row = ttk.Frame(self.prod_rows); row.pack(fill="x", pady=2)
            product_var, qty_var, status_var = tk.StringVar(), tk.StringVar(), tk.StringVar(value="Pending")
            _, combo = self._combo(row, f"Grade {i+1}", product_var, self.product_map if hasattr(self, "product_map") else [], 28)
            _, _ = self._entry(row, "Tonase", qty_var, 14)
            _, status_combo = self._combo(row, "Status QC", status_var, ["Pending"], 14)
            combo.pack_forget(); status_combo.pack_forget()
            combo.master.pack(side="left", padx=5); qty_var_wrap, _ = self._entry(row, "Tonase", qty_var, 14); qty_var_wrap.pack(side="left", padx=5)
            status_combo.master.pack(side="left", padx=5)
            self.prod_product_combos.append(combo); self.prod_qty_vars.append(qty_var); self.prod_status_vars.append(status_var)
        ttk.Button(p, text="Simpan Batch Produksi", style="Primary.TButton", command=self.save_production).pack(anchor="w", pady=8)
        self.production_tree = self._tree(p, ("batch", "date", "raw", "output", "yield", "cost"), ("Batch", "Tanggal", "Bahan baku", "Output", "Yield", "Total biaya"), 10)

    def save_production(self):
        try:
            v = self.production_vars
            outputs = []
            for combo, qty, status in zip(self.prod_product_combos, self.prod_qty_vars, self.prod_status_vars):
                if combo.get() and qty.get().strip(): outputs.append((self.product_map[combo.get()], num(qty.get(), "Tonase output"), status.get()))
            if not outputs: raise ValueError("Masukkan minimal satu hasil grade.")
            db.create_production(v["date"].get() or today(), num(v["raw_qty"].get(), "Bahan baku"), outputs, num(v["electricity"].get(), "Listrik"), num(v["labor"].get(), "Tenaga kerja"), num(v["other"].get(), "Biaya lain"), v["notes"].get())
            self.refresh_all(); messagebox.showinfo("Produksi", "Batch produksi berhasil dicatat.")
        except Exception as exc: messagebox.showerror("Gagal menyimpan", str(exc))

    def refresh_production(self):
        if not hasattr(self, "production_tree"): return
        with db.session() as con:
            rows = con.execute("SELECT batch_no,production_date,raw_qty,output_qty,yield_pct,total_cost FROM production_batches ORDER BY id DESC").fetchall()
        self._fill_tree(self.production_tree, [(r[0], r[1], tons(r[2]), tons(r[3]), f"{r[4]:.1f}%", money(r[5])) for r in rows])

    # Quality control
    def _build_qc(self):
        p = self.pages["qc"]; self._page_title(p, "Quality Control", "Catat hasil pemeriksaan ukuran ayakan dan parameter mutu.")
        form = ttk.Frame(p); form.pack(fill="x")
        self.qc_vars = {k: tk.StringVar() for k in ("output", "date", "sieve", "moisture", "sio2", "fe2o3", "result", "notes")}; self.qc_vars["date"].set(today()); self.qc_vars["result"].set("Passed")
        qc_output_wrap, self.qc_output_combo = self._combo(form, "Batch / grade", self.qc_vars["output"], [], 36)
        qc_output_wrap.grid(row=0, column=0, padx=5, pady=5)
        for i, (label, key) in enumerate([("Tanggal", "date"), ("Hasil mesh", "sieve"), ("Kadar air %", "moisture"), ("SiO2 %", "sio2"), ("Fe2O3 %", "fe2o3")], 1):
            wrap, _ = self._entry(form, label, self.qc_vars[key], 16); wrap.grid(row=0, column=i, padx=5, pady=5)
        _, result_combo = self._combo(form, "Keputusan", self.qc_vars["result"], ["Passed", "Rework", "Rejected"], 16); result_combo.master.grid(row=1, column=0, padx=5, pady=5)
        ttk.Button(form, text="Simpan QC", command=self.save_qc).grid(row=1, column=1, padx=5)
        self.qc_tree = self._tree(p, ("date", "batch", "product", "sieve", "result"), ("Tanggal", "Batch", "Grade", "Hasil mesh", "Keputusan"), 14)

    def save_qc(self):
        try:
            output_id = self.qc_output_map.get(self.qc_vars["output"].get())
            if not output_id: raise ValueError("Pilih hasil produksi yang akan diperiksa.")
            v = self.qc_vars
            db.record_qc(output_id, v["date"].get() or today(), v["sieve"].get(), num(v["moisture"].get() or 0), num(v["sio2"].get() or 0), num(v["fe2o3"].get() or 0), v["result"].get(), v["notes"].get())
            self.refresh_all(); messagebox.showinfo("QC", "Hasil QC berhasil dicatat.")
        except Exception as exc: messagebox.showerror("Gagal menyimpan", str(exc))

    def refresh_qc(self):
        if not hasattr(self, "qc_tree"): return
        with db.session() as con:
            rows = con.execute("SELECT q.qc_date,b.batch_no,p.code,q.sieve_result,q.result FROM qc_records q JOIN production_outputs o ON o.id=q.output_id JOIN production_batches b ON b.id=o.batch_id JOIN products p ON p.id=o.product_id ORDER BY q.id DESC").fetchall()
            pending = con.execute("SELECT o.id,b.batch_no,p.code FROM production_outputs o JOIN production_batches b ON b.id=o.batch_id JOIN products p ON p.id=o.product_id WHERE o.qc_status='Pending' ORDER BY o.id DESC").fetchall()
        self._fill_tree(self.qc_tree, [(r[0], r[1], r[2], r[3], r[4]) for r in rows])
        self.qc_output_map = {f"{r[1]} | {r[2]} (ID {r[0]})": r[0] for r in pending}
        self.qc_output_combo["values"] = list(self.qc_output_map)

    # Stock
    def _build_stock(self):
        p = self.pages["stock"]; self._page_title(p, "Persediaan", "Saldo bahan baku dan produk jadi menurut status QC.")
        self.stock_tree = self._tree(p, ("type", "product", "status", "qty", "value"), ("Jenis", "Produk", "Status QC", "Tonase", "Nilai persediaan"), 20)

    def refresh_stock(self):
        if not hasattr(self, "stock_tree"): return
        with db.session() as con: rows = db.stock_summary(con)
        self._fill_tree(self.stock_tree, [(r[0], r[1], r[2], tons(r[3]), money(r[4])) for r in rows])

    # Sales
    def _build_sales(self):
        p = self.pages["sales"]; self._page_title(p, "Penjualan", "Penjualan produk lolos QC dan pencatatan pembayaran.")
        form = ttk.Frame(p); form.pack(fill="x")
        self.sale_vars = {k: tk.StringVar() for k in ("date", "customer", "product", "qty", "price", "paid", "method", "notes")}; self.sale_vars["date"].set(today())
        for i, (label, key) in enumerate([("Tanggal", "date"), ("Pelanggan", "customer"), ("Produk", "product"), ("Tonase", "qty"), ("Harga/ton", "price"), ("Dibayar", "paid"), ("Metode", "method")]):
            if key == "customer": wrap, self.sale_customer_combo = self._combo(form, label, self.sale_vars[key], [], 22)
            elif key == "product": wrap, self.sale_product_combo = self._combo(form, label, self.sale_vars[key], [], 22)
            else: wrap, _ = self._entry(form, label, self.sale_vars[key], 18)
            wrap.grid(row=i // 4, column=i % 4, padx=5, pady=5, sticky="ew")
        ttk.Button(form, text="Simpan Penjualan", style="Primary.TButton", command=self.save_sale).grid(row=2, column=0, padx=5, pady=8, sticky="w")
        payment_frame = ttk.LabelFrame(p, text="Penerimaan pembayaran piutang", padding=8)
        payment_frame.pack(fill="x", pady=(8, 0))
        self.payment_vars = {k: tk.StringVar() for k in ("invoice", "date", "amount", "method", "notes")}
        self.payment_vars["date"].set(today())
        payment_fields = [
            ("Invoice belum lunas", "invoice"),
            ("Tanggal bayar", "date"),
            ("Nominal bayar (Rp)", "amount"),
            ("Metode", "method"),
        ]
        for i, (label, key) in enumerate(payment_fields):
            if key == "invoice":
                wrap, self.payment_invoice_combo = self._combo(payment_frame, label, self.payment_vars[key], [], 30)
            else:
                wrap, _ = self._entry(payment_frame, label, self.payment_vars[key], 20)
            wrap.grid(row=0, column=i, padx=5, pady=5, sticky="ew")
        ttk.Button(payment_frame, text="Catat Pembayaran", command=self.save_sale_payment).grid(row=0, column=4, padx=5, pady=5)
        self.sales_tree = self._tree(p, ("invoice", "date", "customer", "product", "qty", "total", "paid", "balance"), ("Invoice", "Tanggal", "Pelanggan", "Produk", "Tonase", "Total", "Dibayar", "Piutang"), 12)

    def save_sale(self):
        try:
            v = self.sale_vars; customer = self.customer_map.get(v["customer"].get()); product = self.product_map.get(v["product"].get())
            if not customer or not product: raise ValueError("Pilih pelanggan dan produk.")
            db.create_sale(v["date"].get() or today(), customer, product, num(v["qty"].get(), "Tonase"), num(v["price"].get(), "Harga"), num(v["paid"].get() or 0, "Pembayaran"), v["method"].get(), v["notes"].get())
            self.refresh_all(); messagebox.showinfo("Penjualan", "Penjualan berhasil dicatat.")
        except Exception as exc: messagebox.showerror("Gagal menyimpan", str(exc))

    def save_sale_payment(self):
        try:
            v = self.payment_vars
            sale_id = self.sale_invoice_map.get(v["invoice"].get())
            if not sale_id:
                raise ValueError("Pilih invoice yang masih memiliki piutang.")
            db.add_sale_payment(
                sale_id, v["date"].get(), num(v["amount"].get(), "Nominal pembayaran"),
                v["method"].get(), v["notes"].get(),
            )
            v["amount"].set("")
            v["method"].set("")
            v["notes"].set("")
            self.refresh_all()
            messagebox.showinfo("Pembayaran", "Pembayaran piutang berhasil dicatat.")
        except Exception as exc:
            messagebox.showerror("Gagal mencatat pembayaran", str(exc))

    def refresh_sales(self):
        if not hasattr(self, "sales_tree"): return
        with db.session() as con:
            rows = con.execute("SELECT s.invoice_no,s.sale_date,c.name,p.code,s.qty,s.total,COALESCE(pay.paid,0),s.total-COALESCE(pay.paid,0) FROM sales s JOIN customers c ON c.id=s.customer_id JOIN products p ON p.id=s.product_id LEFT JOIN (SELECT sale_id,SUM(amount) paid FROM sale_payments GROUP BY sale_id) pay ON pay.sale_id=s.id ORDER BY s.id DESC").fetchall()
        self._fill_tree(self.sales_tree, [(r[0], r[1], r[2], r[3], tons(r[4]), money(r[5]), money(r[6]), money(r[7])) for r in rows])

    # Expenses
    def _build_expenses(self):
        p = self.pages["expenses"]; self._page_title(p, "Pengeluaran Umum", "Catat biaya operasional di luar biaya langsung produksi.")
        form = ttk.Frame(p); form.pack(fill="x")
        self.expense_vars = {k: tk.StringVar() for k in ("date", "category", "description", "amount", "method", "notes")}; self.expense_vars["date"].set(today())
        for i, (label, key) in enumerate([("Tanggal", "date"), ("Kategori", "category"), ("Keterangan", "description"), ("Nominal Rp", "amount"), ("Metode", "method")]):
            wrap, _ = self._entry(form, label, self.expense_vars[key], 22); wrap.grid(row=0, column=i, padx=5, pady=5)
        ttk.Button(form, text="Simpan Pengeluaran", command=self.save_expense).grid(row=1, column=0, padx=5, pady=8)
        self.expense_tree = self._tree(p, ("date", "category", "description", "amount", "method"), ("Tanggal", "Kategori", "Keterangan", "Nominal", "Metode"), 14)

    def save_expense(self):
        try:
            v = self.expense_vars
            if not v["category"].get().strip() or not v["description"].get().strip(): raise ValueError("Kategori dan keterangan wajib diisi.")
            db.add_expense(v["date"].get() or today(), v["category"].get(), v["description"].get(), num(v["amount"].get(), "Nominal"), v["method"].get(), v["notes"].get())
            self.refresh_all(); messagebox.showinfo("Pengeluaran", "Pengeluaran berhasil dicatat.")
        except Exception as exc: messagebox.showerror("Gagal menyimpan", str(exc))

    def refresh_expenses(self):
        if not hasattr(self, "expense_tree"): return
        with db.session() as con: rows = con.execute("SELECT expense_date,category,description,amount,payment_method FROM expenses ORDER BY id DESC").fetchall()
        self._fill_tree(self.expense_tree, [(r[0], r[1], r[2], money(r[3]), r[4]) for r in rows])

    # Maintenance
    def _build_maintenance(self):
        p = self.pages["maintenance"]; self._page_title(p, "Maintenance Aset", "Riwayat perawatan mesin dan pengingat jadwal berikutnya.")
        form = ttk.Frame(p); form.pack(fill="x")
        self.maint_vars = {k: tk.StringVar() for k in ("date", "asset", "activity", "cost", "next_due", "notes")}; self.maint_vars["date"].set(today())
        for i, (label, key) in enumerate([("Tanggal", "date"), ("Mesin / Aset", "asset"), ("Aktivitas", "activity"), ("Biaya Rp", "cost"), ("Jadwal berikutnya", "next_due")]):
            wrap, _ = self._entry(form, label, self.maint_vars[key], 22); wrap.grid(row=0, column=i, padx=5, pady=5)
        ttk.Button(form, text="Simpan Maintenance", command=self.save_maintenance).grid(row=1, column=0, padx=5, pady=8)
        self.maintenance_tree = self._tree(p, ("date", "asset", "activity", "cost", "next"), ("Tanggal", "Aset", "Aktivitas", "Biaya", "Jadwal berikutnya"), 14)

    def save_maintenance(self):
        try:
            v = self.maint_vars
            if not v["asset"].get().strip() or not v["activity"].get().strip(): raise ValueError("Aset dan aktivitas wajib diisi.")
            db.add_maintenance(v["date"].get() or today(), v["asset"].get(), v["activity"].get(), num(v["cost"].get() or 0, "Biaya"), v["next_due"].get(), v["notes"].get())
            self.refresh_all(); messagebox.showinfo("Maintenance", "Maintenance berhasil dicatat.")
        except Exception as exc: messagebox.showerror("Gagal menyimpan", str(exc))

    def refresh_maintenance(self):
        if not hasattr(self, "maintenance_tree"): return
        with db.session() as con: rows = con.execute("SELECT maintenance_date,asset,activity,cost,next_due FROM maintenance_logs ORDER BY id DESC").fetchall()
        self._fill_tree(self.maintenance_tree, [(r[0], r[1], r[2], money(r[3]), r[4]) for r in rows])

    # Reports
    def _build_reports(self):
        p = self.pages["reports"]; self._page_title(p, "Laporan", "Preview laporan transaksi dan ekspor CSV untuk Excel.")
        actions = ttk.Frame(p); actions.pack(fill="x")
        self.report_type = tk.StringVar(value="Pembelian")
        _, combo = self._combo(actions, "Jenis laporan", self.report_type, ["Pembelian", "Produksi", "Penjualan", "Pengeluaran"]); combo.pack(side="left", padx=5)
        ttk.Button(actions, text="Tampilkan", command=self.refresh_report_preview).pack(side="left", padx=5)
        ttk.Button(actions, text="Ekspor CSV", command=self.export_report).pack(side="left", padx=5)
        self.report_tree = self._tree(p, ("c1", "c2", "c3", "c4", "c5"), ("Kolom 1", "Kolom 2", "Kolom 3", "Kolom 4", "Kolom 5"), 18)

    def _report_rows(self):
        kind = self.report_type.get()
        with db.session() as con:
            if kind == "Pembelian":
                headers = ("Nomor", "Tanggal", "Supplier", "Tonase", "Total")
                rows = con.execute("SELECT p.purchase_no,p.purchase_date,s.name,p.net_ton,p.total_cost FROM purchases p JOIN suppliers s ON s.id=p.supplier_id ORDER BY p.id DESC").fetchall()
                data = [(r[0], r[1], r[2], tons(r[3]), money(r[4])) for r in rows]
            elif kind == "Produksi":
                headers = ("Batch", "Tanggal", "Bahan baku", "Output", "Yield")
                rows = con.execute("SELECT batch_no,production_date,raw_qty,output_qty,yield_pct FROM production_batches ORDER BY id DESC").fetchall()
                data = [(r[0], r[1], tons(r[2]), tons(r[3]), f"{r[4]:.1f}%") for r in rows]
            elif kind == "Penjualan":
                headers = ("Invoice", "Tanggal", "Pelanggan", "Produk", "Total")
                rows = con.execute("SELECT s.invoice_no,s.sale_date,c.name,p.code,s.total FROM sales s JOIN customers c ON c.id=s.customer_id JOIN products p ON p.id=s.product_id ORDER BY s.id DESC").fetchall()
                data = [(r[0], r[1], r[2], r[3], money(r[4])) for r in rows]
            else:
                headers = ("Tanggal", "Kategori", "Keterangan", "Nominal", "Metode")
                rows = con.execute("SELECT expense_date,category,description,amount,payment_method FROM expenses ORDER BY id DESC").fetchall()
                data = [(r[0], r[1], r[2], money(r[3]), r[4]) for r in rows]
        return headers, data

    def refresh_report_preview(self):
        if not hasattr(self, "report_tree"): return
        headers, data = self._report_rows()
        for i, col in enumerate(self.report_tree["columns"]): self.report_tree.heading(col, text=headers[i])
        self._fill_tree(self.report_tree, data)

    def export_report(self):
        headers, rows = self._report_rows()
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")], initialfile=f"laporan_{self.report_type.get().lower()}_{today()}.csv")
        if not path: return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";"); writer.writerow(headers); writer.writerows(rows)
            messagebox.showinfo("Ekspor", "Laporan berhasil diekspor.")
        except Exception as exc: messagebox.showerror("Ekspor gagal", str(exc))


if __name__ == "__main__":
    app = SilikaApp()
    app.mainloop()
