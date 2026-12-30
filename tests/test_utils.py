"""Pengujian utilitas format dan parsing."""

import unittest
from datetime import datetime

import utils


class UtilsTests(unittest.TestCase):
    def test_rupiah(self):
        self.assertEqual(utils.rupiah(1_200_000), "Rp1.200.000")
        self.assertEqual(utils.rupiah(0), "Rp0")

    def test_parse_amount(self):
        self.assertEqual(utils.parse_amount("50.000"), 50_000)
        self.assertEqual(utils.parse_amount("Rp 50.000"), 50_000)
        self.assertEqual(utils.parse_amount("Rp. 1.200.000"), 1_200_000)
        self.assertEqual(utils.parse_amount("50,000"), 50_000)
        self.assertEqual(utils.parse_amount(" 50000 "), 50_000)
        self.assertEqual(utils.parse_amount("-50.000"), -50_000)

    def test_parse_amount_rejects_invalid(self):
        for text in ("", "abc", "1.5", "50.000,00", "Rp"):
            with self.assertRaises(ValueError):
                utils.parse_amount(text)

    def test_format_waktu(self):
        self.assertEqual(utils.format_waktu("2026-12-15T14:03:22+07:00"), "15-12-2026 14:03")
        self.assertEqual(utils.format_waktu("bukan tanggal"), "bukan tanggal")

    def test_jenis_label(self):
        self.assertEqual(utils.jenis_label("TRANSFER_KELUAR"), "TRANSFER KELUAR")
        self.assertEqual(utils.jenis_label("LAIN"), "LAIN")

    def test_tanggal_indonesia(self):
        moment = datetime(2026, 12, 15, 14, 3)
        self.assertEqual(utils.tanggal_indonesia(moment), "Selasa, 15 Desember 2026")
        self.assertEqual(utils.format_waktu_ringkas(moment.isoformat()), "15 Des 2026, 14:03")

    def test_sapaan_dan_inisial(self):
        self.assertEqual(utils.sapaan(datetime(2026, 12, 15, 8, 0)), "Selamat pagi")
        self.assertEqual(utils.sapaan(datetime(2026, 12, 15, 13, 0)), "Selamat siang")
        self.assertEqual(utils.sapaan(datetime(2026, 12, 15, 17, 0)), "Selamat sore")
        self.assertEqual(utils.sapaan(datetime(2026, 12, 15, 21, 0)), "Selamat malam")
        self.assertEqual(utils.inisial("Andi Pratama"), "AP")
        self.assertEqual(utils.inisial("Budi"), "B")
        self.assertEqual(utils.inisial(""), "?")


if __name__ == "__main__":
    unittest.main()
