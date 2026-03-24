"""
Reusable custom Tkinter widgets for the trading platform.
"""

import tkinter as tk
from tkinter import ttk
from src.utils.theme import Theme


class DarkButton(tk.Frame):
    """A stylized button with hover effect."""

    def __init__(self, parent, text="", command=None, style="primary",
                 width=None, height=32, **kwargs):
        C = Theme.colors()
        color_map = {
            "primary": (C["btn_primary"], C["btn_primary_hover"], C["bg_primary"]),
            "buy":     (C["btn_buy"],     C["btn_buy_hover"],     C["bg_primary"]),
            "sell":    (C["btn_sell"],    C["btn_sell_hover"],    C["bg_primary"]),
            "neutral": (C["btn_neutral"], C["btn_neutral_hover"], C["text_primary"]),
            "ghost":   (C["bg_primary"],  C["bg_hover"],          C["text_secondary"]),
        }
        bg, bg_h, fg = color_map.get(style, color_map["primary"])

        super().__init__(parent, bg=bg, cursor="hand2", **kwargs)
        self._bg = bg
        self._bg_h = bg_h
        self._command = command

        self._label = tk.Label(
            self, text=text, bg=bg, fg=fg,
            font=(C["font_family"], 10, "bold"),
            padx=16, pady=4,
        )
        if width:
            self._label.config(width=width)
        self._label.pack(expand=True, fill="both")

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)
        self._label.bind("<Enter>", self._on_enter)
        self._label.bind("<Leave>", self._on_leave)
        self._label.bind("<Button-1>", self._on_click)

    def _on_enter(self, e=None):
        self.config(bg=self._bg_h)
        self._label.config(bg=self._bg_h)

    def _on_leave(self, e=None):
        self.config(bg=self._bg)
        self._label.config(bg=self._bg)

    def _on_click(self, e=None):
        if self._command:
            self._command()

    def config_text(self, text: str):
        self._label.config(text=text)


class Card(tk.Frame):
    """Rounded card container."""

    def __init__(self, parent, **kwargs):
        C = Theme.colors()
        bg = kwargs.pop("bg", C["bg_card"])
        super().__init__(parent, bg=bg, **kwargs)


