"""Widget Tkinter yang dipakai ulang oleh antarmuka ATM ROOT IDN."""

import tkinter as tk
from tkinter import font as tkfont, ttk

import theme as t


def widget_bg(widget):
    try:
        return widget.cget("background")
    except tk.TclError:
        return t.PAPER


def _shape(canvas, x1, y1, x2, y2, radius, color, tags):
    if radius <= 0:
        canvas.create_rectangle(x1, y1, x2, y2, fill=color, outline=color, tags=tags)
        return
    canvas.create_rectangle(x1 + radius, y1, x2 - radius, y2, fill=color, outline=color, tags=tags)
    canvas.create_rectangle(x1, y1 + radius, x2, y2 - radius, fill=color, outline=color, tags=tags)
    canvas.create_oval(x1, y1, x1 + 2 * radius, y1 + 2 * radius, fill=color, outline=color, tags=tags)
    canvas.create_oval(x2 - 2 * radius, y1, x2, y1 + 2 * radius, fill=color, outline=color, tags=tags)
    canvas.create_oval(x1, y2 - 2 * radius, x1 + 2 * radius, y2, fill=color, outline=color, tags=tags)
    canvas.create_oval(x2 - 2 * radius, y2 - 2 * radius, x2, y2, fill=color, outline=color, tags=tags)


