# ATM ROOT IDN

Simulator ATM untuk demonstrasi tugas pemrograman Python. Proyek menyediakan aplikasi terminal dan aplikasi desktop Tkinter yang berbagi satu database SQLite lokal.

## Latar belakang dan tujuan

Proyek ini mengubah alur ATM sederhana menjadi contoh program yang lebih terstruktur. Tujuannya adalah mempraktikkan input/output, fungsi, validasi, percabangan, perulangan, GUI, SQL, pengujian otomatis, dan pemisahan logika transaksi dari antarmuka.

## Fitur

- Login rekening dan PIN dengan maksimal tiga percobaan per sesi.
- Cek saldo, setor tunai, tarik tunai, transfer antar rekening, konfirmasi transaksi, dan struk bernomor referensi.
- Penarikan wajib kelipatan Rp50.000, saldo tidak boleh negatif, dan limit tarik harian Rp5.000.000.
- Batas nominal Rp5.000.000 per transaksi.
- Buka rekening baru dengan saldo awal Rp0.
- Ganti PIN dengan validasi PIN lama.
- Riwayat transaksi tersimpan dan tersedia di CLI maupun GUI, termasuk rekening lawan untuk transfer.
- Filter riwayat Masuk/Keluar di GUI dan ekspor CSV dari CLI maupun GUI.
- Sesi GUI berakhir otomatis setelah 5 menit tanpa aktivitas, dengan pemberitahuan di layar masuk.
- Database serta akun demo dibuat otomatis tanpa mengatur ulang saldo saat aplikasi dibuka kembali.
- PIN disimpan menggunakan PBKDF2-HMAC-SHA256 dengan salt acak; PIN tidak masuk riwayat.
- Database lama dimigrasikan otomatis agar riwayat dan saldo tetap terbaca.

## Arah desain antarmuka

Aplikasi desktop memakai bahasa visual **mobile banking modern** dengan identitas sendiri, bukan tiruan produk bank tertentu.

- **Dials:** ENERGY 2 / RHYTHM 2 / MOTION 1. Antarmuka tenang, tetapi tetap punya satu fokus kuat per layar dan pergantian komposisi antara layar masuk, dashboard, riwayat, dan lembar transaksi. Gerak dibatasi pada hover, tekan, dan focus ring.
- **Palet:** hijau pinus `#0D4A3F` untuk kepercayaan dan fokus saldo, kertas krem `#F4F1EA` untuk kehangatan yang tidak steril, amber `#C98A2E` sebagai aksen identitas dan focus ring. Putih kartu dan abu hangat melengkapi netral.
- **Tipografi:** Segoe UI karena tersedia native di Windows, tajam pada layar biasa maupun DPI tinggi, dan ramah untuk teks Indonesia. Angka saldo memakai ukuran besar dengan bobot tebal.
- **Komposisi:** kartu saldo adalah fokus utama, diikuti empat aksi cepat, transaksi terakhir, lalu informasi rekening dan keamanan di sisi kanan. Pola ini mengikuti kebiasaan aplikasi bank: saldo dulu, aksi berikutnya, detail terakhir.
- **Kartu dan garis:** kartu memakai sudut membulat, border tipis, dan tanpa bayangan. Hierarki dibangun dari kontras warna dan ruang, bukan efek dekoratif.
- **Ikon:** ikon garis digambar langsung di `ui_kit.py` (tarik, setor, transfer, riwayat, kunci, salin, unduh). Tidak memakai pustaka ikon atau aset pihak ketiga.
- **Motif identitas:** lingkaran konsentris pada panel masuk dan lingkaran ikon pada state kosong, menggemakan gagasan "root" tanpa membuat logo gambar. Wordmark memakai teks `ROOT IDN`.
- **Tema:** satu tema terang karena kertas krem dan hijau pinus adalah identitas produk; tidak ada toggle tema yang setengah jadi.
- **Aksesibilitas:** kontras teks utama minimal 4.5:1 (misalnya MUTED `#5D6A64` di PAPER 5.02:1 dan di CARD 5.66:1), focus ring terlihat pada tombol dan kolom isian, seluruh kontrol dapat dicapai dengan Tab, Enter/Space mengaktifkan tombol, dan Escape menutup lembar transaksi.

