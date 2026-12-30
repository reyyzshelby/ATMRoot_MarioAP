"""Utilitas format dan parsing yang dipakai CLI dan GUI."""

import re
from datetime import datetime

_AMOUNT_PATTERN = re.compile(r"^-?(?:\d+|\d{1,3}(?:[.,]\d{3})+)$")
_RP_PREFIX = re.compile(r"^rp\.?\s*", re.IGNORECASE)

JENIS_LABEL = {
    "SETOR": "SETOR",
    "TARIK": "TARIK",
    "TRANSFER": "TRANSFER",
    "TRANSFER_KELUAR": "TRANSFER KELUAR",
    "TRANSFER_MASUK": "TRANSFER MASUK",
}

HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni",
         "Juli", "Agustus", "September", "Oktober", "November", "Desember")
BULAN_RINGKAS = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
                 "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def rupiah(amount):
    return f"Rp{amount:,}".replace(",", ".")


def parse_amount(text):
    """Ubah teks nominal (mis. 'Rp 50.000') menjadi int rupiah."""
    if not isinstance(text, str):
        raise ValueError("Nominal harus berupa angka bulat, misalnya 50.000.")
    cleaned = _RP_PREFIX.sub("", text.strip())
    cleaned = re.sub(r"\s+", "", cleaned)
    if not cleaned or not _AMOUNT_PATTERN.fullmatch(cleaned):
        raise ValueError("Nominal harus berupa angka bulat, misalnya 50.000.")
    return int(cleaned.replace(".", "").replace(",", ""))


def format_waktu(iso_text):
    try:
        return datetime.fromisoformat(iso_text).strftime("%d-%m-%Y %H:%M")
    except (TypeError, ValueError):
        return iso_text


def jenis_label(kind):
    return JENIS_LABEL.get(kind, kind)


def tanggal_indonesia(moment=None):
    moment = moment or datetime.now()
    return f"{HARI[moment.weekday()]}, {moment.day} {BULAN[moment.month - 1]} {moment.year}"


def format_waktu_ringkas(iso_text):
    try:
        moment = datetime.fromisoformat(iso_text)
        return f"{moment.day:02d} {BULAN_RINGKAS[moment.month - 1]} {moment.year}, {moment:%H:%M}"
    except (TypeError, ValueError):
        return iso_text


def sapaan(moment=None):
    hour = (moment or datetime.now()).hour
    if hour < 11:
        return "Selamat pagi"
    if hour < 15:
        return "Selamat siang"
    if hour < 19:
        return "Selamat sore"
    return "Selamat malam"


def inisial(nama):
    parts = [part for part in str(nama or "").split() if part]
    return "".join(part[0] for part in parts[:2]).upper() or "?"