def draw_round_rect(canvas, x1, y1, x2, y2, radius, fill, outline=None, width=1, tags=None):
    radius = max(0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    if outline and width > 0:
        _shape(canvas, x1, y1, x2, y2, radius, outline, tags)
        _shape(canvas, x1 + width, y1 + width, x2 - width, y2 - width,
               max(0, radius - width), fill, tags)
    else:
        _shape(canvas, x1, y1, x2, y2, radius, fill, tags)


def draw_round_rect_border(canvas, x1, y1, x2, y2, radius, color, width=2, tags=None):
    radius = max(0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    options = {"outline": color, "width": width, "style": "arc", "tags": tags}
    canvas.create_arc(x1, y1, x1 + 2 * radius, y1 + 2 * radius, start=90, extent=90, **options)
    canvas.create_arc(x2 - 2 * radius, y1, x2, y1 + 2 * radius, start=0, extent=90, **options)
    canvas.create_arc(x2 - 2 * radius, y2 - 2 * radius, x2, y2, start=270, extent=90, **options)
    canvas.create_arc(x1, y2 - 2 * radius, x1 + 2 * radius, y2, start=180, extent=90, **options)
    line = {"fill": color, "width": width, "capstyle": "round", "tags": tags}
    canvas.create_line(x1 + radius, y1, x2 - radius, y1, **line)
    canvas.create_line(x2, y1 + radius, x2, y2 - radius, **line)
    canvas.create_line(x1 + radius, y2, x2 - radius, y2, **line)
    canvas.create_line(x1, y1 + radius, x1, y2 - radius, **line)


def draw_icon(canvas, name, x, y, size=22, color=t.INK, width=2, tags=None):
    """Gambar ikon garis sederhana pada grid 24x24, diskalakan ke size."""
    scale = size / 24.0

    def point(px, py):
        return x + px * scale, y + py * scale

    def line(points, line_width=width):
        coords = []
        for px, py in points:
            coords.extend(point(px, py))
        canvas.create_line(*coords, fill=color, width=line_width,
                           capstyle="round", joinstyle="round", tags=tags)

    def circle(cx, cy, radius, line_width=width):
        x1, y1 = point(cx - radius, cy - radius)
        x2, y2 = point(cx + radius, cy + radius)
        canvas.create_oval(x1, y1, x2, y2, outline=color, width=line_width, tags=tags)

    def filled_circle(cx, cy, radius):
        x1, y1 = point(cx - radius, cy - radius)
        x2, y2 = point(cx + radius, cy + radius)
        canvas.create_oval(x1, y1, x2, y2, fill=color, outline=color, tags=tags)

    if name == "arrow_down":
        line([(12, 4), (12, 17)])
        line([(7, 12), (12, 17), (17, 12)])
        line([(5, 21), (19, 21)])
    elif name == "arrow_up":
        line([(12, 20), (12, 7)])
        line([(7, 12), (12, 7), (17, 12)])
        line([(5, 3), (19, 3)])
    elif name == "transfer":
        line([(4, 9), (20, 9)])
        line([(16, 5), (20, 9), (16, 13)])
        line([(20, 15), (4, 15)])
        line([(8, 11), (4, 15), (8, 19)])
    elif name == "history":
        circle(12, 12, 8)
        line([(12, 7), (12, 12), (16, 14)])
    elif name == "key":
        circle(8, 12, 4)
        line([(12, 12), (20, 12)])
        line([(17, 12), (17, 15)])
        line([(20, 12), (20, 15)])
    elif name == "lock":
        line([(5, 11), (5, 9), (19, 9), (19, 11)])
        draw_round_rect(canvas, *point(4, 11), *point(20, 20), 3 * scale, color, tags=tags)
        line([(8, 9), (8, 7), (9, 5), (12, 4), (15, 5), (16, 7), (16, 9)])
        filled_circle(12, 15, 1.2)
    elif name == "logout":
        line([(4, 12), (14, 12)])
        line([(10, 8), (14, 12), (10, 16)])
        line([(17, 4), (21, 4), (21, 20), (17, 20)])
    elif name == "refresh":
        x1, y1 = point(4, 4)
        x2, y2 = point(20, 20)
        canvas.create_arc(x1, y1, x2, y2, start=35, extent=285, style="arc",
                          outline=color, width=width, tags=tags)
        line([(20, 4), (20, 9), (15, 9)])
    elif name == "check":
        line([(5, 12), (10, 17), (19, 7)])
    elif name == "close":
        line([(6, 6), (18, 18)])
        line([(18, 6), (6, 18)])
    elif name == "alert":
        circle(12, 12, 9)
        line([(12, 7), (12, 13)])
        filled_circle(12, 17, 1.1)
    elif name == "copy":
        draw_round_rect(canvas, *point(4, 4), *point(16, 16), 2 * scale, "", color, width=width, tags=tags)
        draw_round_rect(canvas, *point(8, 8), *point(20, 20), 2 * scale, "", color, width=width, tags=tags)
    elif name == "chevron_left":
        line([(15, 5), (8, 12), (15, 19)])
    elif name == "chevron_right":
        line([(9, 5), (16, 12), (9, 19)])
    elif name == "plus":
        line([(12, 5), (12, 19)])
        line([(5, 12), (19, 12)])
    elif name == "user":
        circle(12, 8, 4)
        line([(4, 21), (5, 17), (8, 15), (16, 15), (19, 17), (20, 21)])
    elif name == "wallet":
        draw_round_rect(canvas, *point(3, 6), *point(21, 19), 3 * scale, "", color, width=width, tags=tags)
        line([(16, 6), (16, 12), (21, 12)])
        filled_circle(18, 15, 1.1)
    elif name == "clock":
        circle(12, 12, 8)
        line([(12, 7), (12, 12), (15, 14)])
    elif name == "download":
        line([(12, 4), (12, 15)])
        line([(7, 10), (12, 15), (17, 10)])
        line([(5, 20), (19, 20)])
    elif name == "backspace":
        line([(8, 6), (3, 12), (8, 18), (20, 18), (20, 6), (8, 6)])
        line([(11, 10), (16, 15)])
        line([(16, 10), (11, 15)])
    else:
        circle(12, 12, 8)


class Button(tk.Canvas):
    VARIANTS = {
        "primary": (t.PINE, t.PINE_HOVER, t.PINE_DEEP, t.ON_DARK, None, t.AMBER),
        "secondary": (t.CARD, t.MINT_SOFT, t.MINT, t.INK, t.LINE_STRONG, t.PINE),
        "ghost": (None, t.MINT_SOFT, t.MINT, t.MUTED, None, t.PINE),
        "link": (None, t.MINT_SOFT, t.MINT, t.PINE, None, t.PINE),
        "danger": (t.DANGER, "#8F322A", "#7C2B24", t.ON_DARK, None, t.ON_DARK),
        "on_dark": (t.PINE_SOFT, t.PINE_HOVER, t.PINE_DEEP, t.ON_DARK, None, t.AMBER),
        "on_dark_ghost": (None, t.PINE_SOFT, t.PINE_DEEP, t.ON_DARK_MUTED, None, t.AMBER),
        "chip": (t.CARD, t.MINT_SOFT, t.MINT, t.INK, t.LINE_STRONG, t.PINE),
        "chip_selected": (t.PINE, t.PINE_HOVER, t.PINE_DEEP, t.ON_DARK, t.PINE, t.AMBER),
    }

    def __init__(self, master, text="", command=None, variant="primary", icon=None,
                 height=44, width=None, padx=18, font=None, radius=t.RADIUS_BUTTON, bg=None):
        self._parent_bg = bg or widget_bg(master)
        self._variant = variant
        self._command = command
        self._text = text
        self._icon = icon
        self._font = font or t.font(t.BODY, "bold")
        self._padx = padx
        self._height = height
        self._radius = radius
        self._state = "normal"
        self._hover = False
        self._pressed = False
        self._focused = False
        self._space_pending = False
        self._text_width = tkfont.Font(font=self._font).measure(text) if text else 0
        if width is None:
            width = self._text_width + (20 + 8 if icon and text else 20 if icon else 0) + padx * 2
        self._requested_width = max(24, width)
        super().__init__(master, width=self._requested_width, height=height,
                         bg=self._parent_bg, highlightthickness=0, bd=0,
                         takefocus=1, cursor="hand2")
        self.bind("<Configure>", lambda _event: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", self._on_return)
        self.bind("<space>", self._on_space)

    def _colors(self):
        fill, hover, pressed, foreground, border, focus = self.VARIANTS[self._variant]
        if self._state == "disabled":
            # Teks nonaktif tetap 4.78:1 terhadap isi tombol.
            return t.LINE, t.LINE, t.LINE, t.mix(t.MUTED, t.INK, 0.1), t.LINE, t.MUTED
        if self._pressed:
            fill = pressed
        elif self._hover:
            fill = hover
            if border:
                border = t.PINE
        return fill or self._parent_bg, hover, pressed, foreground, border, focus

    def _redraw(self):
        self.delete("all")
        width = self.winfo_width()
        height = self.winfo_height()
        if width <= 1 or height <= 1:
            width, height = self._requested_width, self._height
        fill, _hover, _pressed, foreground, border, focus = self._colors()
        draw_round_rect(self, 1, 1, width - 1, height - 1, self._radius, fill, border, 1)
        if self._focused:
            draw_round_rect_border(self, 2, 2, width - 2, height - 2,
                                   max(0, self._radius - 1), focus, 2)
        text_width = self._text_width
        icon_width = 20 if self._icon else 0
        gap = 8 if self._icon and self._text else 0
        group = icon_width + gap + text_width
        start = (width - group) / 2
        center_y = height / 2
        if self._icon:
            draw_icon(self, self._icon, start, center_y - 10, 20, foreground, 2)
            start += icon_width + gap
        if self._text:
            self.create_text(start, center_y, anchor="w", text=self._text,
                             fill=foreground, font=self._font)

    def _on_enter(self, _event):
        if self._state != "normal":
            return
        self._hover = True
        self.configure(cursor="hand2")
        self._redraw()

    def _on_leave(self, _event):
        self._hover = False
        self._pressed = False
        self._redraw()

    def _on_press(self, _event):
        if self._state != "normal":
            return
        self.focus_set()
        self._pressed = True
        self._redraw()

    def _on_release(self, event):
        if self._state != "normal":
            return
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        was_pressed = self._pressed
        self._pressed = False
        self._redraw()
        if was_pressed and inside:
            self.invoke()

    def _on_focus_in(self, _event):
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event):
        self._focused = False
        self._redraw()

    def _on_return(self, _event):
        self.invoke()
        return "break"

    def _on_space(self, _event):
        if self._state != "normal" or self._space_pending:
            return "break"
        self._space_pending = True
        self._pressed = True
        self._redraw()
        self.after(80, self._finish_space)
        return "break"

    def _finish_space(self):
        if not self._space_pending:
            return
        self._space_pending = False
        self._pressed = False
        self._redraw()
        self.invoke()

    def invoke(self):
        if self._state == "normal" and self._command is not None:
            self._command()

    def set_text(self, text):
        self._text = text
        self._text_width = tkfont.Font(font=self._font).measure(text) if text else 0
        self._redraw()

    def set_variant(self, variant):
        self._variant = variant
        self._redraw()

    def set_font(self, font):
        self._font = font
        self._text_width = tkfont.Font(font=self._font).measure(self._text) if self._text else 0
        self._redraw()

    def configure(self, **kwargs):
        if "state" in kwargs:
            self._state = kwargs.pop("state")
            super().configure(cursor="hand2" if self._state == "normal" else "arrow")
        if "text" in kwargs:
            self._text = kwargs.pop("text")
            self._text_width = tkfont.Font(font=self._font).measure(self._text) if self._text else 0
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        if kwargs:
            super().configure(**kwargs)
        self._redraw()


class Chip(Button):
    def __init__(self, master, text="", command=None, selected=False, bg=None, font=None):
        super().__init__(master, text=text, command=command,
                         variant="chip_selected" if selected else "chip",
                         height=34, padx=14, radius=t.RADIUS_CHIP,
                         font=font or t.font(t.SMALL, "bold"), bg=bg)

    def set_selected(self, selected):
        self.set_variant("chip_selected" if selected else "chip")


class PillLabel(tk.Canvas):
    def __init__(self, master, text="", bg=t.CARD, fg=t.MUTED, border=t.LINE,
                 height=30, icon=None, font=None, parent_bg=None, min_width=0):
        self._text = text
        self._fill = bg
        self._fg = fg
        self._border = border
        self._icon = icon
        self._height = height
        self._parent_bg = parent_bg or widget_bg(master)
        self._font_spec = font or t.font(t.SMALL, "bold")
        self._font = tkfont.Font(font=self._font_spec)
        self._min_width = min_width
        super().__init__(master, width=min_width or 80, height=height,
                         bg=self._parent_bg, highlightthickness=0, bd=0)
        self.bind("<Configure>", lambda _event: self._redraw())
        self._redraw()

    def _redraw(self):
        self.delete("all")
        width = max(self.winfo_width(), self._min_width, 1)
        height = self._height
        draw_round_rect(self, 1, 1, width - 1, height - 1, height / 2,
                        self._fill, self._border, 1)
        text_width = self._font.measure(self._text)
        icon_width = 16 if self._icon else 0
        gap = 6 if self._icon and self._text else 0
        group = icon_width + gap + text_width
        start = (width - group) / 2
        if self._icon:
            draw_icon(self, self._icon, start, height / 2 - 8, 16, self._fg, 2)
            start += icon_width + gap
        self.create_text(start, height / 2, anchor="w", text=self._text,
                         fill=self._fg, font=self._font_spec)

    def set_text(self, text):
        self._text = text
        if not self._min_width:
            icon_width = 16 if self._icon else 0
            gap = 6 if self._icon and text else 0
            self.configure(width=max(60, self._font.measure(text) + icon_width + gap + 28))
        self._redraw()

    def set_colors(self, bg=None, fg=None, border=None):
        if bg is not None:
            self._fill = bg
        if fg is not None:
            self._fg = fg
        if border is not None:
            self._border = border
        self._redraw()


class ProgressBar(tk.Canvas):
    def __init__(self, master, height=6, track="#1B5B4E", fill=t.MINT, bg=t.PINE):
        self._ratio = 0.0
        self._track = track
        self._fill = fill
        self._height = height
        super().__init__(master, height=height, bg=bg, highlightthickness=0, bd=0)
        self.bind("<Configure>", lambda _event: self._redraw())

    def set_ratio(self, ratio):
        self._ratio = max(0.0, min(1.0, ratio))
        self._redraw()

    def set_colors(self, track=None, fill=None):
        if track is not None:
            self._track = track
        if fill is not None:
            self._fill = fill
        self._redraw()

    def _redraw(self):
        self.delete("all")
        width = self.winfo_width()
        if width <= 4:
            return
        middle = self._height / 2
        self.create_line(3, middle, width - 3, middle, fill=self._track,
                         width=self._height, capstyle="round")
        if self._ratio > 0:
            end = 3 + (width - 6) * self._ratio
            self.create_line(3, middle, max(3, end), middle, fill=self._fill,
                             width=self._height, capstyle="round")


class ActionCard(tk.Canvas):
    def __init__(self, master, icon, title, subtitle, command,
                 height=104, parent_bg=t.PAPER):
        self._icon = icon
        self._title = title
        self._subtitle = subtitle
        self._command = command
        self._parent_bg = parent_bg
        self._height = height
        self._hover = False
        self._pressed = False
        self._focused = False
        super().__init__(master, height=height, bg=parent_bg,
                         highlightthickness=0, bd=0, takefocus=1, cursor="hand2")
        self.bind("<Configure>", lambda _event: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", lambda _event: (self.invoke(), "break")[1])
        self.bind("<space>", lambda _event: (self.invoke(), "break")[1])

    def _redraw(self):
        self.delete("all")
        width = self.winfo_width()
        height = self.winfo_height()
        if width <= 1:
            width = 160
        fill = t.MINT_SOFT if self._hover else t.CARD
        border = t.PINE if self._hover else t.LINE
        draw_round_rect(self, 1, 1, width - 1, height - 1, t.RADIUS_INNER, fill, border, 1)
        if self._focused:
            draw_round_rect_border(self, 2, 2, width - 2, height - 2,
                                   t.RADIUS_INNER - 1, t.PINE, 2)
        icon_color = t.PINE if self._hover else t.INK
        draw_icon(self, self._icon, 18, 18, 22, icon_color, 2)
        self.create_text(18, 58, anchor="nw", text=self._title,
                         fill=t.INK, font=t.font(t.BODY, "bold"))
        self.create_text(18, 80, anchor="nw", text=self._subtitle,
                         fill=t.MUTED, font=t.font(t.TINY))

    def _on_enter(self, _event):
        self._hover = True
        self._redraw()

    def _on_leave(self, _event):
        self._hover = False
        self._pressed = False
        self._redraw()

    def _on_press(self, _event):
        self.focus_set()
        self._pressed = True

    def _on_release(self, event):
        inside = 0 <= event.x <= self.winfo_width() and 0 <= event.y <= self.winfo_height()
        was_pressed = self._pressed
        self._pressed = False
        if was_pressed and inside:
            self.invoke()

    def _on_focus_in(self, _event):
        self._focused = True
        self._redraw()

    def _on_focus_out(self, _event):
        self._focused = False
        self._redraw()

    def invoke(self):
        if self._command is not None:
            self._command()


class EntryField(tk.Frame):
    def __init__(self, master, label, helper="", show=None, bg=t.CARD, big=False,
                 action=None, action_text="", action_width=96, width=360, prefix=""):
        super().__init__(master, bg=bg)
        self._bg = bg
        self._big = big
        self._field_height = 60 if big else 48
        self._helper_text = helper
        self._error = False
        self._focused = False
        self._action = action
        self._action_width = action_width if action else 0
        self._prefix = prefix
        self._prefix_font = t.font(20 if big else 12)
        self._prefix_width = (tkfont.Font(font=self._prefix_font).measure(prefix + " ")
                              if prefix else 0)
        self._label = tk.Label(self, text=label, bg=bg, fg=t.MUTED,
                               font=t.font(t.SMALL, "bold"), anchor="w")
        self._label.pack(fill="x")
        self._canvas = tk.Canvas(self, height=self._field_height, bg=bg,
                                 highlightthickness=0, bd=0)
        self._canvas.pack(fill="x", pady=(6, 0))
        self._entry = tk.Entry(
            self._canvas, bd=0, relief="flat", bg=bg, fg=t.INK,
            insertbackground=t.PINE, disabledbackground=bg,
            disabledforeground=t.MUTED, font=self._prefix_font,
            show=show or "", highlightthickness=0,
        )
        if prefix:
            self._canvas.create_text(14, self._field_height / 2, anchor="w",
                                     text=prefix, fill=t.MUTED,
                                     font=self._prefix_font)
        self._win = self._canvas.create_window(
            14 + self._prefix_width, self._field_height / 2, anchor="w",
            window=self._entry,
            width=max(20, width - 28 - self._action_width - self._prefix_width),
            height=34 if big else 26,
        )
        self._action_button = None
        if action is not None:
            self._action_button = tk.Button(
                self._canvas, text=action_text, command=self._run_action,
                bd=0, relief="flat", bg=bg, fg=t.PINE, activebackground=t.MINT_SOFT,
                activeforeground=t.PINE, font=t.font(t.SMALL, "bold"),
                cursor="hand2", takefocus=1, highlightthickness=1,
                highlightbackground=bg, highlightcolor=t.PINE, padx=4,
            )
            self._action_button_window = self._canvas.create_window(
                max(20, width - 14), self._field_height / 2, anchor="e",
                window=self._action_button,
            )
        self._helper = tk.Label(self, text=helper, bg=bg, fg=t.MUTED,
                                font=t.font(t.SMALL), anchor="w")
        self._helper.pack(fill="x", pady=(4, 0))
        self._canvas.bind("<Configure>", self._on_resize)
        self._entry.bind("<FocusIn>", self._on_focus_in)
        self._entry.bind("<FocusOut>", self._on_focus_out)
        self._entry.bind("<KeyRelease>", self._on_typing, add="+")
        self._draw_border(width)

    def _run_action(self):
        if self._action is not None:
            self._action()

    def _on_typing(self, _event):
        if self._error and str(self._entry.cget("state")) == "normal":
            self.clear_error()

    def _on_resize(self, event):
        available = max(20, event.width - 28 - self._action_width - self._prefix_width)
        self._canvas.itemconfigure(self._win, width=available)
        self._canvas.coords(self._win, 14 + self._prefix_width,
                            self._field_height / 2)
        if self._action_button is not None:
            self._canvas.coords(self._action_button_window, event.width - 14,
                                self._field_height / 2)
        self._draw_border(event.width)

    def _draw_border(self, width=None):
        width = width or self._canvas.winfo_width()
        if width <= 1:
            return
        height = self._field_height
        disabled = str(self._entry.cget("state")) == "disabled"
        if disabled:
            color, thickness = t.LINE, 1
        elif self._error:
            color, thickness = t.DANGER, 2
        elif self._focused:
            color, thickness = t.PINE, 2
        else:
            color, thickness = t.LINE, 1
        self._canvas.delete("border")
        draw_round_rect(self._canvas, 1, 1, width - 1, height - 1, 12,
                        self._bg, color, thickness, tags="border")
        self._canvas.tag_lower("border")

    def _on_focus_in(self, _event):
        self._focused = True
        self._draw_border()

    def _on_focus_out(self, _event):
        self._focused = False
        self._draw_border()

    def set_helper(self, text, color=t.MUTED):
        self._helper.configure(text=text, fg=color)

    def set_error(self, text):
        self._error = True
        self._helper.configure(text=text, fg=t.DANGER)
        self._draw_border()

    def clear_error(self):
        self._error = False
        self._helper.configure(text=self._helper_text, fg=t.MUTED)
        self._draw_border()

    def set_action_text(self, text):
        if self._action_button is not None:
            self._action_button.configure(text=text)

    def set_state(self, state):
        self._entry.configure(state=state)
        if self._action_button is not None:
            self._action_button.configure(state=state)
        self._draw_border()

    def get(self):
        return self._entry.get()

    def set(self, value):
        self._entry.delete(0, tk.END)
        self._entry.insert(0, value)

    def clear(self):
        self._entry.delete(0, tk.END)

    def focus_set(self):
        self._entry.focus_set()

    def bind(self, sequence, func, add=None):
        return self._entry.bind(sequence, func, add)

    @property
    def entry(self):
        return self._entry

    @property
    def action_button(self):
        return self._action_button


class Card(tk.Canvas):
    def __init__(self, master, bg=t.CARD, border=t.LINE, radius=t.RADIUS_CARD,
                 padding=t.PAD, parent_bg=None, fill_height=False, width=None):
        self._parent_bg = parent_bg or widget_bg(master)
        super().__init__(master, bg=self._parent_bg, highlightthickness=0, bd=0,
                         width=width or 1)
        self._bg = bg
        self._border = border
        self._radius = radius
        self._padding = padding
        self._fill_height = fill_height
        self._last_height = None
        self.body = tk.Frame(self, bg=bg)
        self._window = self.create_window(padding, padding, anchor="nw", window=self.body)
        self.bind("<Configure>", self._on_resize)
        self.body.bind("<Configure>", self._on_body)

    def _on_resize(self, event):
        inner_width = max(1, event.width - 2 * self._padding)
        self.itemconfigure(self._window, width=inner_width)
        if self._fill_height:
            self.itemconfigure(self._window, height=max(1, event.height - 2 * self._padding))
        self._draw(event.width, event.height)

    def _on_body(self, event):
        if self._fill_height:
            return
        wanted = event.height + 2 * self._padding
        if self._last_height is None or abs(self._last_height - wanted) > 1:
            self._last_height = wanted
            self.configure(height=wanted)

    def _draw(self, width, height):
        if width <= 2 or height <= 2:
            return
        self.delete("cardbg")
        if self._border:
            draw_round_rect(self, 1, 1, width - 1, height - 1, self._radius,
                            self._bg, self._border, 1, tags="cardbg")
        else:
            draw_round_rect(self, 1, 1, width - 1, height - 1, self._radius,
                            self._bg, tags="cardbg")
        self.tag_lower("cardbg")


class ScrollFrame(tk.Frame):
    def __init__(self, master, bg=t.PAPER, scroll_style="Slim.Vertical.TScrollbar"):
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0,
                                yscrollincrement=18)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical",
                                       command=self.canvas.yview, style=scroll_style)
        self.content = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window(0, 0, anchor="nw", window=self.content)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self._scrollbar_visible = True
        self.content.bind("<Configure>", self._on_content)
        self.canvas.bind("<Configure>", self._on_canvas)
        self.bind_wheel(self)

    def _on_content(self, _event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.after_idle(self._sync_scrollbar)

    def _on_canvas(self, event):
        self.canvas.itemconfigure(self._window, width=event.width)
        self.after_idle(self._sync_scrollbar)

    def _sync_scrollbar(self):
        if not self.winfo_exists():
            return
        needed = self.content.winfo_reqheight() > self.canvas.winfo_height() + 1
        if needed == self._scrollbar_visible:
            return
        self._scrollbar_visible = needed
        if needed:
            self.scrollbar.pack(side="right", fill="y")
        else:
            self.scrollbar.pack_forget()

    def bind_wheel(self, widget=None):
        widget = widget or self
        widget.bind("<MouseWheel>", self._wheel, add="+")
        for child in widget.winfo_children():
            self.bind_wheel(child)

    def _wheel(self, event):
        if self.content.winfo_reqheight() <= self.canvas.winfo_height():
            return "break"
        direction = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(direction, "units")
        return "break"

    def scroll_to_top(self):
        self.canvas.yview_moveto(0)


class Toast(tk.Canvas):
    def __init__(self, master):
        super().__init__(master, height=40, bg=t.PINE_DEEP,
                         highlightthickness=0, bd=0, takefocus=0)
        self._after = None
        self.bind("<Button-1>", lambda _event: self.hide())

    def show(self, text, kind="default"):
        colors = {
            "default": (t.PINE_DEEP, t.ON_DARK),
            "success": (t.SUCCESS, t.ON_DARK),
            "danger": (t.DANGER, t.ON_DARK),
        }
        background, foreground = colors.get(kind, colors["default"])
        font = t.font(t.SMALL, "bold")
        text_width = tkfont.Font(font=font).measure(text)
        icon = "check" if kind == "success" else "alert" if kind == "danger" else None
        icon_width = 18 if icon else 0
        gap = 8 if icon else 0
        width = text_width + icon_width + gap + 44
        self.configure(width=max(width, 160), height=40, bg=background)
        self.delete("all")
        draw_round_rect(self, 1, 1, max(width, 160) - 1, 39, 19, background)
        start = (max(width, 160) - (icon_width + gap + text_width)) / 2
        if icon:
            draw_icon(self, icon, start, 11, 18, foreground, 2)
            start += icon_width + gap
        self.create_text(start, 20, anchor="w", text=text,
                         fill=foreground, font=font)
        self.place(relx=0.5, rely=1.0, anchor="s", y=-22)
        self.tk.call("raise", self._w)
        if self._after is not None:
            self.after_cancel(self._after)
        self._after = self.after(2600, self.hide)

    def hide(self):
        self.place_forget()
        if self._after is not None:
            self.after_cancel(self._after)
            self._after = None


class Sheet(tk.Toplevel):
    def __init__(self, master, title, width=520):
        super().__init__(master)
        self.withdraw()
        self.title(f"{title} | ATM ROOT IDN")
        self.configure(bg=t.PAPER)
        self.resizable(False, False)
        self.transient(master)
        self._width = width
        self._title_text = title
        self._container = tk.Frame(self, bg=t.CARD)
        self._container.pack(fill="both", expand=True, padx=10, pady=10)
        header = tk.Frame(self._container, bg=t.CARD)
        header.pack(fill="x", padx=24, pady=(20, 0))
        self._title = tk.Label(header, text=title, bg=t.CARD, fg=t.INK,
                               font=t.font(t.H2, "bold"), anchor="w")
        self._title.pack(side="left")
        self.body = tk.Frame(self._container, bg=t.CARD)
        self.body.pack(fill="both", expand=True, padx=24, pady=(10, 0))
        self.footer = tk.Frame(self._container, bg=t.CARD)
        self.footer.pack(fill="x", padx=24, pady=(16, 20))
        self._guard = None
        self._add_guard()
        self.bind("<Escape>", lambda _event: self.close())
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.update_idletasks()
        self._center()

    def present(self):
        self.update_idletasks()
        self._center()
        self.deiconify()
        self.lift()
        self.focus_force()
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.after(60, self._refit)

    def _refit(self, attempts=2):
        if not self.winfo_exists():
            return
        self.update_idletasks()
        if abs(self.winfo_reqheight() - self.winfo_height()) > 2 and attempts > 0:
            self._center()
            self.after(40, lambda: self._refit(attempts - 1))

    def _add_guard(self):
        if self._guard is not None and self._guard.winfo_exists():
            self._guard.destroy()
        self._guard = tk.Frame(self.body, bg=t.CARD, width=self._width - 68, height=1)
        self._guard.pack(anchor="w")
        self._guard.pack_propagate(False)

    def clear(self):
        for child in self.body.winfo_children():
            child.destroy()
        for child in self.footer.winfo_children():
            child.destroy()
        self._add_guard()

    def set_title(self, text):
        self._title_text = text
        self._title.configure(text=text)
        self.title(f"{text} | ATM ROOT IDN")

    def fit(self):
        self.update_idletasks()
        self._center()
        self.after(40, self._refit)

    def _center(self):
        width = self._width
        height = self.winfo_reqheight()
        master = self.master
        x = master.winfo_rootx() + (master.winfo_width() - width) // 2
        y = master.winfo_rooty() + (master.winfo_height() - height) // 2
        x = max(0, min(x, self.winfo_screenwidth() - width))
        y = max(0, min(y, self.winfo_screenheight() - height))
        self.geometry(f"{width}x{height}+{x}+{y}")

    def close(self):
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()

