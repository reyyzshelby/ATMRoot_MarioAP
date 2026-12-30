"""Pengujian otomatis lapisan database."""

import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

import database


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_path = database.DB_PATH
        database.DB_PATH = Path(self.temp_dir.name) / "test.db"
        database.initialize_database()

    def tearDown(self):
        database.DB_PATH = self.original_path
        self.temp_dir.cleanup()

    def test_demo_login(self):
        customer = database.authenticate("123456", "1234")
        self.assertIsNotNone(customer)
        self.assertEqual(customer["nama"], "Andi")
        self.assertEqual(customer["saldo"], 1_200_000)
        self.assertIsNone(database.authenticate("123456", "0000"))
        self.assertIsNone(database.authenticate("999999", "1234"))

    def test_account_lookup_and_daily_usage(self):
        self.assertEqual(database.get_account_name("123456"), "Andi")
        self.assertIsNone(database.get_account_name("000000"))
        self.assertEqual(database.get_daily_withdrawal_used("123456"), 0)
        database.record_transaction("123456", "TARIK", 50_000)
        database.transfer("123456", "654321", 100_000)
        self.assertEqual(database.get_daily_withdrawal_used("123456"), 150_000)
        self.assertEqual(database.get_daily_withdrawal_used("654321"), 0)

    def test_deposit_and_withdraw(self):
        receipt = database.record_transaction("123456", "SETOR", 100_000)
        self.assertEqual(receipt["saldo_sebelum"], 1_200_000)
        self.assertEqual(receipt["saldo_sesudah"], 1_300_000)
        receipt = database.record_transaction("123456", "TARIK", 50_000)
        self.assertEqual(receipt["saldo_sesudah"], 1_250_000)
        self.assertEqual(database.get_balance("123456"), 1_250_000)

    def test_amount_validation_and_rollback(self):
        with self.assertRaises(ValueError):
            database.record_transaction("123456", "TARIK", 25_000)
        with self.assertRaises(ValueError):
            database.record_transaction("123456", "TARIK", 2_000_000)
        with self.assertRaises(ValueError):
            database.record_transaction("123456", "SETOR", 0)
        with self.assertRaises(ValueError):
            database.record_transaction("123456", "SETOR", -50_000)
        with self.assertRaises(ValueError):
            database.record_transaction("123456", "SETOR", database.MAX_TRANSACTION + 1)
        self.assertEqual(database.get_balance("123456"), 1_200_000)
        self.assertEqual(database.get_history("123456"), [])

    def test_daily_withdrawal_limit(self):
        database.record_transaction("123456", "SETOR", database.MAX_TRANSACTION)
        database.record_transaction("123456", "TARIK", database.DAILY_WITHDRAWAL_LIMIT)
        with self.assertRaises(ValueError):
            database.record_transaction("123456", "TARIK", 50_000)
        self.assertEqual(database.get_balance("123456"), 1_200_000)

    def test_transfer(self):
        receipt = database.transfer("123456", "654321", 100_000)
        self.assertEqual(receipt["saldo_sesudah"], 1_100_000)
        self.assertEqual(receipt["rekening_tujuan"], "654321")
        self.assertEqual(database.get_balance("123456"), 1_100_000)
        self.assertEqual(database.get_balance("654321"), 600_000)
        sender_history = database.get_history("123456")
        recipient_history = database.get_history("654321")
        self.assertEqual(sender_history[0]["jenis_transaksi"], "TRANSFER_KELUAR")
        self.assertEqual(sender_history[0]["lawan_rekening"], "654321")
        self.assertEqual(recipient_history[0]["jenis_transaksi"], "TRANSFER_MASUK")
        self.assertEqual(recipient_history[0]["lawan_rekening"], "123456")

    def test_transfer_validation(self):
        with self.assertRaises(ValueError):
            database.transfer("123456", "123456", 50_000)
        with self.assertRaises(ValueError):
            database.transfer("123456", "000000", 50_000)
        with self.assertRaises(ValueError):
            database.transfer("123456", "654321", 2_000_000)
        with self.assertRaises(ValueError):
            database.transfer("123456", "654321", 0)
        self.assertEqual(database.get_balance("123456"), 1_200_000)
        self.assertEqual(database.get_balance("654321"), 500_000)

    def test_change_pin(self):
        database.change_pin("123456", "1234", "5678")
        self.assertIsNone(database.authenticate("123456", "1234"))
        self.assertIsNotNone(database.authenticate("123456", "5678"))
        with self.assertRaises(ValueError):
            database.change_pin("123456", "1234", "9999")
        with self.assertRaises(ValueError):
            database.change_pin("123456", "5678", "5678")
        with self.assertRaises(ValueError):
            database.change_pin("123456", "5678", "12")

    def test_create_account(self):
        account = database.create_account("Citra", "111222", "2468")
        self.assertEqual(account["nomor_rekening"], "111222")
        self.assertEqual(account["saldo"], 0)
        self.assertIsNotNone(database.authenticate("111222", "2468"))
        with self.assertRaises(ValueError):
            database.create_account("Citra", "111222", "2468")
        with self.assertRaises(ValueError):
            database.create_account("", "333444", "2468")
        with self.assertRaises(ValueError):
            database.create_account("Dodi", "12345", "2468")
        with self.assertRaises(ValueError):
            database.create_account("Dodi", "333444", "12")

    def test_history_order_and_export(self):
        database.record_transaction("123456", "SETOR", 50_000)
        database.record_transaction("123456", "SETOR", 100_000)
        rows = database.get_history("123456")
        self.assertEqual(rows[0]["jumlah"], 100_000)
        self.assertEqual(rows[1]["jumlah"], 50_000)
        path = Path(self.temp_dir.name) / "riwayat.csv"
        count = database.export_history_csv("123456", path)
        self.assertEqual(count, 2)
        with path.open(encoding="utf-8") as file:
            lines = list(csv.reader(file))
        self.assertEqual(lines[0][0], "id")
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[1][3], "50000")
        self.assertEqual(lines[2][3], "100000")

    def test_migrates_old_schema(self):
        old_path = Path(self.temp_dir.name) / "old.db"
        connection = sqlite3.connect(old_path)
        connection.executescript("""
            CREATE TABLE nasabah (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nama TEXT NOT NULL,
                nomor_rekening TEXT NOT NULL UNIQUE,
                pin_hash TEXT NOT NULL,
                saldo INTEGER NOT NULL CHECK (saldo >= 0)
            );
            CREATE TABLE transaksi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nomor_rekening TEXT NOT NULL,
                jenis_transaksi TEXT NOT NULL CHECK (jenis_transaksi IN ('SETOR', 'TARIK')),
                jumlah INTEGER NOT NULL CHECK (jumlah > 0),
                saldo_sebelum INTEGER NOT NULL,
                saldo_sesudah INTEGER NOT NULL CHECK (saldo_sesudah >= 0),
                waktu_transaksi TEXT NOT NULL,
                FOREIGN KEY (nomor_rekening) REFERENCES nasabah(nomor_rekening)
            );
            INSERT INTO nasabah (nama, nomor_rekening, pin_hash, saldo)
            VALUES ('Andi', '123456', 'x$y', 1200000);
            INSERT INTO transaksi (nomor_rekening, jenis_transaksi, jumlah, saldo_sebelum, saldo_sesudah, waktu_transaksi)
            VALUES ('123456', 'SETOR', 100000, 1100000, 1200000, '2026-12-15T10:00:00+07:00');
        """)
        connection.close()
        current_path = database.DB_PATH
        database.DB_PATH = old_path
        try:
            database.initialize_database()
            rows = database.get_history("123456")
            self.assertEqual(len(rows), 1)
            self.assertIsNone(rows[0]["lawan_rekening"])
            self.assertEqual(database.get_balance("654321"), 500_000)
            database.transfer("123456", "654321", 50_000)
            self.assertEqual(database.get_balance("123456"), 1_150_000)
        finally:
            database.DB_PATH = current_path


if __name__ == "__main__":
    unittest.main()
