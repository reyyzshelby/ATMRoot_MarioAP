"""Lapisan database bersama untuk ATM ROOT IDN (simulator pendidikan)."""

import csv
import hashlib
import hmac
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from utils import rupiah

DB_PATH = Path(__file__).resolve().with_name("atm_root_idn.db")
DatabaseError = sqlite3.Error

WITHDRAW_MULTIPLE = 50_000
MAX_TRANSACTION = 5_000_000
DAILY_WITHDRAWAL_LIMIT = 5_000_000
PIN_MIN_LENGTH = 4
PIN_MAX_LENGTH = 6

DEMO_ACCOUNTS = (
    ("Andi", "123456", "1234", 1_200_000),
    ("Budi", "654321", "4321", 500_000),
)

NASABAH_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS nasabah (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nama TEXT NOT NULL,
    nomor_rekening TEXT NOT NULL UNIQUE,
    pin_hash TEXT NOT NULL,
    saldo INTEGER NOT NULL CHECK (saldo >= 0)
);
"""

TRANSAKSI_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS transaksi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nomor_rekening TEXT NOT NULL,
    jenis_transaksi TEXT NOT NULL CHECK (jenis_transaksi IN ('SETOR', 'TARIK', 'TRANSFER_KELUAR', 'TRANSFER_MASUK')),
    jumlah INTEGER NOT NULL CHECK (jumlah > 0),
    saldo_sebelum INTEGER NOT NULL,
    saldo_sesudah INTEGER NOT NULL CHECK (saldo_sesudah >= 0),
    waktu_transaksi TEXT NOT NULL,
    lawan_rekening TEXT,
    FOREIGN KEY (nomor_rekening) REFERENCES nasabah(nomor_rekening)
);
"""

INDEX_SQL = """
CREATE INDEX IF NOT EXISTS idx_transaksi_rekening
ON transaksi(nomor_rekening, id DESC);
"""


def _connect():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


def _hash_pin(pin, salt=None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}${digest.hex()}"


def _verify_pin(pin, stored_hash):
    if not isinstance(pin, str):
        return False
    try:
        salt_hex, digest_hex = stored_hash.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), 200_000)
        return hmac.compare_digest(actual.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def validate_pin(pin):
    if not isinstance(pin, str) or not pin.isdigit() or not (PIN_MIN_LENGTH <= len(pin) <= PIN_MAX_LENGTH):
        raise ValueError(f"PIN harus {PIN_MIN_LENGTH}-{PIN_MAX_LENGTH} digit angka.")
    return pin


def validate_amount(kind, amount):
    if isinstance(amount, bool) or not isinstance(amount, int):
        raise ValueError("Nominal harus berupa bilangan bulat.")
    if amount <= 0:
        raise ValueError("Nominal harus lebih besar dari nol.")
    if amount > MAX_TRANSACTION:
        raise ValueError(f"Nominal maksimal {rupiah(MAX_TRANSACTION)} per transaksi.")
    if kind == "TARIK" and amount % WITHDRAW_MULTIPLE:
        raise ValueError("Penarikan harus merupakan kelipatan Rp50.000.")
    return amount


def initialize_database():
    """Buat/migrasikan tabel dan akun demo. Panggil eksplisit dari aplikasi."""
    with closing(_connect()) as connection:
        connection.executescript(NASABAH_TABLE_SQL)
        _migrate_transaksi(connection)
        connection.executescript(TRANSAKSI_TABLE_SQL + INDEX_SQL)
        _seed_demo_accounts(connection)
        connection.commit()


def _migrate_transaksi(connection):
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'transaksi'"
    ).fetchone()
    if row is None:
        return
    sql = row["sql"] or ""
    if "lawan_rekening" in sql and "TRANSFER_KELUAR" in sql:
        return
    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute("DROP INDEX IF EXISTS idx_transaksi_rekening")
        connection.execute("ALTER TABLE transaksi RENAME TO transaksi_lama")
        connection.execute(TRANSAKSI_TABLE_SQL)
        connection.execute(
            "INSERT INTO transaksi (id, nomor_rekening, jenis_transaksi, jumlah, "
            "saldo_sebelum, saldo_sesudah, waktu_transaksi, lawan_rekening) "
            "SELECT id, nomor_rekening, jenis_transaksi, jumlah, saldo_sebelum, "
            "saldo_sesudah, waktu_transaksi, NULL FROM transaksi_lama"
        )
        connection.execute("DROP TABLE transaksi_lama")
        connection.execute(INDEX_SQL)
        connection.commit()
    except Exception:
        connection.rollback()
        raise


