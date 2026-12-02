from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from datetime import date

APP_NAME = "SilikaPlantManager"


def default_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / ".local" / "share" / APP_NAME


DATA_DIR = default_data_dir()
DB_PATH = DATA_DIR / "silika_plant.db"


@contextmanager
def session():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db():
    with session() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS suppliers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT DEFAULT '', address TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, phone TEXT DEFAULT '', address TEXT DEFAULT '', payment_terms TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL, mesh TEXT DEFAULT '', min_stock REAL NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS purchases (id INTEGER PRIMARY KEY AUTOINCREMENT, purchase_no TEXT NOT NULL UNIQUE, purchase_date TEXT NOT NULL, supplier_id INTEGER NOT NULL, vehicle TEXT DEFAULT '', net_ton REAL NOT NULL, price_per_ton REAL NOT NULL, freight_per_ton REAL NOT NULL DEFAULT 0, total_cost REAL NOT NULL, notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(supplier_id) REFERENCES suppliers(id));
        CREATE TABLE IF NOT EXISTS production_batches (id INTEGER PRIMARY KEY AUTOINCREMENT, batch_no TEXT NOT NULL UNIQUE, production_date TEXT NOT NULL, raw_qty REAL NOT NULL, raw_unit_cost REAL NOT NULL, raw_cost REAL NOT NULL, electricity_cost REAL NOT NULL DEFAULT 0, labor_cost REAL NOT NULL DEFAULT 0, other_cost REAL NOT NULL DEFAULT 0, total_cost REAL NOT NULL, output_qty REAL NOT NULL, yield_pct REAL NOT NULL, notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS production_outputs (id INTEGER PRIMARY KEY AUTOINCREMENT, batch_id INTEGER NOT NULL, product_id INTEGER NOT NULL, qty REAL NOT NULL, unit_cost REAL NOT NULL, qc_status TEXT NOT NULL DEFAULT 'Pending', FOREIGN KEY(batch_id) REFERENCES production_batches(id), FOREIGN KEY(product_id) REFERENCES products(id));
        CREATE TABLE IF NOT EXISTS inventory_movements (id INTEGER PRIMARY KEY AUTOINCREMENT, movement_date TEXT NOT NULL, item_type TEXT NOT NULL CHECK(item_type IN ('RAW','FG')), product_id INTEGER, qc_status TEXT DEFAULT '', qty_in REAL NOT NULL DEFAULT 0, qty_out REAL NOT NULL DEFAULT 0, unit_cost REAL NOT NULL DEFAULT 0, ref_type TEXT NOT NULL, ref_id INTEGER NOT NULL, note TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(product_id) REFERENCES products(id));
        CREATE TABLE IF NOT EXISTS qc_records (id INTEGER PRIMARY KEY AUTOINCREMENT, output_id INTEGER NOT NULL, qc_date TEXT NOT NULL, sieve_result TEXT DEFAULT '', moisture REAL, sio2 REAL, fe2o3 REAL, result TEXT NOT NULL, notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(output_id) REFERENCES production_outputs(id));
        CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, invoice_no TEXT NOT NULL UNIQUE, sale_date TEXT NOT NULL, customer_id INTEGER NOT NULL, product_id INTEGER NOT NULL, qty REAL NOT NULL, unit_price REAL NOT NULL, total REAL NOT NULL, cogs REAL NOT NULL, notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(customer_id) REFERENCES customers(id), FOREIGN KEY(product_id) REFERENCES products(id));
        CREATE TABLE IF NOT EXISTS sale_payments (id INTEGER PRIMARY KEY AUTOINCREMENT, sale_id INTEGER NOT NULL, payment_date TEXT NOT NULL, amount REAL NOT NULL, method TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(sale_id) REFERENCES sales(id));
        CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, expense_date TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL, amount REAL NOT NULL, payment_method TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS maintenance_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, maintenance_date TEXT NOT NULL, asset TEXT NOT NULL, activity TEXT NOT NULL, cost REAL NOT NULL DEFAULT 0, next_due TEXT DEFAULT '', notes TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
        CREATE INDEX IF NOT EXISTS idx_movements_item ON inventory_movements(item_type, product_id, qc_status);
        CREATE INDEX IF NOT EXISTS idx_production_date ON production_batches(production_date);
        CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sale_date);
        """)
    return DB_PATH


def _next_number(con, table: str, column: str, prefix: str, trans_date: str) -> str:
    stamp = trans_date.replace("-", "")
    like = f"{prefix}-{stamp}-%"
    row = con.execute(f"SELECT {column} FROM {table} WHERE {column} LIKE ? ORDER BY id DESC LIMIT 1", (like,)).fetchone()
    seq = 1
    if row:
        try: seq = int(str(row[0]).rsplit("-", 1)[1]) + 1
        except (ValueError, IndexError): seq = 1
    return f"{prefix}-{stamp}-{seq:03d}"


def raw_balance(con):
    row = con.execute("SELECT COALESCE(SUM(qty_in-qty_out),0) AS qty, COALESCE(SUM((qty_in-qty_out)*unit_cost),0) AS value FROM inventory_movements WHERE item_type='RAW'").fetchone()
    return row["qty"], row["value"]


def create_purchase(purchase_date, supplier_id, vehicle, net_ton, price_per_ton, freight_per_ton, notes=""):
    if net_ton <= 0 or price_per_ton < 0 or freight_per_ton < 0: raise ValueError("Tonase harus positif dan biaya tidak boleh negatif.")
    unit_cost = price_per_ton + freight_per_ton
    total_cost = net_ton * unit_cost
    with session() as con:
        purchase_no = _next_number(con, "purchases", "purchase_no", "PB", purchase_date)
        cur = con.execute("INSERT INTO purchases(purchase_no,purchase_date,supplier_id,vehicle,net_ton,price_per_ton,freight_per_ton,total_cost,notes) VALUES(?,?,?,?,?,?,?,?,?)", (purchase_no,purchase_date,supplier_id,vehicle,net_ton,price_per_ton,freight_per_ton,total_cost,notes))
        con.execute("INSERT INTO inventory_movements(movement_date,item_type,qty_in,unit_cost,ref_type,ref_id,note) VALUES(?,'RAW',?,?, 'PURCHASE',?,?)", (purchase_date,net_ton,unit_cost,cur.lastrowid,purchase_no))
    return purchase_no


def create_production(production_date, raw_qty, outputs, electricity_cost=0, labor_cost=0, other_cost=0, notes=""):
    if raw_qty <= 0: raise ValueError("Bahan baku yang diproses harus lebih dari nol.")
    if not outputs or any(qty <= 0 for _,qty,_ in outputs): raise ValueError("Setiap hasil grade harus memiliki tonase positif.")
    output_qty = sum(qty for _,qty,_ in outputs)
    if output_qty > raw_qty + 1e-9: raise ValueError("Total output tidak boleh melebihi bahan baku yang diproses.")
    with session() as con:
        balance_qty, balance_value = raw_balance(con)
        if balance_qty + 1e-9 < raw_qty: raise ValueError(f"Stok bahan baku tidak cukup. Tersedia {balance_qty:.3f} ton.")
        raw_unit_cost = balance_value / balance_qty if balance_qty else 0
        raw_cost = raw_qty * raw_unit_cost
        total_cost = raw_cost + electricity_cost + labor_cost + other_cost
        unit_cost = total_cost / output_qty if output_qty else 0
        batch_no = _next_number(con, "production_batches", "batch_no", "PBATCH", production_date)
        cur = con.execute("INSERT INTO production_batches(batch_no,production_date,raw_qty,raw_unit_cost,raw_cost,electricity_cost,labor_cost,other_cost,total_cost,output_qty,yield_pct,notes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (batch_no,production_date,raw_qty,raw_unit_cost,raw_cost,electricity_cost,labor_cost,other_cost,total_cost,output_qty,output_qty/raw_qty*100,notes))
        batch_id = cur.lastrowid
        con.execute("INSERT INTO inventory_movements(movement_date,item_type,qty_out,unit_cost,ref_type,ref_id,note) VALUES(?,'RAW',?,?, 'PRODUCTION',?,?)", (production_date,raw_qty,raw_unit_cost,batch_id,batch_no))
        for product_id, qty, status in outputs:
            out = con.execute("INSERT INTO production_outputs(batch_id,product_id,qty,unit_cost,qc_status) VALUES(?,?,?,?,?)", (batch_id,product_id,qty,unit_cost,status))
            con.execute("INSERT INTO inventory_movements(movement_date,item_type,product_id,qc_status,qty_in,unit_cost,ref_type,ref_id,note) VALUES(?,'FG',?,?,?,?,?,?,?)", (production_date,product_id,status,qty,unit_cost,"PRODUCTION",out.lastrowid,batch_no))
    return batch_no


def record_qc(output_id, qc_date, sieve_result, moisture, sio2, fe2o3, result, notes=""):
    if result not in ("Passed", "Rework", "Rejected"): raise ValueError("Status QC tidak valid.")
    with session() as con:
        output = con.execute("SELECT * FROM production_outputs WHERE id=?", (output_id,)).fetchone()
        if not output: raise ValueError("Hasil produksi tidak ditemukan.")
        previous = output["qc_status"]
        if previous != "Pending": raise ValueError("QC hanya dapat diproses untuk hasil berstatus Pending.")
        con.execute("INSERT INTO qc_records(output_id,qc_date,sieve_result,moisture,sio2,fe2o3,result,notes) VALUES(?,?,?,?,?,?,?,?)", (output_id,qc_date,sieve_result,moisture,sio2,fe2o3,result,notes))
        con.execute("UPDATE production_outputs SET qc_status=? WHERE id=?", (result,output_id))
        con.execute("UPDATE inventory_movements SET qc_status=? WHERE ref_type='PRODUCTION' AND ref_id=? AND item_type='FG'", (result,output_id))


def stock_summary(con):
    rows = con.execute("SELECT CASE WHEN m.item_type='RAW' THEN 'Bahan baku' ELSE 'Produk jadi' END AS kind, CASE WHEN m.item_type='RAW' THEN 'Raw Silica' ELSE COALESCE(p.code,'-') END AS product, COALESCE(m.qc_status,'') AS status, SUM(m.qty_in-m.qty_out) AS qty, SUM((m.qty_in-m.qty_out)*m.unit_cost) AS value FROM inventory_movements m LEFT JOIN products p ON p.id=m.product_id GROUP BY m.item_type,m.product_id,m.qc_status HAVING ABS(qty)>0.0000001 ORDER BY m.item_type,m.product_id,m.qc_status").fetchall()
    return [(r["kind"],r["product"],r["status"],r["qty"],r["value"]) for r in rows]


def create_sale(sale_date, customer_id, product_id, qty, unit_price, paid=0, method="", notes=""):
    if qty <= 0 or unit_price < 0 or paid < 0: raise ValueError("Tonase harus positif dan nilai pembayaran tidak boleh negatif.")
    with session() as con:
        row = con.execute("SELECT SUM(qty_in-qty_out) qty, SUM((qty_in-qty_out)*unit_cost) value FROM inventory_movements WHERE item_type='FG' AND product_id=? AND qc_status='Passed'", (product_id,)).fetchone()
        available = row["qty"] or 0
        if available + 1e-9 < qty: raise ValueError(f"Stok produk Passed tidak cukup. Tersedia {available:.3f} ton.")
        unit_cost = (row["value"] or 0) / available if available else 0
        total, cogs = qty * unit_price, qty * unit_cost
        if paid > total + 1e-9: raise ValueError("Pembayaran tidak boleh melebihi total invoice.")
        invoice = _next_number(con,"sales","invoice_no","INV",sale_date)
        cur = con.execute("INSERT INTO sales(invoice_no,sale_date,customer_id,product_id,qty,unit_price,total,cogs,notes) VALUES(?,?,?,?,?,?,?,?,?)", (invoice,sale_date,customer_id,product_id,qty,unit_price,total,cogs,notes))
        con.execute("INSERT INTO inventory_movements(movement_date,item_type,product_id,qc_status,qty_out,unit_cost,ref_type,ref_id,note) VALUES(?,'FG',?,'Passed',?,?,?,?,?)", (sale_date,product_id,qty,unit_cost,"SALE",cur.lastrowid,invoice))
        if paid:
            con.execute("INSERT INTO sale_payments(sale_id,payment_date,amount,method) VALUES(?,?,?,?)", (cur.lastrowid,sale_date,paid,method))
    return invoice


def add_expense(expense_date, category, description, amount, payment_method="", notes=""):
    if amount < 0: raise ValueError("Nominal tidak boleh negatif.")
    with session() as con:
        con.execute("INSERT INTO expenses(expense_date,category,description,amount,payment_method,notes) VALUES(?,?,?,?,?,?)", (expense_date,category,description,amount,payment_method,notes))


def add_maintenance(maintenance_date, asset, activity, cost=0, next_due="", notes=""):
    if cost < 0: raise ValueError("Biaya tidak boleh negatif.")
    with session() as con:
        con.execute("INSERT INTO maintenance_logs(maintenance_date,asset,activity,cost,next_due,notes) VALUES(?,?,?,?,?,?)", (maintenance_date,asset,activity,cost,next_due,notes))
