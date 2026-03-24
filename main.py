"""
Apex Trader — Paper Trading Simulator
Entry point.
"""

import tkinter as tk
import sys
import os

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(__file__))

from src.utils.theme import Theme
from src.ui.login import SplashScreen, LoginScreen


def launch_app(username: str):
    """Start the main application window."""
    from src.ui.app import AppWindow
    app = AppWindow(username=username)
    app.mainloop()


def show_login():
    """Show the login window."""
    C = Theme.colors()
    root = tk.Tk()
    root.title("Apex Trader — Login")
    root.configure(bg=C["bg_primary"])

    # Center window
    w, h = 900, 600
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
    root.minsize(w, h)

    def on_login(username: str):
        root.destroy()
        launch_app(username)

    login = LoginScreen(root, on_login=on_login)
    login.pack(fill="both", expand=True)

    # Show splash first
    def show_splash():
        splash = SplashScreen(root, on_done=lambda: None)
        splash.wait_window()

    root.after(100, show_splash)
    root.mainloop()


if __name__ == "__main__":
    # Default to dark theme
    Theme.set_mode("dark")
    show_login()
