import tempfile
import unittest
from pathlib import Path

import database as db


class OperationalWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_data_dir = db.DATA_DIR
        self.original_db_path = db.DB_PATH
        db.DATA_DIR = Path(self.temp_dir.name)
        db.DB_PATH = db.DATA_DIR / "test_silika.db"
        db.init_db()

        with db.session() as con:
            self.supplier_id = con.execute(
                "INSERT INTO suppliers(name) VALUES(?)", ("Supplier Uji",)
            ).lastrowid
            self.customer_id = con.execute(
                "INSERT INTO customers(name) VALUES(?)", ("Pelanggan Uji",)
            ).lastrowid
            self.product_id = con.execute(
                "INSERT INTO products(code,name,mesh) VALUES(?,?,?)",
                ("SIL-20", "Silika Mesh 20", "20"),
            ).lastrowid

    def tearDown(self):
        db.DATA_DIR = self.original_data_dir
        db.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_purchase_production_qc_sale_and_receivable_payment(self):
        db.create_purchase(
            "2026-12-01", self.supplier_id, "Truk 01", 10, 100000, 10000,
        )
        db.create_production(
            "2026-12-02", 5, [(self.product_id, 4, "Passed")],
            electricity_cost=50000, labor_cost=25000,
        )

        with db.session() as con:
            output = con.execute(
                "SELECT id,qc_status FROM production_outputs ORDER BY id DESC LIMIT 1"
            ).fetchone()
        self.assertEqual(output["qc_status"], "Pending")

        db.record_qc(output["id"], "2026-12-02", "20 mesh", 1.0, 98.0, 0.5, "Passed")
        invoice = db.create_sale(
            "2026-12-02", self.customer_id, self.product_id, 1, 250000, 100000, "Transfer",
        )
        with db.session() as con:
            sale_id = con.execute(
                "SELECT id FROM sales WHERE invoice_no=?", (invoice,)
            ).fetchone()[0]
        db.add_sale_payment(sale_id, "2026-12-03", 50000, "Transfer")

        with db.session() as con:
            paid = con.execute(
                "SELECT SUM(amount) FROM sale_payments WHERE sale_id=?", (sale_id,)
            ).fetchone()[0]
        self.assertEqual(paid, 150000)

        with self.assertRaises(ValueError):
            db.add_sale_payment(sale_id, "2026-12-03", 100001, "Transfer")

    def test_sale_cannot_use_pending_qc_stock(self):
        db.create_purchase("2026-12-01", self.supplier_id, "Truk 01", 10, 100000, 0)
        db.create_production("2026-12-02", 5, [(self.product_id, 4, "Passed")])
        with self.assertRaises(ValueError):
            db.create_sale("2026-12-02", self.customer_id, self.product_id, 1, 200000)

    def test_payment_cannot_exceed_invoice_balance(self):
        db.create_purchase("2026-12-01", self.supplier_id, "Truk 01", 10, 100000, 0)
        db.create_production("2026-12-02", 5, [(self.product_id, 4, "Pending")])
        with db.session() as con:
            output_id = con.execute("SELECT id FROM production_outputs").fetchone()[0]
        db.record_qc(output_id, "2026-12-02", "20 mesh", 1, 98, 0.5, "Passed")
        invoice = db.create_sale("2026-12-02", self.customer_id, self.product_id, 1, 200000, 0)
        with db.session() as con:
            sale_id = con.execute("SELECT id FROM sales WHERE invoice_no=?", (invoice,)).fetchone()[0]
        db.add_sale_payment(sale_id, "2026-12-02", 200000, "Tunai")
        with self.assertRaises(ValueError):
            db.add_sale_payment(sale_id, "2026-12-03", 1, "Tunai")


if __name__ == "__main__":
    unittest.main()