Rincian token warna, ukuran huruf, dan radius ada di `theme.py`; widget yang dipakai ulang ada di `ui_kit.py`.

## Teknologi dan struktur

Hanya menggunakan pustaka standar Python: `sqlite3`, `hashlib`, `csv`, `unittest`, dan `tkinter` beserta modul pendukung. Tidak ada dependensi pihak ketiga, sehingga `requirements.txt` tidak diperlukan. Proyek diuji pada Python 3.14 dan Tk 9.0 di Windows; Python 3.8 atau lebih baru disarankan.

```text
ATM_ROOT_IDN/
├── database.py
├── utils.py
├── theme.py          # token warna, huruf, jarak, gaya ttk
├── ui_kit.py         # tombol, kartu, kolom isian, chip, sheet, toast, ikon
├── atm_terminal.py
├── atm_gui.py
├── tests/
│   ├── __init__.py
│   ├── test_database.py
│   └── test_utils.py
├── atm_root_idn.db   # dibuat otomatis saat aplikasi dijalankan
└── README.md
```

Database berada di folder yang sama dengan `database.py`. `utils.py` menyimpan format rupiah, parsing nominal, format waktu, sapaan, inisial, dan label jenis transaksi agar kedua antarmuka konsisten.

## Database

`nasabah` menyimpan id, nama, nomor rekening unik, hash PIN, dan saldo integer rupiah dengan batas saldo nonnegatif. `transaksi` menyimpan id, rekening, jenis (`SETOR`, `TARIK`, `TRANSFER_KELUAR`, `TRANSFER_MASUK`), jumlah, saldo sebelum/sesudah, waktu, dan `lawan_rekening` untuk transfer.

Setiap setor/tarik/transfer memakai parameterized SQL serta transaksi SQLite `BEGIN IMMEDIATE`; pembaruan saldo dan pencatatan riwayat di-commit atau di-rollback bersama. Database memakai mode WAL agar CLI dan GUI dapat membaca/menulis bergantian dengan lebih nyaman.

Jika file database lama masih memakai skema awal, `initialize_database()` memigrasikan tabel `transaksi` tanpa menghapus riwayat. Untuk memulai dari nol, hapus `atm_root_idn.db` (backup `atm_root_idn.db.bak` boleh dipertahankan).

## Cara Menjalankan Project

Project ini dibuat untuk memenuhi tugas mata kuliah **Pemrograman Python**. Aplikasi dapat dijalankan dalam dua mode, yaitu aplikasi terminal (CLI) dan aplikasi desktop (GUI) menggunakan Tkinter.

### 1. Persyaratan

Pastikan perangkat sudah memiliki:

- **Python 3.8 atau lebih baru**.
- **Tkinter**, khusus jika ingin menjalankan aplikasi desktop. Pada instalasi Python Windows dari python.org, Tkinter biasanya sudah tersedia.
- **Git**, jika ingin mengunduh project menggunakan perintah `git clone`.

Project ini hanya menggunakan pustaka bawaan Python, sehingga **tidak perlu menjalankan `pip install` dan tidak membutuhkan `requirements.txt`**.

Periksa instalasi Python melalui terminal:

```bash
python --version
```

Jika perintah `python` tidak dikenali di Windows, coba:

```powershell
py --version
```

### 2. Download Project

Ada dua cara untuk mendapatkan project ini.

**Cara A: Clone menggunakan Git**

Buka Terminal, PowerShell, atau terminal VS Code, lalu jalankan:

```bash
git clone https://github.com/reyyzshelby/ATMRoot_MarioAP.git
cd ATMRoot_MarioAP
```

**Cara B: Download ZIP**

