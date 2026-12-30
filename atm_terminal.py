"""ATM ROOT IDN versi terminal."""

import sys
from pathlib import Path

import database
import utils

WIDTH = 52
LINE = "-" * WIDTH


def _rule(char="="):
    print(char * WIDTH)


def _header(title):
    print()
    _rule()
    print(f"  {title}")
    _rule()


def _confirm(prompt):
    answer = input(f"{prompt} (y/N): ").strip().lower()
    return answer in ("y", "ya")


def _is_console_input():
    try:
        import ctypes
        import msvcrt
        handle = msvcrt.get_osfhandle(sys.stdin.fileno())
    except (AttributeError, OSError, ValueError):
        return False
    mode = ctypes.c_uint32()
    return bool(ctypes.windll.kernel32.GetConsoleMode(ctypes.c_void_p(handle), ctypes.byref(mode)))


def _read_masked(prompt, read_char):
    sys.stdout.write(prompt)
    sys.stdout.flush()
    pin = ""
    while True:
        char = read_char()
        if char in ("\r", "\n"):
            break
        if char == "\x03":
            raise KeyboardInterrupt
        if char in ("\b", "\x7f"):
            if pin:
                pin = pin[:-1]
                sys.stdout.write("\b \b")
        elif char:
            pin += char
            sys.stdout.write("*")
        sys.stdout.flush()
    sys.stdout.write("\n")
    sys.stdout.flush()
    return pin.strip()


def _windows_key():
    import msvcrt

    char = msvcrt.getwch()
    if char in ("\x00", "\xe0"):
        msvcrt.getwch()
        return ""
    return char


def _read_pin_posix(prompt):
    import termios
    import tty

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        return _read_masked(prompt, lambda: sys.stdin.read(1))
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def _read_pin(prompt):
    interactive = sys.stdin.isatty() and (sys.platform != "win32" or _is_console_input())
    if not interactive:
        return input(prompt).strip()
    if sys.platform == "win32":
        return _read_masked(prompt, _windows_key)
    return _read_pin_posix(prompt)


def login():
    attempts = 0
    print()
    _rule()
    print("  ATM ROOT IDN  |  SIMULATOR")
    print(f"  {utils.tanggal_indonesia()}")
    _rule()
    while attempts < 3:
        print()
        account = input("Nomor rekening (0 = buka rekening baru): ").strip()
        if account == "0":
            register()
            continue
        if not account:
            print("Nomor rekening belum diisi.")
            continue
        pin = _read_pin("PIN: ")
        if not pin:
            print("PIN belum diisi.")
            continue
        try:
            customer = database.authenticate(account, pin)
        except database.DatabaseError as error:
            print(f"Database tidak bisa dibaca: {error}")
            return None
        if customer:
            print()
            print(f"{utils.sapaan()}, {customer['nama']}. Selamat datang.")
            print(f"Rekening {customer['nomor_rekening']} siap dipakai.")
            return customer
        attempts += 1
        remaining = 3 - attempts
        print("Nomor rekening atau PIN salah.")
        if remaining:
            print(f"Sisa percobaan: {remaining}.")
    print("Terlalu banyak percobaan. Program dihentikan.")
    return None


def register():
    _header("BUKA REKENING BARU")
    nama = input("Nama lengkap       : ").strip()
    nomor = input("Nomor rekening     : ").strip()
    pin = _read_pin("PIN baru (4-6 digit): ")
    konfirmasi = _read_pin("Ulangi PIN baru    : ")
    if pin != konfirmasi:
        print("PIN tidak sama. Rekening belum dibuat.")
        return
    try:
        rekening = database.create_account(nama, nomor, pin)
    except (ValueError, database.DatabaseError) as error:
        print(f"Gagal membuat rekening: {error}")
        return
    print()
    print(f"Rekening {rekening['nomor_rekening']} atas nama {rekening['nama']} dibuat.")
    print("Saldo awal Rp0. Masuk dengan rekening dan PIN tadi untuk mulai.")


def _limit_summary(account):
    used = database.get_daily_withdrawal_used(account)
    remaining = max(0, database.DAILY_WITHDRAWAL_LIMIT - used)
    return used, remaining


