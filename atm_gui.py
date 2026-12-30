"""ATM ROOT IDN versi desktop menggunakan Tkinter."""

import ctypes
import sys
import time
import tkinter as tk
from datetime import datetime
from tkinter import filedialog

import database
import theme as t
import utils
from ui_kit import (
    ActionCard,
    Button,
    Card,
    Chip,
    EntryField,
    PillLabel,
    ProgressBar,
    ScrollFrame,
    Sheet,
    Toast,
    draw_icon,
)

APP_NAME = "ATM ROOT IDN"
IDLE_SECONDS = 300


def _enable_dpi_awareness():
    """Buat teks tajam di layar Windows dengan skala di atas 100 persen."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except (AttributeError, OSError):
            pass


class ATMApp(tk.Tk):
    def __init__(self):
        _enable_dpi_awareness()
        super().__init__()
        self.tk.call("tk", "scaling", 96 / 72)
        self.title(f"{APP_NAME} | Simulator")
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        width = min(1260, max(1000, screen_width - 160))
        height = min(820, max(680, screen_height - 160))
        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - height) // 2 - 18)
        self.geometry(f"{width}x{height}+{x}+{y}")
        self.minsize(1000, 680)
        self.configure(bg=t.PAPER)
        t.apply_ttk(self)

        self.customer = None
        self.login_attempts = 0
        self.last_activity = time.monotonic()
        self.screen = "login"
        self._sheet = None
        self._session_pill = None
        self._login_locked = False
        self._login_initial_account = ""
        self._login_notice = None
        self._login_right = None
        self._keypad_card = None
        self._keypad_visible = False
        self._keypad_target = None
        self._keypad_target_label = None
        self._account_field = None
        self._pin_field = None
        self._login_error = None
        self._login_button = None
        self._pin_hidden = True

        self._balance_amount = None
        self._balance_status = None
        self._limit_used_label = None
        self._limit_left_label = None
        self._limit_bar = None
        self._info_values = {}
        self._recent_body = None
        self._dashboard_scroll = None
        self._balance_value = None
        self._daily_used = 0
        self._dashboard_loaded = False

        self._history_rows = []
        self._history_filter = "all"
        self._history_chips = {}
        self._history_scroll = None
        self._history_body = None
        self._history_loading = False
        self._history_error = None
        self._export_button = None
        self._history_ready = False

        self.toast = Toast(self)
        self.bind_all("<Any-KeyPress>", self._touch)
        self.bind_all("<Button>", self._touch)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(1000, self._tick_session)
        self.after(6000, self._auto_refresh)
        self.show_login()

    # ------------------------------------------------------------------ dasar

    def _touch(self, _event=None):
        if self.customer is not None:
            self.last_activity = time.monotonic()

    def _on_close(self):
        self.destroy()

    def _close_sheet(self):
        if self._sheet is not None and self._sheet.winfo_exists():
            self._sheet.close()
        self._sheet = None

    def _present_sheet(self, sheet):
        self._close_sheet()
        self._sheet = sheet
        sheet.present()

    def _toast(self, text, kind="default"):
        self.toast.show(text, kind)

    def _reset(self):
        self._close_sheet()
        for child in self.winfo_children():
            if child is not self.toast:
                child.destroy()
        self.toast.place_forget()
        self._session_pill = None
        self._login_right = None
        self._keypad_card = None
        self._keypad_visible = False
        self._account_field = None
        self._pin_field = None
        self._login_error = None
        self._login_button = None
        self._balance_amount = None
        self._balance_status = None
        self._limit_used_label = None
        self._limit_left_label = None
        self._limit_bar = None
        self._info_values = {}
        self._recent_body = None
        self._dashboard_scroll = None
        self._history_scroll = None
        self._history_body = None
        self._history_chips = {}
        self._export_button = None

    def _tick_session(self):
        if self.customer is not None:
            remaining = max(0, IDLE_SECONDS - int(time.monotonic() - self.last_activity))
            if remaining <= 0:
                self._expire_session()
                return
            if self._session_pill is not None and self._session_pill.winfo_exists():
                self._session_pill.set_text(f"Sesi {remaining // 60}:{remaining % 60:02d}")
                if remaining <= 60:
                    self._session_pill.set_colors(bg=t.DANGER_BG, fg=t.DANGER, border=t.DANGER_BG)
                else:
                    self._session_pill.set_colors(bg=t.CARD, fg=t.MUTED, border=t.LINE)
        self.after(1000, self._tick_session)

    def _auto_refresh(self):
        if self.customer is not None and self.screen == "dashboard" and self._balance_amount is not None:
            self.refresh_balance(quiet=True)
        self.after(6000, self._auto_refresh)

    def _expire_session(self):
        if self.customer is None:
            return
        self.customer = None
        self.login_attempts = 0
        self._login_locked = False
        self.show_login(notice=(
            "info",
            "Sesi berakhir karena 5 menit tanpa aktivitas. Masuk lagi untuk melanjutkan.",
        ))

    # ------------------------------------------------------------------ login

    def show_login(self, notice=None):
        self._reset()
        self.screen = "login"
        self._login_notice = notice
        self._login_locked = notice is not None and notice[0] == "locked"

        page = tk.Frame(self, bg=t.PAPER)
        page.pack(fill="both", expand=True)
        brand = tk.Frame(page, bg=t.PINE, width=380)
        brand.pack(side="left", fill="y")
        brand.pack_propagate(False)

        rings = tk.Canvas(brand, width=320, height=320, bg=t.PINE, highlightthickness=0)
        rings.place(relx=1.0, rely=1.0, anchor="se", x=24, y=24)
        for radius in (70, 105, 140, 175):
            rings.create_oval(160 - radius, 160 - radius, 160 + radius, 160 + radius,
                              outline=t.PINE_SOFT, width=1)

        brand_content = tk.Frame(brand, bg=t.PINE)
        brand_content.pack(fill="both", expand=True, padx=36, pady=32)

        wordmark = tk.Frame(brand_content, bg=t.PINE)
        wordmark.pack(anchor="w")
        tk.Label(wordmark, text="ROOT IDN", bg=t.PINE, fg=t.ON_DARK,
                 font=t.font(20, "bold")).pack(anchor="w")
        tk.Label(wordmark, text="ATM SIMULATOR", bg=t.PINE, fg=t.ON_DARK_MUTED,
                 font=t.font(t.TINY, "bold")).pack(anchor="w", pady=(2, 0))
        tk.Frame(wordmark, bg=t.AMBER, width=36, height=3).pack(anchor="w", pady=(12, 0))

        tk.Frame(brand_content, bg=t.PINE).pack(fill="both", expand=True)
        tk.Label(brand_content, text="Latihan transaksi\nyang terasa nyata.", bg=t.PINE,
                 fg=t.ON_DARK, font=t.font(24, "bold"), justify="left",
                 wraplength=300).pack(anchor="w")
        tk.Label(brand_content, text="Kelola saldo, transfer, dan riwayat transaksi "
                 "dari satu layar. Data tersimpan lokal di perangkat ini.",
                 bg=t.PINE, fg=t.ON_DARK_MUTED, font=t.font(t.BODY),
                 justify="left", wraplength=300).pack(anchor="w", pady=(10, 0))
        tk.Frame(brand_content, bg=t.PINE).pack(fill="both", expand=True)

        demo = Card(brand_content, bg=t.PINE_SOFT, border=None, radius=16,
                    padding=16, parent_bg=t.PINE)
        demo.pack(fill="x")
        tk.Label(demo.body, text="Akun demo", bg=t.PINE_SOFT, fg=t.ON_DARK,
                 font=t.font(t.SMALL, "bold"), anchor="w").pack(fill="x")
        tk.Label(demo.body, text=("Percobaan habis. Buka ulang aplikasi untuk memakai akun demo."
                                 if self._login_locked
                                 else "Klik Gunakan untuk mengisi formulir."),
                 bg=t.PINE_SOFT, fg=t.ON_DARK_MUTED, font=t.font(t.TINY),
                 anchor="w", justify="left", wraplength=268).pack(fill="x", pady=(2, 10))
        for nama, nomor, pin, _saldo in database.DEMO_ACCOUNTS:
            row = tk.Frame(demo.body, bg=t.PINE_SOFT)
            row.pack(fill="x", pady=3)
            text = tk.Frame(row, bg=t.PINE_SOFT)
            text.pack(side="left", fill="x", expand=True)
            tk.Label(text, text=nama, bg=t.PINE_SOFT, fg=t.ON_DARK,
                     font=t.font(t.BODY, "bold"), anchor="w").pack(fill="x")
            tk.Label(text, text=f"{nomor}  ·  PIN {pin}", bg=t.PINE_SOFT,
                     fg=t.ON_DARK_MUTED, font=t.font(t.TINY),
                     anchor="w").pack(fill="x")
            demo_button = Button(row, text="Gunakan", variant="on_dark_ghost",
                                 height=28, padx=8, font=t.font(t.TINY, "bold"),
                                 bg=t.PINE_SOFT,
                                 command=lambda a=nomor, p=pin: self._fill_demo(a, p))
            demo_button.pack(side="right")
            if self._login_locked:
                demo_button.configure(state="disabled")

        footer = tk.Frame(brand_content, bg=t.PINE)
        footer.pack(fill="x", pady=(18, 0))
        lock = tk.Canvas(footer, width=16, height=16, bg=t.PINE, highlightthickness=0)
        lock.pack(side="left", anchor="n")
        draw_icon(lock, "lock", 0, 0, 16, t.ON_DARK_MUTED, 2)
        tk.Label(footer, text="PIN disimpan sebagai hash PBKDF2. Ini simulator "
                 "pendidikan, bukan bank sungguhan.", bg=t.PINE, fg=t.ON_DARK_MUTED,
                 font=t.font(t.TINY), justify="left", wraplength=286).pack(
                     side="left", padx=(8, 0))

        right = tk.Frame(page, bg=t.PAPER)
        right.pack(side="left", fill="both", expand=True)
        self._login_right = right
        right.bind("<Configure>", self._login_resize)

        holder = tk.Frame(right, bg=t.PAPER)
        holder.place(relx=0.5, rely=0.5, anchor="center")

        card = Card(holder, bg=t.CARD, padding=30, radius=20, parent_bg=t.PAPER,
                    width=440)
        card.pack(side="left")
        body = card.body

        tk.Label(body, text="Masuk ke rekening", bg=t.CARD, fg=t.INK,
                 font=t.font(24, "bold"), anchor="w").pack(fill="x")
        tk.Label(body, text="Gunakan nomor rekening dan PIN Anda.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.BODY),
                 anchor="w").pack(fill="x", pady=(4, 0))

        if self._login_notice is not None:
            self._build_notice(body, *self._login_notice)

        self._account_field = EntryField(
            body, "Nomor rekening", helper="6-10 digit angka", bg=t.CARD, width=380,
        )
        self._account_field.pack(fill="x", pady=(18, 0))
        self._pin_field = EntryField(
            body, "PIN", helper="4-6 digit angka", show="●", bg=t.CARD,
            action=self._toggle_pin, action_text="Tampilkan", width=380,
        )
        self._pin_field.pack(fill="x", pady=(12, 0))
        self._pin_hidden = True

        self._login_error = tk.Label(
            body, text="", bg=t.CARD, fg=t.DANGER, font=t.font(t.SMALL),
            anchor="w", justify="left", wraplength=380, height=2,
        )
        self._login_error.pack(fill="x", pady=(6, 0))

        self._login_button = Button(body, text="Masuk ke rekening",
                                    command=self.login, height=48,
                                    font=t.font(t.BODY, "bold"))
        self._login_button.pack(fill="x", pady=(2, 0))

        divider = tk.Frame(body, bg=t.CARD)
        divider.pack(fill="x", pady=(16, 14))
        tk.Frame(divider, bg=t.LINE, height=1).pack(side="left", fill="x", expand=True, pady=7)
        tk.Label(divider, text="atau", bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.TINY)).pack(side="left", padx=10)
        tk.Frame(divider, bg=t.LINE, height=1).pack(side="left", fill="x", expand=True, pady=7)

        register_button = Button(body, text="Buka rekening baru",
                                 command=self.show_register, variant="secondary",
                                 height=46, font=t.font(t.BODY, "bold"))
        register_button.pack(fill="x")
        tk.Label(body, text="Sesi berakhir otomatis setelah 5 menit tanpa aktivitas.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY)).pack(pady=(14, 0))

        if self._login_locked:
            self._account_field.set_state("disabled")
            self._pin_field.set_state("disabled")
            self._login_button.configure(state="disabled", text="Login terkunci")
            register_button.configure(state="disabled")
            Button(body, text="Tutup aplikasi", command=self.destroy,
                   variant="danger", height=44).pack(fill="x", pady=(10, 0))

        self._account_field.bind("<Return>", lambda _event: self.login())
        self._pin_field.bind("<Return>", lambda _event: self.login())
        self._account_field.entry.bind(
            "<FocusIn>", lambda _event: self._set_keypad_target(self._account_field), add="+")
        self._pin_field.entry.bind(
            "<FocusIn>", lambda _event: self._set_keypad_target(self._pin_field), add="+")

        self._account_field.set(self._login_initial_account)
        self._login_initial_account = ""
        if self._account_field.get():
            self._pin_field.focus_set()
        else:
            self._account_field.focus_set()
        self._set_keypad_target(self._account_field if not self._account_field.get() else self._pin_field)
        self._build_keypad(holder)
        self._login_resize_now()

    def _build_notice(self, parent, kind, text):
        if kind == "success":
            bg, fg, icon = t.SUCCESS_BG, t.SUCCESS, "check"
        elif kind in ("danger", "locked"):
            bg, fg, icon = t.DANGER_BG, t.DANGER, "alert"
        else:
            bg, fg, icon = t.MINT_SOFT, t.PINE, "lock"
        banner = tk.Frame(parent, bg=bg)
        banner.pack(fill="x", pady=(14, 0))
        canvas = tk.Canvas(banner, width=18, height=18, bg=bg, highlightthickness=0)
        canvas.pack(side="left", padx=(12, 0), pady=10, anchor="n")
        draw_icon(canvas, icon, 0, 0, 18, fg, 2)
        tk.Label(banner, text=text, bg=bg, fg=fg, font=t.font(t.SMALL),
                 justify="left", wraplength=330, anchor="w").pack(
                     side="left", fill="x", expand=True, padx=(8, 12), pady=10)

    def _build_keypad(self, holder):
        keypad = Card(holder, bg=t.CARD, padding=18, radius=18, parent_bg=t.PAPER,
                      width=208)
        self._keypad_card = keypad
        self._keypad_visible = False
        body = keypad.body
        tk.Label(body, text="Tombol angka", bg=t.CARD, fg=t.INK,
                 font=t.font(t.BODY, "bold"), anchor="w").pack(fill="x")
        self._keypad_target_label = tk.Label(
            body, text="Untuk: Nomor rekening", bg=t.CARD, fg=t.MUTED,
            font=t.font(t.TINY), anchor="w",
        )
        self._keypad_target_label.pack(fill="x", pady=(2, 12))

        grid = tk.Frame(body, bg=t.CARD)
        grid.pack(fill="both", expand=True)
        for column in range(3):
            grid.grid_columnconfigure(column, weight=1)
        keys = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "Hapus")
        self._keypad_buttons = []
        for index, key in enumerate(keys):
            button = Button(grid, text=key, variant="secondary", height=46,
                            width=52, padx=0, font=t.font(12 if key.isdigit() else t.TINY, "bold"),
                            command=lambda value=key: self._keypad_press(value))
            button.grid(row=index // 3, column=index % 3, padx=3, pady=3, sticky="nsew")
            self._keypad_buttons.append(button)
        if self._login_locked:
            for button in self._keypad_buttons:
                button.configure(state="disabled")
        keypad.pack_forget()

    def _login_resize(self, event):
        if self.screen != "login" or self._keypad_card is None:
            return
        show = event.width >= 700 and not self._login_locked
        if show and not self._keypad_visible:
            self._keypad_card.pack(side="left", anchor="n", padx=(18, 0))
            self._keypad_visible = True
        elif not show and self._keypad_visible:
            self._keypad_card.pack_forget()
            self._keypad_visible = False

    def _login_resize_now(self):
        if self._login_right is None or self._keypad_card is None:
            return
        width = self._login_right.winfo_width()
        if width <= 1:
            width = self.winfo_width() - 380
        show = width >= 700 and not self._login_locked
        if show and not self._keypad_visible:
            self._keypad_card.pack(side="left", anchor="n", padx=(18, 0))
            self._keypad_visible = True
        elif not show and self._keypad_visible:
            self._keypad_card.pack_forget()
            self._keypad_visible = False

    def _set_keypad_target(self, field):
        self._keypad_target = field
        if self._keypad_target_label is not None and self._keypad_target_label.winfo_exists():
            label = "Nomor rekening" if field is self._account_field else "PIN"
            self._keypad_target_label.configure(text=f"Untuk: {label}")

    def _keypad_press(self, value):
        target = self._keypad_target
        if target is None or not target.winfo_exists():
            return
        if value == "C":
            target.clear()
        elif value == "Hapus":
            entry = target.entry
            index = entry.index(tk.INSERT)
            if index > 0:
                entry.delete(index - 1)
        else:
            target.entry.insert(tk.INSERT, value)
        target.focus_set()

    def _toggle_pin(self):
        if self._pin_field is None:
            return
        self._pin_hidden = not self._pin_hidden
        self._pin_field.entry.configure(show="●" if self._pin_hidden else "")
        self._pin_field.set_action_text("Tampilkan" if self._pin_hidden else "Sembunyikan")

    def _fill_demo(self, account, pin):
        if self._login_locked or self._account_field is None:
            return
        self._account_field.set(account)
        self._account_field.clear_error()
        self._pin_field.set(pin)
        self._pin_field.clear_error()
        self._set_login_error("")
        self._pin_field.focus_set()
        self._set_keypad_target(self._pin_field)

    def _set_login_error(self, text):
        if self._login_error is not None and self._login_error.winfo_exists():
            self._login_error.configure(text=text)

    def login(self):
        if self._login_locked or self._account_field is None:
            return
        account = self._account_field.get().strip()
        pin = self._pin_field.get()
        self._set_login_error("")
        self._account_field.clear_error()
        self._pin_field.clear_error()
        missing = False
        account_invalid = not account or not account.isdigit() or not (6 <= len(account) <= 10)
        if not account:
            self._account_field.set_error("Nomor rekening belum diisi.")
            missing = True
        elif account_invalid:
            self._account_field.set_error("Nomor rekening harus 6-10 digit angka.")
            missing = True
        if not pin:
            self._pin_field.set_error("PIN belum diisi.")
            missing = True
        if missing:
            (self._account_field if account_invalid else self._pin_field).focus_set()
            return
        self._login_button.configure(state="disabled", text="Memeriksa...")
        self.after(30, self._do_login)

    def _do_login(self):
        account = self._account_field.get().strip()
        pin = self._pin_field.get()
        try:
            customer = database.authenticate(account, pin)
        except database.DatabaseError as error:
            self._set_login_error(f"Database tidak bisa dibaca. {error}")
            self._reset_login_button()
            return
        if customer is not None:
            self.customer = customer
            self.login_attempts = 0
            self.last_activity = time.monotonic()
            self.show_dashboard()
            return
        self.login_attempts += 1
        remaining = 3 - self.login_attempts
        self._pin_field.clear()
        if remaining <= 0:
            self._login_locked = True
            self.show_login(notice=(
                "locked",
                "Terlalu banyak percobaan. Tutup aplikasi lalu buka kembali untuk mencoba lagi.",
            ))
            return
        self._set_login_error(f"Rekening atau PIN salah. Sisa percobaan: {remaining}.")
        self._pin_field.focus_set()
        self._reset_login_button()

    def _reset_login_button(self):
        if self._login_button is not None and self._login_button.winfo_exists():
            self._login_button.configure(state="normal", text="Masuk ke rekening")

    def show_register(self):
        if self._login_locked:
            return
        self._present_sheet(RegisterSheet(self))

    def prefill_login(self, account, notice=None):
        self._login_initial_account = account
        self._login_notice = notice
        self.show_login(notice=notice if notice is not None else (
            "success", f"Rekening {account} siap dipakai. Masukkan PIN untuk masuk.",
        ))


    # --------------------------------------------------------------- dashboard

    def _build_topbar(self, parent):
        bar = tk.Frame(parent, bg=t.PAPER)
        bar.pack(fill="x", padx=28, pady=(14, 0))
        left = tk.Frame(bar, bg=t.PAPER)
        left.pack(side="left")
        tk.Label(left, text="ROOT IDN", bg=t.PAPER, fg=t.PINE,
                 font=t.font(t.H3, "bold")).pack(anchor="w")
        tk.Label(left, text="ATM SIMULATOR", bg=t.PAPER, fg=t.MUTED,
                 font=t.font(t.TINY, "bold")).pack(anchor="w")

        right = tk.Frame(bar, bg=t.PAPER)
        right.pack(side="right")
        Button(right, text="Keluar", icon="logout", variant="ghost", height=34,
               padx=12, font=t.font(t.SMALL, "bold"),
               command=self.confirm_logout).pack(side="right", padx=(12, 0))

        user = tk.Frame(right, bg=t.PAPER)
        user.pack(side="right", padx=(12, 0))
        avatar = tk.Canvas(user, width=34, height=34, bg=t.PAPER, highlightthickness=0)
        avatar.pack(side="left")
        avatar.create_oval(1, 1, 33, 33, fill=t.MINT, outline=t.MINT)
        avatar.create_text(17, 17, text=utils.inisial(self.customer["nama"]),
                           fill=t.PINE, font=t.font(t.SMALL, "bold"))
        text = tk.Frame(user, bg=t.PAPER)
        text.pack(side="left", padx=(8, 0))
        tk.Label(text, text=self.customer["nama"], bg=t.PAPER, fg=t.INK,
                 font=t.font(t.BODY, "bold"), anchor="w").pack(fill="x")
        tk.Label(text, text=f"Rekening {self.customer['nomor_rekening']}", bg=t.PAPER,
                 fg=t.MUTED, font=t.font(t.TINY), anchor="w").pack(fill="x")

        session = PillLabel(right, text="Sesi 5:00", icon="clock", bg=t.CARD,
                            fg=t.MUTED, border=t.LINE, height=30,
                            parent_bg=t.PAPER, min_width=104)
        session.pack(side="right")
        self._session_pill = session

        tk.Frame(parent, bg=t.LINE, height=1).pack(fill="x", pady=(14, 0))

    def show_dashboard(self):
        self._reset()
        self.screen = "dashboard"
        self._dashboard_loaded = False
        self._balance_value = None
        self._daily_used = 0
        self._build_topbar(self)

        scroll = ScrollFrame(self, bg=t.PAPER)
        scroll.pack(fill="both", expand=True)
        self._dashboard_scroll = scroll
        page = scroll.content
        page.configure(padx=28, pady=22)
        page.grid_columnconfigure(0, weight=1)
        page.grid_columnconfigure(1, minsize=280)

        header = tk.Frame(page, bg=t.PAPER)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        tk.Label(header, text=f"{utils.sapaan()}, {self.customer['nama']}",
                 bg=t.PAPER, fg=t.INK, font=t.font(t.H1, "bold"),
                 anchor="w").pack(anchor="w")
        tk.Label(header, text=utils.tanggal_indonesia(), bg=t.PAPER, fg=t.MUTED,
                 font=t.font(t.SMALL), anchor="w").pack(anchor="w", pady=(2, 0))

        main = tk.Frame(page, bg=t.PAPER)
        main.grid(row=1, column=0, sticky="new")
        side = tk.Frame(page, bg=t.PAPER)
        side.grid(row=1, column=1, sticky="new", padx=(20, 0))

        self._build_balance_card(main)
        self._build_actions(main)
        self._build_recent(main)
        self._build_info_card(side)
        self._build_security_card(side)

        scroll.bind_wheel()
        self.after(40, self._load_dashboard)

    def _build_balance_card(self, parent):
        card = Card(parent, bg=t.PINE, border=None, radius=20, padding=24,
                    parent_bg=t.PAPER)
        card.pack(fill="x")
        body = card.body

        top = tk.Frame(body, bg=t.PINE)
        top.pack(fill="x")
        tk.Label(top, text="Saldo tersedia", bg=t.PINE, fg=t.ON_DARK_MUTED,
                 font=t.font(t.SMALL), anchor="w").pack(side="left")
        Button(top, text="Perbarui", icon="refresh", variant="on_dark_ghost",
               height=28, padx=8, font=t.font(t.TINY, "bold"),
               command=lambda: self.refresh_balance()).pack(side="right")
        self._balance_status = tk.Label(top, text="Memuat...", bg=t.PINE,
                                        fg=t.ON_DARK_MUTED, font=t.font(t.TINY))
        self._balance_status.pack(side="right", padx=(0, 8))

        self._balance_amount = tk.Label(body, text="Memuat saldo...", bg=t.PINE,
                                        fg=t.ON_DARK, font=t.font(t.DISPLAY, "bold"),
                                        anchor="w")
        self._balance_amount.pack(fill="x", pady=(10, 8))

        meta = tk.Frame(body, bg=t.PINE)
        meta.pack(fill="x", pady=(0, 12))
        account = tk.Frame(meta, bg=t.PINE)
        account.pack(side="left")
        tk.Label(account, text=f"Rekening {self.customer['nomor_rekening']}",
                 bg=t.PINE, fg=t.ON_DARK_MUTED, font=t.font(t.SMALL)).pack(side="left")
        Button(account, text="Salin", icon="copy", variant="on_dark_ghost",
               height=26, padx=6, font=t.font(t.TINY, "bold"),
               command=lambda: self._copy_text(
                   self.customer["nomor_rekening"], "Nomor rekening disalin.",
               )).pack(side="left", padx=(8, 0))
        limit = tk.Frame(meta, bg=t.PINE)
        limit.pack(side="right")
        tk.Label(limit, text="Limit tarik hari ini", bg=t.PINE, fg=t.ON_DARK_MUTED,
                 font=t.font(t.TINY)).pack(side="left", padx=(0, 8))
        self._limit_used_label = tk.Label(limit, text="Memuat...", bg=t.PINE,
                                          fg=t.ON_DARK, font=t.font(t.TINY, "bold"))
        self._limit_used_label.pack(side="left")

        self._limit_bar = ProgressBar(body, height=6, track=t.PINE_SOFT,
                                      fill=t.MINT, bg=t.PINE)
        self._limit_bar.pack(fill="x")

    def _build_actions(self, parent):
        section = tk.Frame(parent, bg=t.PAPER)
        section.pack(fill="x", pady=(20, 0))
        tk.Label(section, text="Aksi cepat", bg=t.PAPER, fg=t.INK,
                 font=t.font(t.BODY, "bold"), anchor="w").pack(fill="x", pady=(0, 8))
        grid = tk.Frame(section, bg=t.PAPER)
        grid.pack(fill="x")
        items = (
            ("Tarik tunai", "Kelipatan 50 ribu", "arrow_up",
             lambda: self.open_money("TARIK")),
            ("Setor tunai", "Tambah saldo", "arrow_down",
             lambda: self.open_money("SETOR")),
            ("Transfer", "Ke rekening lain", "transfer",
             lambda: self.open_money("TRANSFER")),
            ("Riwayat", "Lihat semua", "history", self.show_history),
        )
        for column, (title, subtitle, icon, command) in enumerate(items):
            grid.grid_columnconfigure(column, weight=1)
            ActionCard(grid, icon=icon, title=title, subtitle=subtitle,
                       command=command, parent_bg=t.PAPER).grid(
                           row=0, column=column, sticky="nsew", padx=(0 if column == 0 else 4,
                                                                    0 if column == 3 else 4))

    def _build_recent(self, parent):
        card = Card(parent, bg=t.CARD, radius=t.RADIUS_CARD, padding=20,
                    parent_bg=t.PAPER)
        card.pack(fill="x", pady=(20, 0))
        header = tk.Frame(card.body, bg=t.CARD)
        header.pack(fill="x")
        tk.Label(header, text="Transaksi terakhir", bg=t.CARD, fg=t.INK,
                 font=t.font(t.H3, "bold"), anchor="w").pack(side="left")
        Button(header, text="Lihat semua", variant="link", height=28, padx=8,
               font=t.font(t.SMALL, "bold"),
               command=self.show_history).pack(side="right")
        self._recent_body = tk.Frame(card.body, bg=t.CARD)
        self._recent_body.pack(fill="x", pady=(8, 0))
        tk.Label(self._recent_body, text="Memuat transaksi...", bg=t.CARD,
                 fg=t.MUTED, font=t.font(t.SMALL)).pack(anchor="w", pady=14)

    def _build_info_card(self, parent):
        card = Card(parent, bg=t.CARD, radius=t.RADIUS_CARD, padding=20,
                    parent_bg=t.PAPER)
        card.pack(fill="x")
        tk.Label(card.body, text="Info rekening", bg=t.CARD, fg=t.INK,
                 font=t.font(t.H3, "bold"), anchor="w").pack(fill="x", pady=(0, 6))
        self._info_values = {}
        rows = (
            ("nama", "Nama", self.customer["nama"]),
            ("nomor", "Nomor rekening", self.customer["nomor_rekening"]),
            ("limit", "Limit tarik harian", utils.rupiah(database.DAILY_WITHDRAWAL_LIMIT)),
            ("terpakai", "Terpakai hari ini", "Memuat..."),
            ("sisa", "Sisa limit hari ini", "Memuat..."),
        )
        for index, (key, label, value) in enumerate(rows):
            if index > 0:
                tk.Frame(card.body, bg=t.LINE, height=1).pack(fill="x", pady=6)
            row = tk.Frame(card.body, bg=t.CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=label, bg=t.CARD, fg=t.MUTED,
                     font=t.font(t.TINY), anchor="w").pack(side="left")
            value_label = tk.Label(row, text=value, bg=t.CARD, fg=t.INK,
                                   font=t.font(t.SMALL, "bold"), anchor="e")
            value_label.pack(side="right")
            self._info_values[key] = value_label

    def _build_security_card(self, parent):
        card = Card(parent, bg=t.CARD, radius=t.RADIUS_CARD, padding=20,
                    parent_bg=t.PAPER)
        card.pack(fill="x", pady=(16, 0))
        tk.Label(card.body, text="Keamanan", bg=t.CARD, fg=t.INK,
                 font=t.font(t.H3, "bold"), anchor="w").pack(fill="x")
        note = tk.Frame(card.body, bg=t.CARD)
        note.pack(fill="x", pady=(10, 14))
        icon = tk.Canvas(note, width=18, height=18, bg=t.CARD, highlightthickness=0)
        icon.pack(side="left", anchor="n")
        draw_icon(icon, "lock", 0, 0, 18, t.MUTED, 2)
        tk.Label(note, text="Sesi berakhir otomatis setelah 5 menit tanpa aktivitas.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY), justify="left",
                 wraplength=212).pack(side="left", padx=(8, 0))
        Button(card.body, text="Ganti PIN", variant="secondary", height=38,
               font=t.font(t.SMALL, "bold"),
               command=self.open_change_pin).pack(fill="x")
        tk.Label(card.body, text="Data tersimpan lokal di SQLite. Simulator "
                 "pendidikan, bukan bank sungguhan.", bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.TINY), justify="left", wraplength=236,
                 anchor="w").pack(fill="x", pady=(10, 0))

    def _load_dashboard(self):
        if self.customer is None or self.screen != "dashboard":
            return
        account = self.customer["nomor_rekening"]
        try:
            balance = database.get_balance(account)
            used = database.get_daily_withdrawal_used(account)
            rows = database.get_history(account, limit=4)
        except (ValueError, database.DatabaseError) as error:
            self._dashboard_error(str(error))
            return
        self._dashboard_loaded = True
        self._balance_value = balance
        self._daily_used = used
        if self._balance_amount is not None and self._balance_amount.winfo_exists():
            self._balance_amount.configure(text=utils.rupiah(balance),
                                           font=t.font(t.DISPLAY, "bold"))
        if self._balance_status is not None and self._balance_status.winfo_exists():
            self._balance_status.configure(text=f"Diperbarui {datetime.now():%H:%M}",
                                           fg=t.ON_DARK_MUTED)
        self._update_limit(used)
        if "terpakai" in self._info_values:
            self._info_values["terpakai"].configure(text=utils.rupiah(used))
            self._info_values["sisa"].configure(
                text=utils.rupiah(max(0, database.DAILY_WITHDRAWAL_LIMIT - used)))
        self._render_recent(rows)

    def _update_limit(self, used):
        limit = database.DAILY_WITHDRAWAL_LIMIT
        if self._limit_used_label is not None and self._limit_used_label.winfo_exists():
            self._limit_used_label.configure(
                text=f"{utils.rupiah(used)} / {utils.rupiah(limit)}")
        if self._limit_bar is not None and self._limit_bar.winfo_exists():
            ratio = used / limit if limit else 0
            self._limit_bar.set_ratio(ratio)
            if ratio >= 1:
                self._limit_bar.set_colors(fill=t.DANGER)
            elif ratio >= 0.8:
                self._limit_bar.set_colors(fill=t.AMBER)
            else:
                self._limit_bar.set_colors(fill=t.MINT)

    def _dashboard_error(self, detail):
        if self._balance_amount is not None and self._balance_amount.winfo_exists():
            self._balance_amount.configure(text="Saldo tidak tersedia",
                                           font=t.font(18, "bold"))
        if self._balance_status is not None and self._balance_status.winfo_exists():
            self._balance_status.configure(text="Gagal memuat", fg=t.ON_DARK)
        if self._limit_used_label is not None and self._limit_used_label.winfo_exists():
            self._limit_used_label.configure(text="Tidak tersedia")
        for key in ("terpakai", "sisa"):
            if key in self._info_values:
                self._info_values[key].configure(text="Tidak tersedia")
        self._render_recent_error(detail)

    def refresh_balance(self, quiet=False):
        if self.customer is None:
            return
        if self._balance_amount is None or not self._balance_amount.winfo_exists():
            return
        if not quiet:
            self._balance_status.configure(text="Memperbarui...", fg=t.ON_DARK_MUTED)
        account = self.customer["nomor_rekening"]
        try:
            balance = database.get_balance(account)
            used = database.get_daily_withdrawal_used(account)
        except (ValueError, database.DatabaseError) as error:
            if quiet:
                self._balance_status.configure(text="Data mungkin tertunda", fg=t.AMBER_SOFT)
            else:
                self._dashboard_error(str(error))
                self._toast("Saldo tidak bisa dimuat.", "danger")
            return
        self._balance_value = balance
        self._daily_used = used
        self._balance_amount.configure(text=utils.rupiah(balance),
                                       font=t.font(t.DISPLAY, "bold"))
        self._balance_status.configure(text=f"Diperbarui {datetime.now():%H:%M}",
                                       fg=t.ON_DARK_MUTED)
        self._update_limit(used)
        if "terpakai" in self._info_values:
            self._info_values["terpakai"].configure(text=utils.rupiah(used))
            self._info_values["sisa"].configure(
                text=utils.rupiah(max(0, database.DAILY_WITHDRAWAL_LIMIT - used)))

    def refresh_after_transaction(self):
        if self.customer is None or self.screen != "dashboard":
            return
        self.refresh_balance(quiet=True)
        try:
            rows = database.get_history(self.customer["nomor_rekening"], limit=4)
        except database.DatabaseError:
            return
        self._render_recent(rows)

    def _recent_title(self, row):
        kind = row["jenis_transaksi"]
        lawan = row.get("lawan_rekening")
        if kind == "SETOR":
            return "Setor tunai", "arrow_down", True
        if kind == "TARIK":
            return "Tarik tunai", "arrow_up", False
        if kind == "TRANSFER_MASUK":
            return (f"Transfer dari {lawan}" if lawan else "Transfer masuk",
                    "transfer", True)
        return (f"Transfer ke {lawan}" if lawan else "Transfer keluar", "transfer", False)

    def _render_recent(self, rows):
        if self._recent_body is None or not self._recent_body.winfo_exists():
            return
        for child in self._recent_body.winfo_children():
            child.destroy()
        if not rows:
            empty = tk.Frame(self._recent_body, bg=t.CARD)
            empty.pack(fill="x", pady=(10, 8))
            icon = tk.Canvas(empty, width=40, height=40, bg=t.CARD, highlightthickness=0)
            icon.pack()
            icon.create_oval(1, 1, 39, 39, fill=t.PAPER, outline=t.PAPER)
            draw_icon(icon, "history", 10, 10, 20, t.MUTED, 2)
            tk.Label(empty, text="Belum ada transaksi", bg=t.CARD, fg=t.INK,
                     font=t.font(t.BODY, "bold")).pack(pady=(8, 2))
            tk.Label(empty, text="Setoran atau transfer pertama akan muncul di sini.",
                     bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY)).pack()
            Button(empty, text="Setor tunai", variant="secondary", height=34,
                   padx=12, font=t.font(t.SMALL, "bold"),
                   command=lambda: self.open_money("SETOR")).pack(pady=(10, 4))
        else:
            for row in rows:
                self._recent_row(row)
        if self._dashboard_scroll is not None:
            self._dashboard_scroll.bind_wheel()

    def _render_recent_error(self, detail):
        if self._recent_body is None or not self._recent_body.winfo_exists():
            return
        for child in self._recent_body.winfo_children():
            child.destroy()
        box = tk.Frame(self._recent_body, bg=t.CARD)
        box.pack(fill="x", pady=(10, 8))
        canvas = tk.Canvas(box, width=28, height=28, bg=t.CARD, highlightthickness=0)
        canvas.pack()
        draw_icon(canvas, "alert", 2, 2, 24, t.DANGER, 2)
        tk.Label(box, text="Riwayat tidak bisa dimuat.", bg=t.CARD, fg=t.INK,
                 font=t.font(t.BODY, "bold")).pack(pady=(6, 2))
        tk.Label(box, text=detail, bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY),
                 wraplength=420).pack()
        Button(box, text="Coba lagi", variant="secondary", height=32, padx=12,
               font=t.font(t.SMALL, "bold"), command=self._load_dashboard).pack(pady=(8, 2))

    def _recent_row(self, row):
        title, icon, incoming = self._recent_title(row)
        wrapper = tk.Frame(self._recent_body, bg=t.CARD)
        wrapper.pack(fill="x", pady=5)
        icon_canvas = tk.Canvas(wrapper, width=38, height=38, bg=t.CARD,
                                highlightthickness=0)
        icon_canvas.pack(side="left", pady=2)
        background = t.SUCCESS_BG if incoming else t.PAPER
        foreground = t.SUCCESS if incoming else t.INK
        icon_canvas.create_oval(1, 1, 37, 37, fill=background, outline=background)
        draw_icon(icon_canvas, icon, 9, 9, 20, foreground, 2)

        text = tk.Frame(wrapper, bg=t.CARD)
        text.pack(side="left", fill="x", expand=True, padx=(10, 8))
        tk.Label(text, text=title, bg=t.CARD, fg=t.INK, font=t.font(t.SMALL, "bold"),
                 anchor="w").pack(fill="x")
        tk.Label(text, text=utils.format_waktu_ringkas(row["waktu_transaksi"]),
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY),
                 anchor="w").pack(fill="x")

        right = tk.Frame(wrapper, bg=t.CARD)
        right.pack(side="right")
        sign = "+" if incoming else "-"
        tk.Label(right, text=sign + utils.rupiah(row["jumlah"]), bg=t.CARD,
                 fg=t.SUCCESS if incoming else t.INK,
                 font=t.font(t.SMALL, "bold"), anchor="e").pack(anchor="e")
        tk.Label(right, text=f"Saldo {utils.rupiah(row['saldo_sesudah'])}",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY),
                 anchor="e").pack(anchor="e")

    def _copy_text(self, text, message):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update_idletasks()
        self._toast(message, "success")

    def open_money(self, kind):
        self.last_activity = time.monotonic()
        self._present_sheet(MoneySheet(self, kind))

    def open_change_pin(self):
        self.last_activity = time.monotonic()
        self._present_sheet(ChangePinSheet(self))

    def confirm_logout(self):
        self.last_activity = time.monotonic()
        self._present_sheet(LogoutSheet(self))

    def logout(self):
        self.customer = None
        self.login_attempts = 0
        self._login_locked = False
        self.show_login()


    # ----------------------------------------------------------------- riwayat

    def refresh_current(self):
        if self.customer is None:
            return
        if self.screen == "dashboard":
            self.refresh_after_transaction()
        elif self.screen == "history":
            self._load_history()

    def show_history(self):
        self._reset()
        self.screen = "history"
        self._history_rows = []
        self._history_filter = "all"
        self._history_ready = False
        self._history_error = None
        self._build_topbar(self)

        content = tk.Frame(self, bg=t.PAPER)
        content.pack(fill="both", expand=True, padx=28, pady=20)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(3, weight=1)

        top = tk.Frame(content, bg=t.PAPER)
        top.grid(row=0, column=0, sticky="ew")
        Button(top, text="Kembali", icon="chevron_left", variant="ghost", height=32,
               padx=8, font=t.font(t.SMALL, "bold"),
               command=self.show_dashboard).pack(side="left")
        self._export_button = Button(top, text="Unduh CSV", icon="download",
                                     variant="secondary", height=38, padx=14,
                                     font=t.font(t.SMALL, "bold"),
                                     command=self.export_history)
        self._export_button.pack(side="right")
        self._export_button.configure(state="disabled")

        heading = tk.Frame(content, bg=t.PAPER)
        heading.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        tk.Label(heading, text="Riwayat transaksi", bg=t.PAPER, fg=t.INK,
                 font=t.font(t.H1, "bold"), anchor="w").pack(anchor="w")
        tk.Label(heading, text=f"Pergerakan saldo terbaru di rekening "
                 f"{self.customer['nomor_rekening']}.", bg=t.PAPER, fg=t.MUTED,
                 font=t.font(t.SMALL), anchor="w").pack(anchor="w", pady=(2, 0))

        filter_row = tk.Frame(content, bg=t.PAPER)
        filter_row.grid(row=2, column=0, sticky="ew", pady=(14, 10))
        self._history_filters = tk.Frame(filter_row, bg=t.PAPER)
        self._history_filters.pack(side="left")
        tk.Label(self._history_filters, text="Memuat filter...", bg=t.PAPER,
                 fg=t.MUTED, font=t.font(t.SMALL)).pack(side="left")
        self._history_status = tk.Label(filter_row, text="", bg=t.PAPER,
                                        fg=t.MUTED, font=t.font(t.SMALL))
        self._history_status.pack(side="right")

        card = Card(content, bg=t.CARD, radius=t.RADIUS_CARD, padding=20,
                    parent_bg=t.PAPER, fill_height=True)
        card.grid(row=3, column=0, sticky="nsew")
        card.body.grid_columnconfigure(0, weight=1)
        card.body.grid_rowconfigure(1, weight=1)

        toolbar = tk.Frame(card.body, bg=t.CARD)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        tk.Label(toolbar, text="Daftar transaksi", bg=t.CARD, fg=t.INK,
                 font=t.font(t.H3, "bold"), anchor="w").pack(side="left")
        tk.Label(toolbar, text="Terbaru di atas", bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.TINY)).pack(side="right")

        self._history_scroll = ScrollFrame(card.body, bg=t.CARD,
                                           scroll_style="Card.Vertical.TScrollbar")
        self._history_scroll.grid(row=1, column=0, sticky="nsew")
        self._history_body = self._history_scroll.content
        self._render_history_loading()
        self._history_scroll.bind_wheel()
        self.after(40, self._load_history)

    def _load_history(self):
        if self.customer is None or self.screen != "history":
            return
        self._history_loading = True
        try:
            rows = database.get_history(self.customer["nomor_rekening"], limit=100)
        except (ValueError, database.DatabaseError) as error:
            self._history_loading = False
            self._history_error = str(error)
            self._render_history_error(str(error))
            return
        self._history_loading = False
        self._history_ready = True
        self._history_rows = rows
        self._history_error = None
        self._build_history_filters()
        self._update_history_status()
        self._export_button.configure(state="normal" if rows else "disabled")
        self._render_history()

    def _build_history_filters(self):
        for child in self._history_filters.winfo_children():
            child.destroy()
        counts = {
            "all": len(self._history_rows),
            "in": sum(1 for row in self._history_rows
                      if row["jenis_transaksi"] in ("SETOR", "TRANSFER_MASUK")),
            "out": sum(1 for row in self._history_rows
                       if row["jenis_transaksi"] in ("TARIK", "TRANSFER_KELUAR")),
        }
        labels = (
            ("all", f"Semua ({counts['all']})"),
            ("in", f"Masuk ({counts['in']})"),
            ("out", f"Keluar ({counts['out']})"),
        )
        self._history_chips = {}
        for key, text in labels:
            chip = Chip(self._history_filters, text=text,
                        selected=self._history_filter == key, bg=t.PAPER,
                        command=lambda value=key: self._set_history_filter(value))
            chip.pack(side="left", padx=(0, 8))
            self._history_chips[key] = chip

    def _set_history_filter(self, key):
        self._history_filter = key
        for chip_key, chip in self._history_chips.items():
            chip.set_selected(chip_key == key)
        self._update_history_status()
        self._render_history()

    def _update_history_status(self):
        if self._history_status is None or not self._history_status.winfo_exists():
            return
        total = len(self._history_rows)
        if not total:
            text = "Tidak ada transaksi"
        elif self._history_filter == "all":
            text = f"{total} transaksi"
        else:
            text = f"{len(self._filtered_history())} dari {total} transaksi"
        self._history_status.configure(text=text, fg=t.MUTED)

    def _filtered_history(self):
        if self._history_filter == "in":
            return [row for row in self._history_rows
                    if row["jenis_transaksi"] in ("SETOR", "TRANSFER_MASUK")]
        if self._history_filter == "out":
            return [row for row in self._history_rows
                    if row["jenis_transaksi"] in ("TARIK", "TRANSFER_KELUAR")]
        return list(self._history_rows)

    def _render_history_loading(self):
        if self._history_body is None or not self._history_body.winfo_exists():
            return
        for child in self._history_body.winfo_children():
            child.destroy()
        tk.Label(self._history_body, text="Memuat riwayat...", bg=t.CARD,
                 fg=t.MUTED, font=t.font(t.SMALL)).pack(pady=40)

    def _render_history_error(self, detail):
        if self._history_status is not None and self._history_status.winfo_exists():
            self._history_status.configure(text="Gagal memuat", fg=t.DANGER)
        if self._export_button is not None and self._export_button.winfo_exists():
            self._export_button.configure(state="disabled")
        if self._history_body is None or not self._history_body.winfo_exists():
            return
        for child in self._history_body.winfo_children():
            child.destroy()
        box = tk.Frame(self._history_body, bg=t.CARD)
        box.pack(fill="x", pady=44)
        canvas = tk.Canvas(box, width=32, height=32, bg=t.CARD, highlightthickness=0)
        canvas.pack()
        draw_icon(canvas, "alert", 3, 3, 26, t.DANGER, 2)
        tk.Label(box, text="Riwayat tidak bisa dimuat.", bg=t.CARD, fg=t.INK,
                 font=t.font(t.BODY, "bold")).pack(pady=(8, 2))
        tk.Label(box, text=detail, bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY),
                 wraplength=460).pack()
        Button(box, text="Coba lagi", variant="secondary", height=34, padx=14,
               font=t.font(t.SMALL, "bold"),
               command=self._load_history).pack(pady=(10, 0))
        self._history_scroll.bind_wheel()

    def _render_history(self):
        if self._history_body is None or not self._history_body.winfo_exists():
            return
        for child in self._history_body.winfo_children():
            child.destroy()
        if not self._history_rows:
            self._history_empty(
                "Belum ada transaksi",
                "Transaksi pertama Anda akan muncul di sini.",
                "Setor tunai", lambda: self.open_money("SETOR"),
            )
            self._history_scroll.bind_wheel()
            return
        rows = self._filtered_history()
        if not rows:
            label = "masuk" if self._history_filter == "in" else "keluar"
            self._history_empty(
                f"Tidak ada transaksi {label}",
                "Coba tampilkan semua transaksi untuk melihat pergerakan lainnya.",
                "Tampilkan semua", lambda: self._set_history_filter("all"),
            )
            self._history_scroll.bind_wheel()
            return
        for index, row in enumerate(rows):
            if index > 0:
                tk.Frame(self._history_body, bg=t.LINE, height=1).pack(fill="x")
            self._history_row(row)
        self._history_scroll.bind_wheel()

    def _history_empty(self, title, text, action_text, action):
        box = tk.Frame(self._history_body, bg=t.CARD)
        box.pack(fill="x", pady=48)
        icon = tk.Canvas(box, width=44, height=44, bg=t.CARD, highlightthickness=0)
        icon.pack()
        icon.create_oval(1, 1, 43, 43, fill=t.PAPER, outline=t.PAPER)
        draw_icon(icon, "history", 12, 12, 20, t.MUTED, 2)
        tk.Label(box, text=title, bg=t.CARD, fg=t.INK,
                 font=t.font(t.BODY, "bold")).pack(pady=(8, 2))
        tk.Label(box, text=text, bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.TINY)).pack()
        Button(box, text=action_text, variant="secondary", height=34, padx=14,
               font=t.font(t.SMALL, "bold"), command=action).pack(pady=(10, 0))

    def _history_row(self, row):
        title, icon, incoming = self._recent_title(row)
        wrapper = tk.Frame(self._history_body, bg=t.CARD)
        wrapper.pack(fill="x", pady=11)

        canvas = tk.Canvas(wrapper, width=38, height=38, bg=t.CARD,
                           highlightthickness=0)
        canvas.pack(side="left", pady=1)
        background = t.SUCCESS_BG if incoming else t.PAPER
        foreground = t.SUCCESS if incoming else t.INK
        canvas.create_oval(1, 1, 37, 37, fill=background, outline=background)
        draw_icon(canvas, icon, 9, 9, 20, foreground, 2)

        text = tk.Frame(wrapper, bg=t.CARD)
        text.pack(side="left", fill="x", expand=True, padx=(10, 8))
        tk.Label(text, text=title, bg=t.CARD, fg=t.INK,
                 font=t.font(t.BODY, "bold"), anchor="w").pack(fill="x")
        tk.Label(text, text=f"{utils.format_waktu_ringkas(row['waktu_transaksi'])}"
                 f"  ·  Referensi #{row['id']}", bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.TINY), anchor="w").pack(fill="x")

        right = tk.Frame(wrapper, bg=t.CARD)
        right.pack(side="right")
        sign = "+" if incoming else "-"
        tk.Label(right, text=sign + utils.rupiah(row["jumlah"]), bg=t.CARD,
                 fg=t.SUCCESS if incoming else t.INK,
                 font=t.font(t.BODY, "bold")).pack(anchor="e")
        tk.Label(right, text=f"Saldo {utils.rupiah(row['saldo_sesudah'])}",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY)).pack(anchor="e")

    def export_history(self):
        if self.customer is None or not self._history_rows:
            return
        account = self.customer["nomor_rekening"]
        path = filedialog.asksaveasfilename(
            parent=self, defaultextension=".csv", filetypes=[("CSV", "*.csv")],
            initialfile=f"riwayat_{account}.csv",
        )
        if not path:
            return
        try:
            count = database.export_history_csv(account, path)
        except (OSError, database.DatabaseError) as error:
            self._toast(f"Ekspor gagal: {error}", "danger")
            return
        self._toast(f"{count} transaksi disimpan ke CSV.", "success")


KIND_LABEL = {
    "TARIK": "Tarik tunai",
    "SETOR": "Setor tunai",
    "TRANSFER": "Transfer",
}


def _summary(parent, rows, bg=t.PAPER):
    card = Card(parent, bg=bg, border=None, radius=t.RADIUS_INNER, padding=16,
                parent_bg=t.CARD)
    card.pack(fill="x", pady=(12, 0))
    for label, value, emphasis in rows:
        row = tk.Frame(card.body, bg=bg)
        row.pack(fill="x", pady=4)
        row.grid_columnconfigure(1, weight=1)
        tk.Label(row, text=label, bg=bg, fg=t.MUTED, font=t.font(t.TINY),
                 anchor="w").grid(row=0, column=0, sticky="w")
        tk.Label(row, text=value, bg=bg, fg=t.PINE if emphasis else t.INK,
                 font=t.font(16 if emphasis else t.SMALL,
                             "bold" if emphasis else "normal"),
                 anchor="e", justify="right", wraplength=280).grid(
                     row=0, column=1, sticky="e")
    return card


class MoneySheet(Sheet):
    def __init__(self, app, kind):
        self.app = app
        self.kind = kind
        self.amount = None
        self.target = ""
        self.target_name = None
        self.balance_before = None
        self.daily_used = 0
        self.receipt = None
        self._amount_field = None
        self._target_field = None
        self._error_label = None
        self._primary = None
        self._chips = []
        self._copy_button = None
        super().__init__(app, KIND_LABEL[kind], width=520)
        self.show_form()
        self.present()

    def show_form(self):
        self.clear()
        self.set_title(KIND_LABEL[self.kind])
        subtitles = {
            "TARIK": "Tarik saldo dari rekening Anda. Penarikan harus kelipatan Rp50.000.",
            "SETOR": "Tambahkan saldo ke rekening Anda.",
            "TRANSFER": "Kirim saldo ke rekening lain di simulator ini.",
        }
        tk.Label(self.body, text=subtitles[self.kind], bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.SMALL), justify="left", anchor="w",
                 wraplength=452).pack(fill="x", pady=(0, 4))

        account = self.app.customer["nomor_rekening"]
        try:
            self.balance_before = database.get_balance(account)
            self.daily_used = database.get_daily_withdrawal_used(account)
        except (ValueError, database.DatabaseError):
            self.balance_before = None
            self.daily_used = 0

        self._target_field = None
        if self.kind == "TRANSFER":
            self._target_field = EntryField(
                self.body, "Nomor rekening tujuan", helper="6-10 digit angka",
                bg=t.CARD, width=452,
            )
            self._target_field.pack(fill="x", pady=(16, 0))
            if self.target:
                self._target_field.set(self.target)
            self._target_field.bind("<Return>", lambda _event: self.submit_form())

        self._amount_field = EntryField(
            self.body, "Nominal", helper=f"Maksimal {utils.rupiah(database.MAX_TRANSACTION)} per transaksi.",
            bg=t.CARD, big=True, width=452, prefix="Rp",
        )
        self._amount_field.pack(fill="x", pady=(12 if self.kind == "TRANSFER" else 16, 0))
        if self.amount:
            self._amount_field.set(str(self.amount))
        self._amount_field.bind("<KeyRelease>", lambda _event: self._update_amount_hint())
        self._amount_field.bind("<Return>", lambda _event: self.submit_form())

        tk.Label(self.body, text="Nominal cepat", bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.TINY, "bold"), anchor="w").pack(fill="x", pady=(14, 6))
        presets = tk.Frame(self.body, bg=t.CARD)
        presets.pack(fill="x")
        amounts = ((100_000, 500_000, 1_000_000, 2_000_000)
                   if self.kind == "SETOR"
                   else (50_000, 100_000, 200_000, 500_000))
        self._chips = []
        for column, value in enumerate(amounts):
            presets.grid_columnconfigure(column, weight=1)
            chip = Chip(presets, text=utils.rupiah(value), bg=t.CARD,
                        command=lambda amount=value: self._set_amount(amount))
            chip.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 3,
                                                               0 if column == 3 else 3))
            self._chips.append((value, chip))

        info = self._info_text()
        tk.Label(self.body, text=info, bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY),
                 justify="left", wraplength=452, anchor="w").pack(fill="x", pady=(10, 0))

        self._error_label = tk.Label(self.body, text="", bg=t.CARD, fg=t.DANGER,
                                     font=t.font(t.SMALL), anchor="w",
                                     justify="left", wraplength=452, height=2)
        self._error_label.pack(fill="x", pady=(4, 0))

        Button(self.footer, text="Batal", variant="secondary", height=42,
               font=t.font(t.SMALL, "bold"), command=self.close).pack(side="left")
        self._primary = Button(self.footer, text="Lanjut ke konfirmasi", height=42,
                               font=t.font(t.SMALL, "bold"), command=self.submit_form)
        self._primary.pack(side="right")

        if self._target_field is not None and not self._target_field.get():
            self._target_field.focus_set()
        else:
            self._amount_field.focus_set()
        self._update_amount_hint()
        self.fit()

    def _info_text(self):
        limit = database.DAILY_WITHDRAWAL_LIMIT
        if self.balance_before is None:
            return "Saldo dan limit tidak bisa dibaca saat ini."
        if self.kind == "TARIK":
            return (f"Saldo {utils.rupiah(self.balance_before)} · Sisa limit tarik "
                    f"hari ini {utils.rupiah(max(0, limit - self.daily_used))}")
        if self.kind == "TRANSFER":
            return (f"Saldo tersedia {utils.rupiah(self.balance_before)} · Transfer "
                    f"ikut dihitung ke limit harian.")
        return f"Saldo saat ini {utils.rupiah(self.balance_before)}"

    def _set_amount(self, amount):
        self._amount_field.set(str(amount))
        self._update_amount_hint()
        self._amount_field.focus_set()

    def _update_amount_hint(self):
        if self._amount_field is None:
            return
        raw = self._amount_field.get().strip()
        default = f"Maksimal {utils.rupiah(database.MAX_TRANSACTION)} per transaksi."
        if not raw:
            self._amount_field.set_helper(default)
            self._sync_chips(None)
            return
        try:
            amount = utils.parse_amount(raw)
        except ValueError:
            self._amount_field.set_helper(default)
            self._sync_chips(None)
            return
        if amount > 0:
            self._amount_field.set_helper(utils.rupiah(amount), t.PINE)
            self._sync_chips(amount)
        else:
            self._amount_field.set_helper(default)
            self._sync_chips(None)

    def _sync_chips(self, amount):
        for value, chip in self._chips:
            chip.set_selected(value == amount)

    def _set_error(self, text):
        if self._error_label is not None and self._error_label.winfo_exists():
            self._error_label.configure(text=text)

    def submit_form(self):
        self._set_error("")
        self._amount_field.clear_error()
        if self._target_field is not None:
            self._target_field.clear_error()
        raw = self._amount_field.get().strip()
        if not raw:
            self._amount_field.set_error("Nominal belum diisi.")
            self._amount_field.focus_set()
            return
        try:
            amount = utils.parse_amount(raw)
            database.validate_amount(self.kind, amount)
        except ValueError as error:
            self._amount_field.set_error(str(error))
            self._amount_field.focus_set()
            return

        account = self.app.customer["nomor_rekening"]
        target = ""
        name = None
        if self.kind == "TRANSFER":
            target = self._target_field.get().strip()
            if not target:
                self._target_field.set_error("Nomor rekening tujuan belum diisi.")
                self._target_field.focus_set()
                return
            if not target.isdigit() or not (6 <= len(target) <= 10):
                self._target_field.set_error("Nomor rekening harus 6-10 digit angka.")
                self._target_field.focus_set()
                return
            if target == account:
                self._target_field.set_error("Rekening tujuan harus berbeda dari rekening Anda.")
                self._target_field.focus_set()
                return

        try:
            balance = database.get_balance(account)
            used = database.get_daily_withdrawal_used(account)
            if self.kind == "TRANSFER":
                name = database.get_account_name(target)
                if name is None:
                    self._target_field.set_error("Rekening tujuan tidak ditemukan.")
                    self._target_field.focus_set()
                    return
        except (ValueError, database.DatabaseError) as error:
            self._set_error(f"Data rekening tidak bisa dibaca. {error}")
            return

        if self.kind in ("TARIK", "TRANSFER"):
            if amount > balance:
                self._amount_field.set_error(
                    f"Saldo tidak mencukupi. Saldo tersedia {utils.rupiah(balance)}.")
                self._amount_field.focus_set()
                return
            remaining = max(0, database.DAILY_WITHDRAWAL_LIMIT - used)
            if amount > remaining:
                self._amount_field.set_error(
                    f"Melebihi limit tarik harian. Sisa limit {utils.rupiah(remaining)}.")
                self._amount_field.focus_set()
                return

        self.amount = amount
        self.target = target
        self.target_name = name
        self.balance_before = balance
        self.daily_used = used
        self.show_review()

    def _result_balance(self):
        if self.kind == "SETOR":
            return self.balance_before + self.amount
        return self.balance_before - self.amount

    def show_review(self):
        self.clear()
        self.set_title("Periksa transaksi")
        tk.Label(self.body, text="Pastikan detail di bawah ini sudah benar.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.SMALL), anchor="w").pack(fill="x")

        rows = [
            ("Jenis", KIND_LABEL[self.kind], False),
            ("Dari", f"Rekening {self.app.customer['nomor_rekening']}", False),
        ]
        if self.kind == "TRANSFER":
            rows.append(("Ke", f"{self.target_name} · {self.target}", False))
        rows.extend([
            ("Nominal", utils.rupiah(self.amount), True),
            ("Saldo setelah", utils.rupiah(self._result_balance()), False),
        ])
        if self.kind == "TRANSFER":
            rows.append(("Biaya", "Tidak ada", False))
        _summary(self.body, rows)

        notes = {
            "TARIK": "Dana langsung mengurangi saldo Anda setelah dikonfirmasi.",
            "SETOR": "Dana langsung menambah saldo Anda setelah dikonfirmasi.",
            "TRANSFER": "Transfer langsung diproses dan tidak bisa dibatalkan.",
        }
        tk.Label(self.body, text=notes[self.kind], bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.TINY), anchor="w", justify="left",
                 wraplength=452).pack(fill="x", pady=(12, 0))
        self._error_label = tk.Label(self.body, text="", bg=t.CARD, fg=t.DANGER,
                                     font=t.font(t.SMALL), anchor="w",
                                     justify="left", wraplength=452, height=2)
        self._error_label.pack(fill="x", pady=(4, 0))

        Button(self.footer, text="Ubah detail", variant="secondary", height=42,
               font=t.font(t.SMALL, "bold"), command=self.show_form).pack(side="left")
        self._primary = Button(
            self.footer, text=f"Konfirmasi {KIND_LABEL[self.kind].lower()}",
            height=42, font=t.font(t.SMALL, "bold"), command=self.confirm,
        )
        self._primary.pack(side="right")
        self.fit()

    def confirm(self):
        self._set_error("")
        self._primary.configure(state="disabled", text="Memproses...")
        account = self.app.customer["nomor_rekening"]
        try:
            if self.kind == "TRANSFER":
                self.receipt = database.transfer(account, self.target, self.amount)
            else:
                self.receipt = database.record_transaction(account, self.kind, self.amount)
        except (ValueError, database.DatabaseError) as error:
            self._primary.configure(state="normal",
                                    text=f"Konfirmasi {KIND_LABEL[self.kind].lower()}")
            self._set_error(str(error))
            return
        self.app.refresh_current()
        self.show_success()

    def show_success(self):
        self.clear()
        self.set_title("Transaksi berhasil")
        receipt = self.receipt
        top = tk.Frame(self.body, bg=t.CARD)
        top.pack(fill="x", pady=(4, 0))
        check = tk.Canvas(top, width=56, height=56, bg=t.CARD, highlightthickness=0)
        check.pack()
        check.create_oval(1, 1, 55, 55, fill=t.SUCCESS_BG, outline=t.SUCCESS_BG)
        draw_icon(check, "check", 14, 14, 28, t.SUCCESS, 3)
        tk.Label(top, text=f"{KIND_LABEL[self.kind]} berhasil", bg=t.CARD, fg=t.INK,
                 font=t.font(t.H2, "bold")).pack(pady=(8, 0))
        tk.Label(top, text=utils.rupiah(receipt["jumlah"]), bg=t.CARD, fg=t.PINE,
                 font=t.font(24, "bold")).pack(pady=(2, 0))
        tk.Label(top, text="Dana sudah tercatat di riwayat transaksi.", bg=t.CARD,
                 fg=t.MUTED, font=t.font(t.TINY)).pack(pady=(2, 0))

        rows = [("Rekening", receipt["nomor_rekening"], False)]
        if self.kind == "TRANSFER":
            rows.append(("Tujuan", f"{receipt.get('nama_tujuan', '')} · "
                         f"{receipt.get('rekening_tujuan', '')}", False))
        rows.extend([
            ("Jenis", KIND_LABEL[self.kind], False),
            ("Nominal", utils.rupiah(receipt["jumlah"]), True),
            ("Saldo akhir", utils.rupiah(receipt["saldo_sesudah"]), False),
            ("Waktu", utils.format_waktu_ringkas(receipt["waktu_transaksi"]), False),
            ("Referensi", f"#{receipt['id']}", False),
        ])
        self._summary_card = _summary(self.body, rows)

        self._copy_button = Button(self.body, text="Salin struk", icon="copy",
                                   variant="link", height=30, padx=8,
                                   font=t.font(t.SMALL, "bold"),
                                   command=self._copy_receipt)
        self._copy_button.pack(pady=(8, 0))

        Button(self.footer, text="Lihat riwayat", variant="secondary", height=42,
               font=t.font(t.SMALL, "bold"),
               command=self._open_history).pack(side="left")
        Button(self.footer, text="Selesai", height=42, font=t.font(t.SMALL, "bold"),
               command=self.close).pack(side="right")
        self.fit()

    def _receipt_text(self):
        receipt = self.receipt
        lines = [
            "STRUK ATM ROOT IDN",
            "-------------------------",
        ]
        if self.kind == "TRANSFER":
            lines.append(f"{'Tujuan':<12}: {receipt.get('nama_tujuan', '')} "
                         f"({receipt.get('rekening_tujuan', '')})")
        lines.extend([
            f"{'Rekening':<12}: {receipt['nomor_rekening']}",
            f"{'Jenis':<12}: {KIND_LABEL[self.kind]}",
            f"{'Nominal':<12}: {utils.rupiah(receipt['jumlah'])}",
            f"{'Saldo awal':<12}: {utils.rupiah(receipt['saldo_sebelum'])}",
            f"{'Saldo akhir':<12}: {utils.rupiah(receipt['saldo_sesudah'])}",
            f"{'Waktu':<12}: {utils.format_waktu_ringkas(receipt['waktu_transaksi'])}",
            f"{'Referensi':<12}: #{receipt['id']}",
        ])
        return "\n".join(lines)

    def _copy_receipt(self):
        self.clipboard_clear()
        self.clipboard_append(self._receipt_text())
        self.update_idletasks()
        if self._copy_button is not None and self._copy_button.winfo_exists():
            self._copy_button.set_text("Tersalin")
            self.after(1800, self._reset_copy_button)

    def _reset_copy_button(self):
        if self._copy_button is not None and self._copy_button.winfo_exists():
            self._copy_button.set_text("Salin struk")

    def _open_history(self):
        self.close()
        self.app.show_history()


class ChangePinSheet(Sheet):
    def __init__(self, app):
        self.app = app
        self.new_pin = ""
        self._old_field = None
        self._new_field = None
        self._repeat_field = None
        self._error_label = None
        self._primary = None
        self._form_error = ""
        super().__init__(app, "Ganti PIN", width=520)
        self.show_form()
        self.present()

    def show_form(self):
        self.clear()
        self.set_title("Ganti PIN")
        tk.Label(self.body, text="Masukkan PIN lama, lalu tentukan PIN baru 4-6 digit.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.SMALL), justify="left",
                 anchor="w", wraplength=452).pack(fill="x")

        self._old_field = EntryField(
            self.body, "PIN lama", helper="PIN yang dipakai saat ini", show="●",
            bg=t.CARD, width=452,
        )
        self._old_field.pack(fill="x", pady=(16, 0))
        self._new_field = EntryField(
            self.body, "PIN baru", helper="4-6 digit angka, berbeda dari PIN lama",
            show="●", bg=t.CARD, width=452,
        )
        self._new_field.pack(fill="x", pady=(12, 0))
        self._repeat_field = EntryField(
            self.body, "Ulangi PIN baru", helper="Ketik sekali lagi untuk memastikan",
            show="●", bg=t.CARD, width=452,
        )
        self._repeat_field.pack(fill="x", pady=(12, 0))

        for field in (self._old_field, self._new_field, self._repeat_field):
            field.bind("<Return>", lambda _event: self.submit_form())

        self._error_label = tk.Label(self.body, text=self._form_error, bg=t.CARD,
                                     fg=t.DANGER, font=t.font(t.SMALL), anchor="w",
                                     justify="left", wraplength=452, height=2)
        self._error_label.pack(fill="x", pady=(6, 0))
        self._form_error = ""

        Button(self.footer, text="Batal", variant="secondary", height=42,
               font=t.font(t.SMALL, "bold"), command=self.close).pack(side="left")
        self._primary = Button(self.footer, text="Lanjut ke konfirmasi", height=42,
                               font=t.font(t.SMALL, "bold"), command=self.submit_form)
        self._primary.pack(side="right")
        self._old_field.focus_set()
        self.fit()

    def submit_form(self):
        self._set_error("")
        for field in (self._old_field, self._new_field, self._repeat_field):
            field.clear_error()
        old_pin = self._old_field.get()
        new_pin = self._new_field.get()
        repeat = self._repeat_field.get()
        if not old_pin:
            self._old_field.set_error("PIN lama belum diisi.")
            self._old_field.focus_set()
            return
        if not new_pin:
            self._new_field.set_error("PIN baru belum diisi.")
            self._new_field.focus_set()
            return
        try:
            database.validate_pin(new_pin)
        except ValueError as error:
            self._new_field.set_error(str(error))
            self._new_field.focus_set()
            return
        if old_pin == new_pin:
            self._new_field.set_error("PIN baru harus berbeda dari PIN lama.")
            self._new_field.focus_set()
            return
        if repeat != new_pin:
            self._repeat_field.set_error("Ulangan PIN belum sama.")
            self._repeat_field.focus_set()
            return
        self._old_pin = old_pin
        self.new_pin = new_pin
        self.show_review()

    def _set_error(self, text):
        if self._error_label is not None and self._error_label.winfo_exists():
            self._error_label.configure(text=text)

    def show_review(self):
        self.clear()
        self.set_title("Konfirmasi ganti PIN")
        tk.Label(self.body, text="PIN baru akan langsung berlaku untuk sesi berikutnya.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.SMALL), justify="left",
                 anchor="w", wraplength=452).pack(fill="x")
        _summary(self.body, [
            ("Rekening", self.app.customer["nomor_rekening"], False),
            ("Pemilik", self.app.customer["nama"], False),
            ("PIN baru", "●" * len(self.new_pin) + f"  ({len(self.new_pin)} digit)", True),
            ("Berlaku", "Mulai login berikutnya", False),
        ])
        self._error_label = tk.Label(self.body, text="", bg=t.CARD, fg=t.DANGER,
                                     font=t.font(t.SMALL), anchor="w",
                                     justify="left", wraplength=452, height=2)
        self._error_label.pack(fill="x", pady=(10, 0))
        Button(self.footer, text="Ubah PIN lagi", variant="secondary", height=42,
               font=t.font(t.SMALL, "bold"), command=self.show_form).pack(side="left")
        self._primary = Button(self.footer, text="Simpan PIN baru", height=42,
                               font=t.font(t.SMALL, "bold"), command=self.confirm)
        self._primary.pack(side="right")
        self.fit()

    def confirm(self):
        self._primary.configure(state="disabled", text="Menyimpan...")
        try:
            database.change_pin(self.app.customer["nomor_rekening"],
                                self._old_pin, self.new_pin)
        except (ValueError, database.DatabaseError) as error:
            self.app.last_activity = time.monotonic()
            self._form_error = str(error)
            self.show_form()
            return
        self.show_success()

    def show_success(self):
        self.clear()
        self.set_title("PIN berhasil diubah")
        top = tk.Frame(self.body, bg=t.CARD)
        top.pack(fill="x", pady=(8, 0))
        check = tk.Canvas(top, width=56, height=56, bg=t.CARD, highlightthickness=0)
        check.pack()
        check.create_oval(1, 1, 55, 55, fill=t.SUCCESS_BG, outline=t.SUCCESS_BG)
        draw_icon(check, "check", 14, 14, 28, t.SUCCESS, 3)
        tk.Label(top, text="PIN baru aktif", bg=t.CARD, fg=t.INK,
                 font=t.font(t.H2, "bold")).pack(pady=(8, 0))
        tk.Label(top, text="Gunakan PIN baru saat masuk ke rekening ini.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.SMALL)).pack(pady=(2, 0))
        _summary(self.body, [
            ("Rekening", self.app.customer["nomor_rekening"], False),
            ("PIN baru", f"{len(self.new_pin)} digit", False),
        ])
        Button(self.footer, text="Selesai", height=42,
               font=t.font(t.SMALL, "bold"), command=self.close).pack(side="right")
        self.fit()

    def close(self):
        super().close()
        if self.app.customer is not None:
            self.app.last_activity = time.monotonic()


class RegisterSheet(Sheet):
    def __init__(self, app):
        self.app = app
        self.account = ""
        self._fields = {}
        self._error_label = None
        super().__init__(app, "Buka rekening baru", width=540)
        self.show_form()
        self.present()

    def show_form(self):
        self.clear()
        self.set_title("Buka rekening baru")
        tk.Label(self.body, text="Isi data di bawah ini. Saldo awal rekening baru Rp0, "
                 "lalu Anda bisa menyetor dari dashboard.", bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.SMALL), justify="left", anchor="w",
                 wraplength=472).pack(fill="x")

        self._fields = {}
        nama = EntryField(self.body, "Nama lengkap", helper="Maksimal 50 karakter",
                          bg=t.CARD, width=472)
        nama.pack(fill="x", pady=(16, 0))
        nomor = EntryField(self.body, "Nomor rekening", helper="6-10 digit angka, "
                           "belum dipakai rekening lain", bg=t.CARD, width=472)
        nomor.pack(fill="x", pady=(12, 0))
        pin = EntryField(self.body, "PIN", helper="4-6 digit angka",
                         show="●", bg=t.CARD, width=472)
        pin.pack(fill="x", pady=(12, 0))
        repeat = EntryField(self.body, "Ulangi PIN", helper="Ketik sekali lagi",
                            show="●", bg=t.CARD, width=472)
        repeat.pack(fill="x", pady=(12, 0))
        self._fields = {"nama": nama, "nomor": nomor, "pin": pin, "repeat": repeat}

        for field in self._fields.values():
            field.bind("<Return>", lambda _event: self.submit())

        self._error_label = tk.Label(self.body, text="", bg=t.CARD, fg=t.DANGER,
                                     font=t.font(t.SMALL), anchor="w",
                                     justify="left", wraplength=472, height=2)
        self._error_label.pack(fill="x", pady=(6, 0))

        Button(self.footer, text="Batal", variant="secondary", height=42,
               font=t.font(t.SMALL, "bold"), command=self.close).pack(side="left")
        self._primary = Button(self.footer, text="Buat rekening", height=42,
                               font=t.font(t.SMALL, "bold"), command=self.submit)
        self._primary.pack(side="right")
        nama.focus_set()
        self.fit()

    def _set_error(self, text):
        if self._error_label is not None and self._error_label.winfo_exists():
            self._error_label.configure(text=text)

    def submit(self):
        self._set_error("")
        for field in self._fields.values():
            field.clear_error()
        nama = self._fields["nama"].get().strip()
        nomor = self._fields["nomor"].get().strip()
        pin = self._fields["pin"].get()
        repeat = self._fields["repeat"].get()
        if not nama:
            self._fields["nama"].set_error("Nama belum diisi.")
            self._fields["nama"].focus_set()
            return
        if len(nama) > 50:
            self._fields["nama"].set_error("Nama maksimal 50 karakter.")
            self._fields["nama"].focus_set()
            return
        if not nomor.isdigit() or not (6 <= len(nomor) <= 10):
            self._fields["nomor"].set_error("Nomor rekening harus 6-10 digit angka.")
            self._fields["nomor"].focus_set()
            return
        try:
            database.validate_pin(pin)
        except ValueError as error:
            self._fields["pin"].set_error(str(error))
            self._fields["pin"].focus_set()
            return
        if repeat != pin:
            self._fields["repeat"].set_error("Ulangan PIN belum sama.")
            self._fields["repeat"].focus_set()
            return
        self._primary.configure(state="disabled", text="Membuat...")
        try:
            database.create_account(nama, nomor, pin)
        except (ValueError, database.DatabaseError) as error:
            self._primary.configure(state="normal", text="Buat rekening")
            self._set_error(str(error))
            return
        self.account = nomor
        self.show_success(nama, nomor)

    def show_success(self, nama, nomor):
        self.clear()
        self.set_title("Rekening berhasil dibuat")
        top = tk.Frame(self.body, bg=t.CARD)
        top.pack(fill="x", pady=(6, 0))
        check = tk.Canvas(top, width=56, height=56, bg=t.CARD, highlightthickness=0)
        check.pack()
        check.create_oval(1, 1, 55, 55, fill=t.SUCCESS_BG, outline=t.SUCCESS_BG)
        draw_icon(check, "check", 14, 14, 28, t.SUCCESS, 3)
        tk.Label(top, text=f"Selamat, {nama}", bg=t.CARD, fg=t.INK,
                 font=t.font(t.H2, "bold")).pack(pady=(8, 0))
        tk.Label(top, text="Rekening Anda siap dipakai.", bg=t.CARD, fg=t.MUTED,
                 font=t.font(t.SMALL)).pack(pady=(2, 0))
        _summary(self.body, [
            ("Nama", nama, False),
            ("Nomor rekening", nomor, True),
            ("Saldo awal", utils.rupiah(0), False),
            ("PIN", "Sesuai yang Anda tentukan", False),
        ])
        tk.Label(self.body, text="Simpan nomor rekening ini. Anda akan memakainya "
                 "untuk masuk, menerima transfer, dan melihat riwayat.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.TINY), justify="left",
                 anchor="w", wraplength=472).pack(fill="x", pady=(10, 0))
        Button(self.footer, text="Masuk dengan rekening ini", height=42,
               font=t.font(t.SMALL, "bold"),
               command=self._go_to_login).pack(side="right")
        self.fit()

    def _go_to_login(self):
        account = self.account
        self.close()
        self.app.prefill_login(account)


class LogoutSheet(Sheet):
    def __init__(self, app):
        self.app = app
        super().__init__(app, "Keluar dari sesi", width=460)
        self._build()
        self.present()

    def _build(self):
        customer = self.app.customer
        tk.Label(self.body, text="Saldo dan riwayat tetap tersimpan. Anda perlu "
                 "memasukkan nomor rekening dan PIN lagi untuk masuk.",
                 bg=t.CARD, fg=t.MUTED, font=t.font(t.SMALL), justify="left",
                 anchor="w", wraplength=392).pack(fill="x")
        _summary(self.body, [
            ("Nama", customer["nama"], False),
            ("Rekening", customer["nomor_rekening"], True),
        ])
        Button(self.footer, text="Tetap masuk", variant="secondary", height=42,
               font=t.font(t.SMALL, "bold"),
               command=self.close).pack(side="left")
        Button(self.footer, text="Keluar sekarang", variant="danger", height=42,
               font=t.font(t.SMALL, "bold"),
               command=self._logout).pack(side="right")
        self.fit()

    def _logout(self):
        self.close()
        self.app.logout()


def main():
    database.initialize_database()
    app = ATMApp()
    app.mainloop()


if __name__ == "__main__":
    main()