class StatCard(tk.Frame):
    """Small stat display card."""

    def __init__(self, parent, label: str, value: str = "--", color: str = None, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_card"], padx=16, pady=10, **kwargs)

        tk.Label(self, text=label, bg=C["bg_card"],
                 fg=C["text_muted"], font=(C["font_family"], 8)).pack(anchor="w")

        self._value_var = tk.StringVar(value=value)
        self._value_label = tk.Label(
            self, textvariable=self._value_var,
            bg=C["bg_card"],
            fg=color or C["text_primary"],
            font=(C["font_family"], 14, "bold"),
        )
        self._value_label.pack(anchor="w")

    def update_value(self, value: str, color: str = None):
        self._value_var.set(value)
        if color:
            self._value_label.config(fg=color)


class SeparatorH(tk.Frame):
    def __init__(self, parent, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["border"], height=1, **kwargs)


class SidebarItem(tk.Frame):
    """Sidebar navigation item."""

    def __init__(self, parent, icon: str, text: str, command=None, active: bool = False, **kwargs):
        C = Theme.colors()
        bg = C["sidebar_active"] if active else C["sidebar_bg"]
        super().__init__(parent, bg=bg, cursor="hand2", **kwargs)

        self._bg = bg
        self._active_bg = C["sidebar_active"]
        self._hover_bg = C["sidebar_hover"]
        self._command = command
        self._active = active
        self._C = C

        inner = tk.Frame(self, bg=bg)
        inner.pack(fill="x", padx=12, pady=8)

        tk.Label(inner, text=icon, bg=bg, fg=C["text_accent"] if active else C["text_secondary"],
                 font=("Segoe UI Emoji", 13)).pack(side="left", padx=(0, 10))
        self._text_label = tk.Label(
            inner, text=text, bg=bg,
            fg=C["text_primary"] if active else C["text_secondary"],
            font=(C["font_family"], 10, "bold" if active else "normal"),
            anchor="w",
        )
        self._text_label.pack(side="left", fill="x", expand=True)

        for w in [self, inner] + list(inner.winfo_children()):
            w.bind("<Enter>", self._on_enter)
            w.bind("<Leave>", self._on_leave)
            w.bind("<Button-1>", self._on_click)

    def _on_enter(self, e=None):
        if not self._active:
            self._set_bg(self._hover_bg)

    def _on_leave(self, e=None):
        if not self._active:
            self._set_bg(self._C["sidebar_bg"])

    def _on_click(self, e=None):
        if self._command:
            self._command()

    def _set_bg(self, color: str):
        self.config(bg=color)
        for w in self.winfo_children():
            try:
                w.config(bg=color)
                for c in w.winfo_children():
                    try:
                        c.config(bg=color)
                    except Exception:
                        pass
            except Exception:
                pass

    def set_active(self, active: bool):
        self._active = active
        C = self._C
        bg = C["sidebar_active"] if active else C["sidebar_bg"]
        self._set_bg(bg)


class StyledEntry(tk.Entry):
    """Dark-styled entry widget."""

    def __init__(self, parent, placeholder: str = "", **kwargs):
        C = Theme.colors()
        super().__init__(
            parent,
            bg=C["bg_input"],
            fg=C["text_primary"],
            insertbackground=C["text_primary"],
            relief="flat",
            font=(C["font_family"], 11),
            **kwargs,
        )
        self._placeholder = placeholder
        self._C = C
        self._has_placeholder = False

        if placeholder:
            self._show_placeholder()
            self.bind("<FocusIn>", self._on_focus_in)
            self.bind("<FocusOut>", self._on_focus_out)

    def _show_placeholder(self):
        self.delete(0, "end")
        self.insert(0, self._placeholder)
        self.config(fg=self._C["text_muted"])
        self._has_placeholder = True

    def _on_focus_in(self, e=None):
        if self._has_placeholder:
            self.delete(0, "end")
            self.config(fg=self._C["text_primary"])
            self._has_placeholder = False

    def _on_focus_out(self, e=None):
        if not self.get():
            self._show_placeholder()

    def get_value(self) -> str:
        if self._has_placeholder:
            return ""
        return self.get()


class StyledTable(tk.Frame):
    """Simple dark-styled table using Treeview."""

    def __init__(self, parent, columns: list, **kwargs):
        C = Theme.colors()
        super().__init__(parent, bg=C["bg_primary"], **kwargs)
        self._C = C

        style = ttk.Style()
        style.theme_use("default")
        style.configure(
            "Dark.Treeview",
            background=C["bg_primary"],
            foreground=C["text_primary"],
            fieldbackground=C["bg_primary"],
            borderwidth=0,
            rowheight=28,
            font=(C["font_family"], 9),
        )
        style.configure(
            "Dark.Treeview.Heading",
            background=C["table_header"],
            foreground=C["text_muted"],
            font=(C["font_family"], 9, "bold"),
            relief="flat",
            borderwidth=0,
        )
        style.map("Dark.Treeview",
                  background=[("selected", C["table_select"])],
                  foreground=[("selected", C["text_primary"])])
        style.map("Dark.Treeview.Heading",
                  background=[("active", C["bg_hover"])])

        self._tree = ttk.Treeview(
            self,
            columns=[c["id"] for c in columns],
            show="headings",
            style="Dark.Treeview",
            selectmode="browse",
        )

        for col in columns:
            self._tree.heading(col["id"], text=col.get("text", col["id"]),
                               anchor=col.get("anchor", "w"))
            self._tree.column(col["id"], width=col.get("width", 100),
                               anchor=col.get("anchor", "w"), minwidth=50)

        scroll = ttk.Scrollbar(self, orient="vertical", command=self._tree.yview)
        self._tree.configure(yscrollcommand=scroll.set)

        self._tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self._tree.tag_configure("bull", foreground=C["bull"])
        self._tree.tag_configure("bear", foreground=C["bear"])
        self._tree.tag_configure("odd", background=C["table_row_odd"])
        self._tree.tag_configure("even", background=C["table_row_even"])

    @property
    def tree(self) -> ttk.Treeview:
        return self._tree

    def clear(self):
        for item in self._tree.get_children():
            self._tree.delete(item)

    def add_row(self, values: list, tags: tuple = (), row_index: int = 0):
        row_tag = "even" if row_index % 2 == 0 else "odd"
        self._tree.insert("", "end", values=values, tags=(row_tag,) + tags)

    def bind_select(self, callback):
        self._tree.bind("<<TreeviewSelect>>", callback)

    def selected_values(self):
        sel = self._tree.selection()
        if sel:
            return self._tree.item(sel[0])["values"]
        return None