def show_balance(account):
    _header("SALDO DAN LIMIT")
    try:
        saldo = database.get_balance(account)
        used, remaining = _limit_summary(account)
    except (ValueError, database.DatabaseError) as error:
        print(f"Gagal membaca saldo: {error}")
        return
    print(f"Saldo tersedia       : {utils.rupiah(saldo)}")
    print(f"Limit tarik hari ini : {utils.rupiah(database.DAILY_WITHDRAWAL_LIMIT)}")
    print(f"Sudah terpakai       : {utils.rupiah(used)}")
    print(f"Sisa limit           : {utils.rupiah(remaining)}")


def read_amount(kind, label="Nominal"):
    while True:
        raw = input(f"{label} (contoh: 50.000, kosong = batal): ").strip()
        if not raw:
            print("Transaksi dibatalkan.")
            return None
        try:
            amount = utils.parse_amount(raw)
            database.validate_amount(kind, amount)
            return amount
        except ValueError as error:
            print(f"{error} Coba lagi.")


def print_receipt(receipt):
    print()
    _rule()
    print("  STRUK ATM ROOT IDN")
    _rule()
    if receipt.get("rekening_tujuan"):
        print(f"  Tujuan      : {receipt.get('nama_tujuan', '')} "
              f"({receipt['rekening_tujuan']})")
    print(f"  Rekening    : {receipt['nomor_rekening']}")
    print(f"  Jenis       : {utils.jenis_label(receipt['jenis_transaksi'])}")
    print(f"  Nominal     : {utils.rupiah(receipt['jumlah'])}")
    print(f"  Saldo awal  : {utils.rupiah(receipt['saldo_sebelum'])}")
    print(f"  Saldo akhir : {utils.rupiah(receipt['saldo_sesudah'])}")
    print(f"  Waktu       : {utils.format_waktu_ringkas(receipt['waktu_transaksi'])}")
    print(f"  Referensi   : #{receipt['id']}")
    _rule()


def transact(account, kind):
    action = "Setor" if kind == "SETOR" else "Tarik"
    _header(f"{action.upper()} TUNAI")
    amount = read_amount(kind)
    if amount is None:
        return
    if kind == "TARIK":
        try:
            saldo = database.get_balance(account)
            _used, remaining = _limit_summary(account)
        except (ValueError, database.DatabaseError) as error:
            print(f"Gagal membaca saldo: {error}")
            return
        if amount > saldo:
            print(f"Saldo tidak mencukupi. Saldo tersedia {utils.rupiah(saldo)}.")
            return
        if amount > remaining:
            print(f"Melebihi limit tarik harian. Sisa limit {utils.rupiah(remaining)}.")
            return
        print(f"Saldo setelah tarik: {utils.rupiah(saldo - amount)}")
    if not _confirm(f"Konfirmasi {action.lower()} {utils.rupiah(amount)}?"):
        print("Transaksi dibatalkan. Saldo tidak berubah.")
        return
    try:
        receipt = database.record_transaction(account, kind, amount)
    except (ValueError, database.DatabaseError) as error:
        print(f"Transaksi gagal: {error}")
        return
    print_receipt(receipt)


def _read_target(account):
    while True:
        target = input("Nomor rekening tujuan (kosong = batal): ").strip()
        if not target:
            print("Transfer dibatalkan.")
            return None
        if target == account:
            print("Rekening tujuan harus berbeda dari rekening Anda.")
            continue
        try:
            name = database.get_account_name(target)
        except database.DatabaseError as error:
            print(f"Gagal membaca rekening tujuan: {error}")
            return None
        if name is None:
            print("Rekening tujuan tidak ditemukan. Periksa lagi nomornya.")
            continue
        print(f"Tujuan: {name} ({target})")
        return target


def transfer(account):
    _header("TRANSFER")
    target = _read_target(account)
    if target is None:
        return
    amount = read_amount("TRANSFER")
    if amount is None:
        return
    try:
        saldo = database.get_balance(account)
        _used, remaining = _limit_summary(account)
        name = database.get_account_name(target) or target
    except (ValueError, database.DatabaseError) as error:
        print(f"Gagal membaca data rekening: {error}")
        return
    if amount > saldo:
        print(f"Saldo tidak mencukupi. Saldo tersedia {utils.rupiah(saldo)}.")
        return
    if amount > remaining:
        print(f"Melebihi limit tarik harian. Sisa limit {utils.rupiah(remaining)}.")
        return
    print()
    print(f"Tujuan        : {name} ({target})")
    print(f"Nominal       : {utils.rupiah(amount)}")
    print("Biaya         : Rp0")
    print(f"Saldo setelah : {utils.rupiah(saldo - amount)}")
    if not _confirm(f"Konfirmasi transfer {utils.rupiah(amount)} ke {target}?"):
        print("Transfer dibatalkan. Saldo tidak berubah.")
        return
    try:
        receipt = database.transfer(account, target, amount)
    except (ValueError, database.DatabaseError) as error:
        print(f"Transfer gagal: {error}")
        return
    print_receipt(receipt)