1. Buka repository [ATMRoot_MarioAP](https://github.com/reyyzshelby/ATMRoot_MarioAP).
2. Klik tombol **Code**, lalu pilih **Download ZIP**.
3. Ekstrak file ZIP.
4. Buka folder hasil ekstraksi melalui VS Code atau terminal.

### 3. Jalankan Aplikasi

Pastikan terminal sudah berada di folder utama project, yaitu folder yang berisi file `atm_terminal.py` dan `atm_gui.py`.

**A. Aplikasi Terminal (CLI)**

Jalankan perintah berikut:

```bash
python atm_terminal.py
```

Aplikasi ATM akan berjalan melalui terminal. Ikuti instruksi dan pilihan menu yang ditampilkan.

Jika menggunakan launcher Python Windows, perintah berikut juga dapat digunakan:

```powershell
py atm_terminal.py
```

**B. Aplikasi Desktop (GUI)**

Untuk menjalankan aplikasi dengan tampilan desktop Tkinter:

```bash
python atm_gui.py
```

Atau pada Windows:

```powershell
py atm_gui.py
```

Jendela aplikasi ATM ROOT IDN akan terbuka. Pastikan instalasi Python yang digunakan sudah menyertakan Tkinter.

> **Catatan:** Aplikasi CLI dan GUI menggunakan database SQLite yang sama, yaitu `atm_root_idn.db`. Menjalankan salah satu aplikasi tidak membuat database terpisah. Data rekening dan transaksi akan tetap tersimpan ketika aplikasi ditutup, lalu dibuka kembali.

### 4. Akun Demo

Gunakan salah satu akun berikut untuk mencoba aplikasi:

| Nama | Nomor Rekening | PIN | Saldo Awal |
|------|----------------|-----|------------|
| Andi | `123456` | `1234` | Rp1.200.000 |
| Budi | `654321` | `4321` | Rp500.000 |

Saldo akun demo tidak di-reset setiap kali aplikasi dijalankan. Untuk mencoba fitur transfer, gunakan rekening Budi sebagai rekening tujuan ketika login menggunakan akun Andi, atau sebaliknya.

Pengguna juga dapat membuat rekening baru melalui tombol **Buka rekening baru** pada GUI atau dengan memasukkan `0` pada prompt nomor rekening di aplikasi terminal. Rekening baru memiliki saldo awal Rp0.

### 5. Menjalankan Pengujian Otomatis

Project ini menyediakan unit test untuk memeriksa fungsi database dan utilitas. Jalankan perintah berikut dari folder utama project:

```bash
python -m unittest discover -s tests -t . -v
```

Jika menggunakan launcher Python Windows:

```powershell
py -m unittest discover -s tests -t . -v
```

Pengujian menggunakan database sementara sehingga tidak mengubah database utama `atm_root_idn.db`.

## Alur antarmuka desktop

1. **Layar masuk:** panel identitas di kiri, formulir di kanan, akun demo sekali klik, dan tombol angka opsional saat jendela cukup lebar. Pesan sesi berakhir atau login terkunci tampil sebagai banner di dalam formulir, bukan dialog terpisah.
2. **Dashboard:** kartu saldo dengan limit harian, tombol salin rekening, empat aksi cepat, transaksi terakhir, informasi rekening, dan kartu keamanan.
3. **Lembar transaksi:** tarik, setor, transfer, dan ganti PIN dibuka sebagai lembar terfokus dengan alur isi data, periksa, lalu hasil. Transfer menampilkan nama penerima sebelum konfirmasi.
4. **Riwayat:** daftar transaksi terbaru dengan filter Semua/Masuk/Keluar, unduh CSV, serta state kosong, memuat, dan gagal.
5. **Sesi:** hitung mundur terlihat di bilah atas. Setelah 5 menit tanpa aktivitas, layar masuk kembali muncul dengan penjelasan, dan data tetap tersimpan.

## Pengujian otomatis

Jalankan dari folder proyek:

```powershell
python -m unittest discover -s tests -t . -v
```

Test memakai database sementara, sehingga tidak mengubah `atm_root_idn.db`. Cakupannya: login, setor/tarik, validasi nominal, rollback, limit harian, transfer, ganti PIN, pembuatan rekening, urutan riwayat, ekspor CSV, utilitas format, helper nama rekening dan limit harian, serta migrasi skema lama.

## Skenario pengujian manual

1. Login dengan akun demo; lalu uji PIN salah dan rekening tidak dikenal (tiga percobaan).
2. Cek saldo, setor Rp100.000, dan tarik Rp50.000; pastikan struk dan saldo sesuai.
3. Coba tarik melebihi saldo, tarik nominal bukan kelipatan Rp50.000, dan nominal di atas Rp5.000.000.
4. Batalkan konfirmasi; saldo serta riwayat harus tetap sama.
5. Uji input huruf, nol, nominal negatif, dan format `Rp 50.000`.
6. Transfer ke Budi (`654321`); cek saldo dan riwayat kedua rekening. Coba juga rekening sendiri dan rekening tidak dikenal.
7. Ganti PIN; pastikan PIN lama gagal dan PIN baru berhasil.
8. Buka rekening baru; pastikan saldo awal Rp0 dan rekening bisa login.
9. Buka riwayat; uji filter Masuk/Keluar, ekspor CSV, dan periksa isinya.
10. Tutup aplikasi dan jalankan kembali untuk memastikan data menetap.
11. Setor dari CLI, cek GUI; tarik dari GUI, cek CLI. Kedua aplikasi mengakses database yang sama dan saldo GUI ikut diperbarui otomatis.
12. Diamkan GUI selama 5 menit; pastikan sesi berakhir otomatis.
13. Tab melalui formulir dan tombol; pastikan focus ring terlihat dan Enter/Space bekerja. Tekan Escape pada lembar transaksi.
14. Perkecil jendela sampai ukuran minimum; pastikan tidak ada teks terpotong dan tombol angka disembunyikan saat ruang tidak cukup.

## Konsep Python yang diterapkan

Variabel menyimpan teks rekening, pilihan, dan nominal integer; `input`/`print` membentuk I/O terminal. `if`/`elif`/`else` memilih menu dan memvalidasi, sementara `while` menjaga menu tetap berjalan dan `for` membatasi login. Fungsi `def` memiliki parameter dan nilai kembali. `try-except` menangani input tidak valid dan error database. `import` memisahkan modul database, utilitas, pengujian, dan antarmuka. Tkinter/ttk membuat GUI, sedangkan SQLite menjalankan operasi CRUD: membuat/membaca data, memperbarui saldo, dan menambahkan transaksi. Logika autentikasi, validasi nominal, saldo, transfer, serta transaksi dipusatkan pada `database.py` agar kedua UI konsisten. `unittest` memverifikasi perilaku tersebut secara otomatis.

## Bahan presentasi singkat

"ATM ROOT IDN memiliki dua antarmuka, terminal dan Tkinter, tetapi menggunakan satu database SQLite. Modul database mengelola autentikasi, validasi, transfer, dan transaksi atomik agar saldo dan riwayat tidak berbeda. Saya menerapkan fungsi, percabangan, perulangan, validasi, exception handling, SQL berparameter, hash PIN, migrasi skema, dan pengujian otomatis. Antarmuka desktop memakai widget Tkinter khusus untuk kartu saldo, lembar transaksi, filter riwayat, toast, dan focus ring. Untuk demonstrasi, saya akan login, setor/tarik, transfer ke rekening kedua, mengganti PIN, mengekspor riwayat CSV, lalu menunjukkan bahwa data yang sama tampak pada aplikasi lainnya."

## Keterbatasan

Ini simulator pendidikan, bukan sistem perbankan produksi. PIN demo diketahui umum; hash PIN tidak menggantikan kontrol akses sistem operasi, enkripsi database, audit keamanan, atau perlindungan jaringan. Tidak ada pemulihan PIN, verifikasi identitas, atau enkripsi database. Penguncian login hanya berlaku selama sesi aplikasi; auto-logout hanya diterapkan di GUI. Database lokal cocok untuk satu mesin, bukan untuk banyak pengguna atau akses jaringan.
#