def _seed_demo_accounts(connection):
    for nama, nomor_rekening, pin, saldo in DEMO_ACCOUNTS:
        exists = connection.execute(
            "SELECT 1 FROM nasabah WHERE nomor_rekening = ?", (nomor_rekening,)
        ).fetchone()
        if exists is None:
            connection.execute(
                "INSERT INTO nasabah (nama, nomor_rekening, pin_hash, saldo) VALUES (?, ?, ?, ?)",
                (nama, nomor_rekening, _hash_pin(pin), saldo),
            )


def authenticate(account, pin):
    """Kembalikan data nasabah jika kredensial cocok, altrimenti None."""
    if not isinstance(account, str) or not isinstance(pin, str):
        return None
    account = account.strip()
    if not account or not pin:
        return None
    with closing(_connect()) as connection:
        customer = connection.execute(
            "SELECT id, nama, nomor_rekening, pin_hash, saldo FROM nasabah WHERE nomor_rekening = ?",
            (account,),
        ).fetchone()
    if customer and _verify_pin(pin, customer["pin_hash"]):
        return {"id": customer["id"], "nama": customer["nama"],
                "nomor_rekening": customer["nomor_rekening"], "saldo": customer["saldo"]}
    return None


def create_account(nama, nomor_rekening, pin, saldo_awal=0):
    nama = str(nama or "").strip()
    nomor_rekening = str(nomor_rekening or "").strip()
    if not nama:
        raise ValueError("Nama tidak boleh kosong.")
    if len(nama) > 50:
        raise ValueError("Nama maksimal 50 karakter.")
    if not nomor_rekening.isdigit() or not (6 <= len(nomor_rekening) <= 10):
        raise ValueError("Nomor rekening harus 6-10 digit angka.")
    validate_pin(pin)
    if isinstance(saldo_awal, bool) or not isinstance(saldo_awal, int) or saldo_awal < 0:
        raise ValueError("Saldo awal tidak valid.")
    with closing(_connect()) as connection:
        try:
            connection.execute(
                "INSERT INTO nasabah (nama, nomor_rekening, pin_hash, saldo) VALUES (?, ?, ?, ?)",
                (nama, nomor_rekening, _hash_pin(pin), saldo_awal),
            )
            connection.commit()
        except sqlite3.IntegrityError as error:
            connection.rollback()
            raise ValueError("Nomor rekening sudah terdaftar.") from error
    return {"nama": nama, "nomor_rekening": nomor_rekening, "saldo": saldo_awal}


def change_pin(account, old_pin, new_pin):
    account = str(account).strip()
    if authenticate(account, old_pin) is None:
        raise ValueError("PIN lama salah.")
    validate_pin(new_pin)
    if old_pin == new_pin:
        raise ValueError("PIN baru harus berbeda dari PIN lama.")
    with closing(_connect()) as connection:
        connection.execute(
            "UPDATE nasabah SET pin_hash = ? WHERE nomor_rekening = ?",
            (_hash_pin(new_pin), account),
        )
        connection.commit()


def get_balance(account):
    with closing(_connect()) as connection:
        row = connection.execute("SELECT saldo FROM nasabah WHERE nomor_rekening = ?", (account,)).fetchone()
    if row is None:
        raise ValueError("Nasabah tidak ditemukan.")
    return row["saldo"]


def get_account_name(account):
    """Nama pemilik rekening, atau None jika rekening tidak ada."""
    account = str(account or "").strip()
    with closing(_connect()) as connection:
        row = connection.execute(
            "SELECT nama FROM nasabah WHERE nomor_rekening = ?", (account,)
        ).fetchone()
    return row["nama"] if row else None


def get_daily_withdrawal_used(account):
    """Total tarik tunai dan transfer keluar hari ini untuk rekening."""
    with closing(_connect()) as connection:
        return _today_withdrawal_total(connection, str(account or "").strip())


def _today_withdrawal_total(connection, account):
    today = datetime.now().astimezone().date().isoformat()
    row = connection.execute(
        "SELECT COALESCE(SUM(jumlah), 0) FROM transaksi "
        "WHERE nomor_rekening = ? "
        "AND jenis_transaksi IN ('TARIK', 'TRANSFER_KELUAR') "
        "AND substr(waktu_transaksi, 1, 10) = ?",
        (account, today),
    ).fetchone()
    return row[0]


def _check_daily_limit(connection, account, amount):
    if _today_withdrawal_total(connection, account) + amount > DAILY_WITHDRAWAL_LIMIT:
        raise ValueError(f"Melebihi limit tarik harian {rupiah(DAILY_WITHDRAWAL_LIMIT)}.")