def show_history(account):
    _header("RIWAYAT TRANSAKSI")
    try:
        rows = database.get_history(account)
    except database.DatabaseError as error:
        print(f"Gagal membaca riwayat: {error}")
        return
    if not rows:
        print("Belum ada transaksi.")
        print("Transaksi pertama Anda akan muncul di sini.")
        return
    print(f"{'No':>3}  {'Waktu':<18}  {'Jenis':<16} {'Nominal':>12} {'Saldo':>13}")
    print(LINE)
    for index, row in enumerate(rows, start=1):
        print(f"{index:>3}  {utils.format_waktu_ringkas(row['waktu_transaksi']):<18}  "
              f"{utils.jenis_label(row['jenis_transaksi']):<16} "
              f"{utils.rupiah(row['jumlah']):>12} "
              f"{utils.rupiah(row['saldo_sesudah']):>13}")
        if row["lawan_rekening"]:
            print(f"     Lawan rekening: {row['lawan_rekening']}")
    print(LINE)
    print(f"{len(rows)} transaksi, terbaru di atas.")


def change_pin(account):
    _header("GANTI PIN")
    old_pin = _read_pin("PIN lama   : ")
    new_pin = _read_pin("PIN baru   : ")
    ulangi = _read_pin("Ulangi PIN : ")
    if new_pin != ulangi:
        print("PIN baru tidak sama. PIN belum diubah.")
        return
    try:
        database.change_pin(account, old_pin, new_pin)
    except (ValueError, database.DatabaseError) as error:
        print(f"Gagal mengganti PIN: {error}")
        return
    print("PIN berhasil diubah. Gunakan PIN baru saat login berikutnya.")


def export_history(account):
    _header("EKSPOR RIWAYAT")
    path = Path(f"riwayat_{account}.csv")
    try:
        jumlah = database.export_history_csv(account, path)
    except (OSError, database.DatabaseError) as error:
        print(f"Gagal mengekspor riwayat: {error}")
        return
    print(f"{jumlah} transaksi diekspor ke:")
    print(path.resolve())


def show_menu(customer):
    account = customer["nomor_rekening"]
    try:
        saldo = utils.rupiah(database.get_balance(account))
        _used, remaining = _limit_summary(account)
    except (ValueError, database.DatabaseError):
        saldo = "tidak tersedia"
        remaining = 0
    print()
    _rule()
    print(f"  {customer['nama']}  |  Rekening {account}")
    print(f"  Saldo {saldo}  |  Sisa limit tarik {utils.rupiah(remaining)}")
    _rule()
    print("  1. Cek saldo dan limit")
    print("  2. Tarik tunai")
    print("  3. Setor tunai")
    print("  4. Transfer")
    print("  5. Riwayat transaksi")
    print("  6. Ganti PIN")
    print("  7. Ekspor riwayat ke CSV")
    print("  8. Keluar")
    return input("Pilih menu (1-8): ").strip()


def main():
    try:
        database.initialize_database()
    except database.DatabaseError as error:
        print(f"Gagal menyiapkan database: {error}")
        return
    customer = login()
    if customer is None:
        return
    account = customer["nomor_rekening"]
    actions = {
        "1": lambda: show_balance(account),
        "2": lambda: transact(account, "TARIK"),
        "3": lambda: transact(account, "SETOR"),
        "4": lambda: transfer(account),
        "5": lambda: show_history(account),
        "6": lambda: change_pin(account),
        "7": lambda: export_history(account),
    }
    while True:
        try:
            choice = show_menu(customer)
        except (ValueError, database.DatabaseError) as error:
            print(f"Terjadi kesalahan: {error}")
            continue
        if choice == "8":
            print()
            print("Terima kasih telah menggunakan ATM ROOT IDN.")
            print("Sesi ditutup. Data Anda tetap tersimpan.")
            break
        action = actions.get(choice)
        if action is None:
            print("Pilihan tidak tersedia. Masukkan angka 1-8.")
            continue
        try:
            action()
        except (ValueError, database.DatabaseError) as error:
            print(f"Terjadi kesalahan: {error}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nTerima kasih telah menggunakan ATM ROOT IDN.")
