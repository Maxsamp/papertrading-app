"""
Login / splash screen.
"""

import tkinter as tk
from tkinter import ttk
import threading
import time
from src.utils.theme import Theme


class SplashScreen(tk.Toplevel):
    """Animated splash screen."""

    def __init__(self, parent, on_done):
        super().__init__(parent)
        self._on_done = on_done
        C = Theme.colors()

        self.overrideredirect(True)
        self.configure(bg=C["bg_primary"])

        # Center
        w, h = 480, 300
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        # Logo area
        logo_frame = tk.Frame(self, bg=C["bg_primary"])
        logo_frame.pack(expand=True, fill="both")

        tk.Label(
            logo_frame, text="◈",
            bg=C["bg_primary"], fg=C["accent_blue"],
            font=("Segoe UI Emoji", 48),
        ).pack(pady=(50, 8))

        tk.Label(
            logo_frame, text="APEX TRADER",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 22, "bold"),
        ).pack()

        tk.Label(
            logo_frame, text="Paper Trading Simulator",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 10),
        ).pack(pady=(4, 30))

        # Progress bar
        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Splash.Horizontal.TProgressbar",
            troughcolor=C["bg_secondary"],
            background=C["accent_blue"],
            thickness=3,
        )
        self._progress = ttk.Progressbar(
            logo_frame, orient="horizontal", length=200, mode="indeterminate",
            style="Splash.Horizontal.TProgressbar",
        )
        self._progress.pack()
        self._progress.start(12)

        self._status = tk.Label(
            logo_frame, text="Initializing...",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 8),
        )
        self._status.pack(pady=8)

        self.lift()
        self.after(2200, self._finish)

    def _finish(self):
        self._progress.stop()
        self.destroy()
        self._on_done()


class LoginScreen(tk.Frame):
    """Clean login frame."""

    def __init__(self, parent, on_login, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._on_login = on_login
        self._C = C
        self._build()

    def _build(self):
        C = self._C

        # Center container
        container = tk.Frame(self, bg=C["bg_primary"])
        container.place(relx=0.5, rely=0.5, anchor="center")

        # Logo
        tk.Label(
            container, text="◈",
            bg=C["bg_primary"], fg=C["accent_blue"],
            font=("Segoe UI Emoji", 40),
        ).pack(pady=(0, 6))

        tk.Label(
            container, text="APEX TRADER",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 24, "bold"),
        ).pack()

        tk.Label(
            container, text="Paper Trading Platform",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 10),
        ).pack(pady=(2, 30))

        # Card
        card = tk.Frame(container, bg=C["bg_card"], padx=40, pady=36)
        card.pack(ipadx=0, ipady=0)

        tk.Label(
            card, text="Welcome Back",
            bg=C["bg_card"], fg=C["text_primary"],
            font=(C["font_family"], 14, "bold"),
        ).pack(anchor="w", pady=(0, 4))

        tk.Label(
            card, text="Enter your username to continue",
            bg=C["bg_card"], fg=C["text_muted"],
            font=(C["font_family"], 9),
        ).pack(anchor="w", pady=(0, 20))

        # Username field
        tk.Label(
            card, text="USERNAME",
            bg=C["bg_card"], fg=C["text_muted"],
            font=(C["font_family"], 8, "bold"),
        ).pack(anchor="w")

        entry_frame = tk.Frame(card, bg=C["border"], pady=1, padx=1)
        entry_frame.pack(fill="x", pady=(4, 16))

        self._username_var = tk.StringVar(value="Trader")
        entry = tk.Entry(
            entry_frame,
            textvariable=self._username_var,
            bg=C["bg_input"],
            fg=C["text_primary"],
            insertbackground=C["text_primary"],
            relief="flat",
            font=(C["font_family"], 11),
            width=28,
        )
        entry.pack(ipady=8, padx=8)
        entry.bind("<Return>", lambda e: self._login())
        entry.focus_set()

        # Error label
        self._error_label = tk.Label(
            card, text="", bg=C["bg_card"], fg=C["bear"],
            font=(C["font_family"], 9),
        )
        self._error_label.pack(pady=(0, 8))

        # Login button
        btn_frame = tk.Frame(card, bg=C["btn_primary"], cursor="hand2")
        btn_frame.pack(fill="x")
        btn_label = tk.Label(
            btn_frame, text="Sign In  →",
            bg=C["btn_primary"], fg="white",
            font=(C["font_family"], 11, "bold"),
            pady=10,
        )
        btn_label.pack(fill="x")

        for w in [btn_frame, btn_label]:
            w.bind("<Button-1>", lambda e: self._login())
            w.bind("<Enter>", lambda e: [btn_frame.config(bg=C["btn_primary_hover"]),
                                          btn_label.config(bg=C["btn_primary_hover"])])
            w.bind("<Leave>", lambda e: [btn_frame.config(bg=C["btn_primary"]),
                                          btn_label.config(bg=C["btn_primary"])])

        # Footer
        tk.Label(
            container,
            text="Paper trading only • No real money involved",
            bg=C["bg_primary"], fg=C["text_muted"],
            font=(C["font_family"], 8),
        ).pack(pady=(16, 0))

    def _login(self):
        name = self._username_var.get().strip()
        if not name:
            self._error_label.config(text="Please enter a username")
            return
        self._error_label.config(text="")
        self._on_login(name)
