"""
Settings page.
"""

import tkinter as tk
from tkinter import messagebox
from src.utils.theme import Theme
from src.ui.widgets import SeparatorH


class SettingsPage(tk.Frame):
    def __init__(self, parent, app, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._app = app
        self._C = C
        self._build()

    def _build(self):
        C = self._C

        header = tk.Frame(self, bg=C["bg_primary"], pady=14)
        header.pack(fill="x", padx=24)
        tk.Label(
            header, text="Settings",
            bg=C["bg_primary"], fg=C["text_primary"],
            font=(C["font_family"], 18, "bold"),
        ).pack(side="left")

        SeparatorH(self).pack(fill="x", padx=24, pady=4)

        container = tk.Frame(self, bg=C["bg_primary"])
        container.pack(fill="both", expand=True, padx=24, pady=12)

        # Account section
        self._section(container, "Account", [
            self._account_info_row,
            self._starting_balance_row,
            self._reset_account_row,
        ])

        # Appearance section
        self._section(container, "Appearance", [
            self._theme_row,
        ])

        # Data section
        self._section(container, "Data", [
            self._clear_history_row,
        ])

        # About
        self._section(container, "About", [
            self._about_row,
        ])

    def _section(self, parent, title: str, builders: list):
        C = self._C

        sec = tk.Frame(parent, bg=C["bg_card"], pady=0)
        sec.pack(fill="x", pady=(0, 12))

        tk.Label(
            sec, text=title,
            bg=C["bg_card"], fg=C["text_secondary"],
            font=(C["font_family"], 9, "bold"),
            padx=16, pady=8,
        ).pack(anchor="w")

        SeparatorH(sec).pack(fill="x")

        for i, builder in enumerate(builders):
            row = builder(sec)
            if row:
                row.pack(fill="x", padx=16, pady=8)
            if i < len(builders) - 1:
                SeparatorH(sec).pack(fill="x", padx=16)

    def _account_info_row(self, parent):
        C = self._C
        row = tk.Frame(parent, bg=C["bg_card"])

        tk.Label(row, text="Account Name",
                 bg=C["bg_card"], fg=C["text_primary"],
                 font=(C["font_family"], 10)).pack(side="left")

        name = self._app.username or "Trader"
        tk.Label(row, text=name,
                 bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 10)).pack(side="right")
        return row

    def _starting_balance_row(self, parent):
        C = self._C
        row = tk.Frame(parent, bg=C["bg_card"])

        tk.Label(row, text="Starting Balance",
                 bg=C["bg_card"], fg=C["text_primary"],
                 font=(C["font_family"], 10)).pack(side="left")

        right_f = tk.Frame(row, bg=C["bg_card"])
        right_f.pack(side="right")

        border = tk.Frame(right_f, bg=C["border"], pady=1, padx=1)
        border.pack(side="left", padx=(0, 8))
        self._balance_var = tk.StringVar(value=str(int(self._app.portfolio.starting_cash)))
        entry = tk.Entry(
            border, textvariable=self._balance_var,
            bg=C["bg_input"], fg=C["text_primary"],
            insertbackground=C["text_primary"],
            relief="flat", font=(C["font_family"], 10), width=12, justify="right",
        )
        entry.pack(ipady=5, padx=6)

        save_btn = tk.Frame(right_f, bg=C["btn_primary"], cursor="hand2")
        save_btn.pack(side="left")
        save_lbl = tk.Label(save_btn, text="Set", bg=C["btn_primary"], fg="white",
                             font=(C["font_family"], 9, "bold"), padx=10, pady=5)
        save_lbl.pack()
        for w in [save_btn, save_lbl]:
            w.bind("<Button-1>", lambda e: self._set_balance())

        return row

    def _reset_account_row(self, parent):
        C = self._C
        row = tk.Frame(parent, bg=C["bg_card"])

        left = tk.Frame(row, bg=C["bg_card"])
        left.pack(side="left")
        tk.Label(left, text="Reset Paper Account",
                 bg=C["bg_card"], fg=C["text_primary"],
                 font=(C["font_family"], 10)).pack(anchor="w")
        tk.Label(left, text="Clear all holdings and reset to starting balance",
                 bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8)).pack(anchor="w")

        reset_btn = tk.Frame(row, bg=C["bear"], cursor="hand2")
        reset_btn.pack(side="right")
        reset_lbl = tk.Label(reset_btn, text="Reset Account",
                              bg=C["bear"], fg="white",
                              font=(C["font_family"], 9, "bold"), padx=12, pady=6)
        reset_lbl.pack()
        for w in [reset_btn, reset_lbl]:
            w.bind("<Button-1>", lambda e: self._reset_account())
            w.bind("<Enter>", lambda e: [reset_btn.config(bg=C["bear_dark"]),
                                          reset_lbl.config(bg=C["bear_dark"])])
            w.bind("<Leave>", lambda e: [reset_btn.config(bg=C["bear"]),
                                          reset_lbl.config(bg=C["bear"])])

        return row

    def _theme_row(self, parent):
        C = self._C
        row = tk.Frame(parent, bg=C["bg_card"])

        tk.Label(row, text="Color Theme",
                 bg=C["bg_card"], fg=C["text_primary"],
                 font=(C["font_family"], 10)).pack(side="left")

        self._theme_var = tk.StringVar(value=Theme.mode())
        toggle_frame = tk.Frame(row, bg=C["bg_input"])
        toggle_frame.pack(side="right")

        for mode in ["dark", "light"]:
            is_active = (mode == Theme.mode())
            bg_c = C["btn_primary"] if is_active else C["bg_input"]
            fg_c = "white" if is_active else C["text_secondary"]
            btn = tk.Label(toggle_frame, text=mode.capitalize(),
                           bg=bg_c, fg=fg_c,
                           font=(C["font_family"], 9, "bold"),
                           padx=12, pady=5, cursor="hand2")
            btn.pack(side="left")
            btn.bind("<Button-1>", lambda e, m=mode: self._set_theme(m))

        return row

    def _clear_history_row(self, parent):
        C = self._C
        row = tk.Frame(parent, bg=C["bg_card"])

        left = tk.Frame(row, bg=C["bg_card"])
        left.pack(side="left")
        tk.Label(left, text="Clear Trade History",
                 bg=C["bg_card"], fg=C["text_primary"],
                 font=(C["font_family"], 10)).pack(anchor="w")
        tk.Label(left, text="Permanently delete all recorded trades",
                 bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 8)).pack(anchor="w")

        btn = tk.Frame(row, bg=C["btn_neutral"], cursor="hand2")
        btn.pack(side="right")
        lbl = tk.Label(btn, text="Clear History",
                        bg=C["btn_neutral"], fg=C["text_secondary"],
                        font=(C["font_family"], 9, "bold"), padx=12, pady=6)
        lbl.pack()
        for w in [btn, lbl]:
            w.bind("<Button-1>", lambda e: self._clear_history())

        return row

    def _about_row(self, parent):
        C = self._C
        row = tk.Frame(parent, bg=C["bg_card"])

        tk.Label(row, text="Apex Trader Paper Trading Simulator",
                 bg=C["bg_card"], fg=C["text_primary"],
                 font=(C["font_family"], 10)).pack(side="left")
        tk.Label(row, text="v1.0.0",
                 bg=C["bg_card"], fg=C["text_muted"],
                 font=(C["font_family"], 9)).pack(side="right")
        return row

    def _set_balance(self):
        try:
            val = float(self._balance_var.get().replace(",", ""))
            if val < 1000:
                messagebox.showwarning("Invalid", "Starting balance must be at least $1,000")
                return
            self._app.portfolio.starting_cash = val
            self._app.portfolio.save()
            messagebox.showinfo("Saved", f"Starting balance set to ${val:,.2f}.\nReset account to apply.")
        except ValueError:
            messagebox.showerror("Error", "Please enter a valid number")

    def _reset_account(self):
        if messagebox.askyesno(
            "Reset Account",
            "Are you sure you want to reset your paper trading account?\n\nAll holdings will be cleared.",
            icon="warning",
        ):
            self._app.portfolio.reset()
            self._app.trade_history.clear()
            self._app.update_topbar()
            messagebox.showinfo("Reset", f"Account reset to ${self._app.portfolio.cash:,.2f}")

    def _clear_history(self):
        if messagebox.askyesno("Clear History", "Delete all trade history records?", icon="warning"):
            self._app.trade_history.clear()
            messagebox.showinfo("Cleared", "Trade history cleared.")

    def _set_theme(self, mode: str):
        Theme.set_mode(mode)
        messagebox.showinfo(
            "Theme Changed",
            f"Theme set to {mode.capitalize()}.\nPlease restart the app to apply.",
        )

    def on_show(self):
        pass