def record_transaction(account, kind, amount):
    """Simpan setor/tarik dan saldo secara atomik; kembalikan struk sebagai dict."""
    if kind not in ("SETOR", "TARIK"):
        raise ValueError("Jenis transaksi tidak dikenal.")
    validate_amount(kind, amount)

    connection = _connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        customer = connection.execute(
            "SELECT saldo FROM nasabah WHERE nomor_rekening = ?", (account,)
        ).fetchone()
        if customer is None:
            raise ValueError("Nasabah tidak ditemukan.")
        before = customer["saldo"]
        after = before + amount if kind == "SETOR" else before - amount
        if after < 0:
            raise ValueError("Saldo tidak mencukupi.")
        if kind == "TARIK":
            _check_daily_limit(connection, account, amount)
        connection.execute("UPDATE nasabah SET saldo = ? WHERE nomor_rekening = ?", (after, account))
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        cursor = connection.execute(
            "INSERT INTO transaksi (nomor_rekening, jenis_transaksi, jumlah, saldo_sebelum, saldo_sesudah, waktu_transaksi) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (account, kind, amount, before, after, now),
        )
        connection.commit()
        return {"id": cursor.lastrowid, "nomor_rekening": account, "jenis_transaksi": kind,
                "jumlah": amount, "saldo_sebelum": before, "saldo_sesudah": after,
                "waktu_transaksi": now}
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def transfer(from_account, to_account, amount):
    """Pindahkan saldo antar rekening secara atomik."""
    from_account = str(from_account).strip()
    to_account = str(to_account).strip()
    if from_account == to_account:
        raise ValueError("Rekening tujuan harus berbeda.")
    validate_amount("TRANSFER", amount)

    connection = _connect()
    try:
        connection.execute("BEGIN IMMEDIATE")
        sender = connection.execute(
            "SELECT saldo FROM nasabah WHERE nomor_rekening = ?", (from_account,)
        ).fetchone()
        if sender is None:
            raise ValueError("Rekening sumber tidak ditemukan.")
        recipient = connection.execute(
            "SELECT nama, saldo FROM nasabah WHERE nomor_rekening = ?", (to_account,)
        ).fetchone()
        if recipient is None:
            raise ValueError("Rekening tujuan tidak ditemukan.")
        before = sender["saldo"]
        if before < amount:
            raise ValueError("Saldo tidak mencukupi.")
        _check_daily_limit(connection, from_account, amount)
        after = before - amount
        recipient_before = recipient["saldo"]
        recipient_after = recipient_before + amount
        connection.execute("UPDATE nasabah SET saldo = ? WHERE nomor_rekening = ?", (after, from_account))
        connection.execute("UPDATE nasabah SET saldo = ? WHERE nomor_rekening = ?", (recipient_after, to_account))
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        cursor = connection.execute(
            "INSERT INTO transaksi (nomor_rekening, jenis_transaksi, jumlah, saldo_sebelum, saldo_sesudah, waktu_transaksi, lawan_rekening) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (from_account, "TRANSFER_KELUAR", amount, before, after, now, to_account),
        )
        connection.execute(
            "INSERT INTO transaksi (nomor_rekening, jenis_transaksi, jumlah, saldo_sebelum, saldo_sesudah, waktu_transaksi, lawan_rekening) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (to_account, "TRANSFER_MASUK", amount, recipient_before, recipient_after, now, from_account),
        )
        connection.commit()
        return {"id": cursor.lastrowid, "nomor_rekening": from_account,
                "jenis_transaksi": "TRANSFER", "jumlah": amount,
                "saldo_sebelum": before, "saldo_sesudah": after,
                "waktu_transaksi": now, "rekening_tujuan": to_account,
                "nama_tujuan": recipient["nama"]}
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_history(account, limit=100):
    with closing(_connect()) as connection:
        rows = connection.execute(
            "SELECT id, jenis_transaksi, jumlah, saldo_sebelum, saldo_sesudah, waktu_transaksi, lawan_rekening "
            "FROM transaksi WHERE nomor_rekening = ? ORDER BY id DESC LIMIT ?",
            (account, max(1, min(int(limit), 10_000))),
        ).fetchall()
    return [dict(row) for row in rows]


def export_history_csv(account, path):
    rows = get_history(account, limit=10_000)
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "waktu_transaksi", "jenis_transaksi", "jumlah",
                         "saldo_sebelum", "saldo_sesudah", "lawan_rekening"])
        for row in reversed(rows):
            writer.writerow([row["id"], row["waktu_transaksi"], row["jenis_transaksi"],
                             row["jumlah"], row["saldo_sebelum"], row["saldo_sesudah"],
                             row["lawan_rekening"] or ""])
    return len(rows)
