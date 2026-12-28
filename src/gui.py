"""
Graphical user interface for the Password Generator application.

This module provides a tkinter-based GUI that allows users to:
- Generate cryptographically secure passwords
- Adjust password length and character types
- Evaluate password strength in real-time
- Copy password to clipboard
- Save passwords to a file with service name and login/email

The GUI interacts with the generator module for all core logic.
"""

import json
import os
import urllib.request
import tkinter as tk
import webbrowser
import datetime
import tempfile
import shutil
from datetime import datetime, timedelta
from tkinter import ttk
from tkinter import filedialog
from tkinter import messagebox

from src.generator import build_character_pool, generate_password, check_strength, load_passwords, save_passwords
from src.generator import SETTINGS_FILE
from src.config import APP_VERSION, GITHUB_API_URL


def safe_read_settings() -> dict:
    """
    Safely read settings from settings.json.

    Uses:
        SETTINGS_FILE (from src.generator) - path to the settings file.

    Returns:
        A dictionary with settings, or an empty dict on failure.
    """
    try:
        if os.path.exists(SETTINGS_FILE):
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def safe_write_settings(data: dict) -> None:
    """
    Safely write settings to settings.json using a temporary file

    Uses:
        SETTINGS_FILE (from src.generator) - Path to the settings file.

    Args:
        data: Dictionary with settings to save.
    """
    try:
        # Create a temporary file in the current directory
        fd, temp_path = tempfile.mkstemp(suffix=".json", prefix="settings_", dir=os.path.dirname(SETTINGS_FILE))
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        shutil.move(temp_path, SETTINGS_FILE)
    except Exception:
        pass


def check_for_updates() -> None:
    """
    Check for new versions on GitHub.

    Uses:
        APP_VERSION, GITHUB_API_URL (from src.config).
        sate_read_settings, safe_write_settings - for reading/writing settings.

    Behavior:
        - Reads the last dismissed timestamp from settings.json
        - If less than 24 hours have passed, skip the check
        - Otherwise, fetches the latest release from GitHub API
        - Shows a notification if a new version is available
    """
    data = safe_read_settings()

    # Check if the user has dismissed the notification within the last 24 hours
    if data.get("app_version") != APP_VERSION:
        safe_write_settings({"app_version": APP_VERSION})
        return

    last_dismissed = data.get("last_dismissed")
    if last_dismissed:
        saved_time = datetime.strptime(last_dismissed, "%Y-%m-%d %H:%M:%S")
        if datetime.now() - saved_time < timedelta(hours=24):
            return  # Skip the update check

    # Fetch the latest release from GitHub
    try:
        url = GITHUB_API_URL
        response = urllib.request.urlopen(url)
        data = response.read()
        text = data.decode('utf-8')
        json_data = json.loads(text)
        latest_version = json_data['tag_name']

        if latest_version != APP_VERSION:
            result = messagebox.askyesnocancel(
                "Update available!",
                f"Version {latest_version} is already available.\nDo you want to open "
                f"the download page?"
            )
            if result:
                import webbrowser
                webbrowser.open("https://github.com/cynicznykot/PasswordGenerator/releases/latest")
            elif result is False:
                # Save the dismissal timestamp
                safe_write_settings({
                    "last_dismissed": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "app_version": APP_VERSION
                })
    except Exception:
        pass


def save_dismiss_time() -> None:
    """
    Save the current time app version to settings.json.

    Uses:
        SETTINGS_FILE (from src.generator) - path to the settings file.
        APP_VERSION (from src.config) - current app version.
        datetime.now - to get current time.
    """
    now_time = datetime.now()
    save_time = now_time.strftime("%Y-%m-%d %H:%M:%S")

    data = {"last_dismissed": save_time, "app_version": APP_VERSION}

    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def sort_treeview(tree: ttk.Treeview, col: str, reverse: bool) -> None:
    """
    Sort treeview by column and update header indicators.

    Uses:
        tree.set - to read cell values.
        tree.move - to reorder rows.
        tree.heading - to update header text and command.

    Args:
        tree: The Treeview widget to sort.
        col: Column name ('Service', 'Login', or 'Password').
        reverse: if True, sort in descending order.
    """
    for c in ("Service", "Login", "Password"):
        tree.heading(col, text=c)

    data = [(tree.set(child, col), child) for child in tree.get_children('')]
    data.sort(key=lambda item: item[0].lower(), reverse=reverse)

    for index, (_, child) in enumerate(data):
        tree.move(child, '', index)

    arrow = " ▲" if not reverse else " ▼"
    tree.heading(col, text=col + arrow)

    tree.heading(col, command=lambda: sort_treeview(tree, col, not reverse))


def show_passwords(root: tk.Tk, theme: str) -> None:
    """
    Open a new window displaying all saved passwords.

    Uses:
        load_password_file_path - to get the last used file path.
        save_password_file_path - to persist the selected path.
        load_passwords - to load passwords from the file.
        check_strength - to filter by strength.
        sort_treeview, edit_password, delete_selected_password,
        export_passwords, copy_selected_password - for actions.
        messagebox - for error/info dialogs.

    Args:
        root: The parent Tkinter window.
        theme: Current theme ('light' or 'dark').
    """
    win = tk.Toplevel(root)
    win.title("Your Passwords")
    win.geometry("750x600")

    style = ttk.Style()

    if theme == 'light':
        win.configure(bg='#f0f0f0')
        style.configure('TLabel', background='#f0f0f0', foreground='black')
        style.configure('TFrame', background='#f0f0f0')
        style.configure('TButton', background='#f0f0f0', foreground='black')
        style.configure('TEntry', fieldbackground='white', foreground='black')
        style.configure("Treeview", background='white', foreground='black', fieldbackground='white')
        style.configure("Treeview.Heading", background='#f0f0f0', foreground='black')
    else:
        win.configure(bg='#1e1e1e')
        style.configure('TLabel', background='#1e1e1e', foreground='white')
        style.configure('TFrame', background='#1e1e1e')
        style.configure('TButton', background='#1e1e1e', foreground='white')
        style.configure('TEntry', fieldbackground='#2d2d2d', foreground='white')
        style.configure("Treeview", background='#2d2d2d', foreground='white', fieldbackground='#2d2d2d')
        style.configure("Treeview.Heading", background='#1e1e1e', foreground='white')

    # Try to load the previously used file path
    file_path = load_password_file_path()

    file_path_var = [file_path]

    # If the file no longer exists, ask the user to select a new one
    if file_path and not os.path.exists(file_path):
        file_path = None

    if not file_path:
        file_path = filedialog.askopenfilename(
            title="Select passwords file",
            filetypes=[
                ("All supported", "*.txt *.csv *.json *.docx *.pdf"),
                ("Text files", "*.txt"),
                ("CSV files", "*.csv"),
                ("JSON files", "*.json"),
                ("Word files", "*.docx"),
                ("PDF files", "*.pdf"),
                ("All files", "*.*")
            ]
        )

    if not file_path:
        win.destroy()
        return  # User canceled

    # Load passwords from the selected file
    try:
        all_passwords = load_passwords(file_path)
    except ValueError as e:
        messagebox.showerror('Error', str(e), parent=win)
        win.destroy()
        return

    if not all_passwords:
        tk.Label(win, text="No passwords found.", font=('Arial', 14)).pack(pady=20)
        return

    file_path_var[0] = file_path
    save_password_file_path(file_path)

    # --- Search bar ---
    search_frame = ttk.Frame(win)
    search_frame.pack(fill='x', padx=10, pady=10)

    ttk.Label(search_frame, text="Search by service:").pack(side='left', padx=5)

    search_entry = ttk.Entry(search_frame, width=30)
    search_entry.pack(side='left', padx=5)

    ttk.Label(search_frame, text="Filter by strength:").pack(side='left', padx=5)

    strength_var = tk.StringVar(value="All")
    strength_combo = ttk.Combobox(
        search_frame,
        textvariable=strength_var,
        values=["All", "Not Safe", "Moderate", "Very Strong"],
        state="readonly",
        width=12
    )
    strength_combo.pack(side='left', padx=5)

    def open_new_file() -> None:
        """
        Open a new passwords file and refresh the table.

        Uses:
            load_passwords - to load passwords from the new file.
            file_path_var - updated only after successful load.
            all_passwords - cleared and extended with new data.
            tree - to refresh table rows.
            save_password_file_path - to save the new path.
            messagebox - for error/info dialogs.

        Updates:
            file_path_var[0], all_passwords, tree rows.
        """
        nonlocal all_passwords

        new_path = filedialog.askopenfilename(
            title="Select passwords file",
            filetypes=[
                ("All supported", "*.txt *.csv *.json *.docx *.pdf"),
                ("Text files", "*.txt"),
                ("CSV files", "*.csv"),
                ("JSON files", "*.json"),
                ("Word files", "*.docx"),
                ("PDF files", "*.pdf")
            ],
            parent=win
        )

        if not new_path:
            return

        try:
            new_passwords = load_passwords(new_path)
        except ValueError as e:
            messagebox.showerror('Error', str(e), parent=win)
            return

        if not new_passwords:
            messagebox.showinfo("Open File", "No passwords found in file", parent=win)
            return

        file_path_var[0] = new_path
        all_passwords.clear()
        all_passwords.extend(new_passwords)

        for row in tree.get_children():
            tree.delete(row)

        for p in all_passwords:
            tree.insert("", "end", values=(p["service"], p["login"], p["password"]))

        save_password_file_path(new_path)

        messagebox.showinfo("Open File", f"✅ Loaded {len(all_passwords)} passwords", parent=win)

    def filter_passwords() -> None:
        """
        Filter the table by service name and password strength.

        Uses:
            search_entry - to get the search query.
            strength_var - to get the strength filter.
            all_passwords - source data.
            check_strength - to compute strength.
            tree - to refresh table rows.
        """
        query = search_entry.get().strip().lower()
        strength_filter = strength_var.get()

        for row in tree.get_children():
            tree.delete(row)

        filtered = []
        for p in all_passwords:
            if query not in p["service"].lower():
                continue
            if strength_filter != "All":
                strength = check_strength(p["password"])
                if strength != strength_filter:
                    continue
            filtered.append(p)

        for p in filtered:
            tree.insert("", "end", values=(p["service"], p["login"], p["password"]))

    search_entry.bind("<KeyRelease>", lambda event: filter_passwords())
    strength_combo.bind("<<ComboboxSelected>>", lambda event: filter_passwords())

    def on_tree_mousewheel(event: tk.Event) -> None:
        """
        Scroll treeview with mouse wheel (cross-platform).

        Uses:
            tree.yview_scroll - to scroll vertically.

        Args:
            event: The mouse wheel event.
        """
        if hasattr(event, 'delta') and event.delta != 0:
            tree.yview_scroll(-1 if event.delta > 0 else 1, "units")
        elif event.num == 4:
            tree.yview_scroll(-1, "units")
        elif event.num == 5:
            tree.yview_scroll(1, "units")

    def on_scroll_x_mousewheel(event: tk.Event) -> None:
        """
        Scroll horizontally when mouse is over the horizontal scrollbar.

        Uses:
            tree.xview_scroll - to scroll horizontally.

        Args:
            event: The mouse wheel event.
        """
        if hasattr(event, 'delta') and event.delta != 0:
            tree.xview_scroll(-5 if event.delta > 0 else 5, "units")
        elif event.num == 4:
            tree.xview_scroll(-5, "units")
        elif event.num == 5:
            tree.xview_scroll(5, "units")

    # --- Password table ---
    tree = ttk.Treeview(win, columns=("Service", "Login", "Password"), show="headings")
    tree.heading("Service", text="Service")
    tree.heading("Login", text="Login / Email")
    tree.heading("Password", text="Password")

    # Fixed column width
    tree.column("Service", width=200, anchor='w')
    tree.column("Login", width=250, anchor='w')
    tree.column("Password", width=400, anchor='w')

    # Mouse wheel scroll (cross-platform)
    tree.bind("<MouseWheel>", on_tree_mousewheel)  # Windows / macOS
    tree.bind("<Button-4>", on_tree_mousewheel)    # Linux (up)
    tree.bind("<Button-5>", on_tree_mousewheel)    # Linux (down)

    # --- Scrollbars ---
    scroll_x = ttk.Scrollbar(win, orient="horizontal", command=tree.xview)
    tree.configure(xscrollcommand=scroll_x.set)

    scroll_y = ttk.Scrollbar(win, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll_y.set)

    for col in ("Service", "Login", "Password"):
        tree.heading(col, text=col, command=lambda c=col: sort_treeview(tree, c, False))

    for p in all_passwords:
        tree.insert("", "end", values=(p["service"], p["login"], p["password"]))

    # Mouse wheel for horizontal scrollbar
    scroll_x.bind("<MouseWheel>", on_scroll_x_mousewheel)
    scroll_x.bind("<Button-4>", on_scroll_x_mousewheel)
    scroll_x.bind("<Button-5>", on_scroll_x_mousewheel)

    # Placement
    tree.pack(fill="both", expand=True, padx=10, pady=(10, 0))
    scroll_x.pack(fill='x', padx=(0, 10))
    scroll_y.pack(side='right', fill='y')

    tree.bind("<Double-1>", lambda event: edit_password(tree, file_path_var[0], win))

    # --- Action buttons ---
    btn_frame = ttk.Frame(win)
    btn_frame.pack(fill='x', padx=10, pady=10)

    delete_btn = ttk.Button(btn_frame, text="🗑️ Delete Selected",
                            command=lambda: delete_selected_password(tree, file_path_var[0], win))
    delete_btn.pack(side='left', padx=5)

    export_btn = ttk.Button(
        btn_frame,
        text="📤 Export",
        command=lambda: export_passwords(tree, file_path_var[0], win)
    )
    export_btn.pack(side='left', padx=5)

    btn_frame = ttk.Frame(win)
    btn_frame.pack(fill='x', padx=10, pady=10)

    copy_btn = ttk.Button(
        btn_frame,
        text="📋 Copy Password",
        command=lambda: copy_selected_password(tree, win, root)
    )
    copy_btn.pack(side='left', padx=5)

    open_btn = ttk.Button(
        btn_frame,
        text="📂 Open File",
        command=lambda: open_new_file()
    )
    open_btn.pack(side='left', padx=5)


def edit_password(tree: ttk.Treeview, file_path: str, parent_window: tk.Toplevel) -> None:
    """
    Open a dialog to edit the selected password.

    Uses:
        tree.selection - to get the selected row.
        load_passwords - to load current passwords.
        save_passwords - to save updated passwords.
        tree.item - to update the edited row.
        messagebox - for error/success dialogs.

    Args:
        tree: The Treeview widget containing passwords.
        file_path: Path to the passwords file.
        parent_window: The parent window for the dialog.
    """
    selected = tree.selection()
    if not selected:
        return

    values = tree.item(selected[0], 'values')
    if not values:
        return

    old_service, old_login, old_password = values

    edit_win = tk.Toplevel(parent_window)
    edit_win.title("Edit Passwords")
    edit_win.geometry("400x300")
    edit_win.transient(parent_window)

    tk.Label(edit_win, text="Service:").pack(pady=5)
    service_entry = tk.Entry(edit_win, width=40)
    service_entry.insert(0, old_service)
    service_entry.pack(pady=5)

    tk.Label(edit_win, text="Login / Email:").pack(pady=5)
    login_entry = tk.Entry(edit_win, width=40)
    login_entry.insert(0, old_login)
    login_entry.pack(pady=5)

    tk.Label(edit_win, text="Password:").pack(pady=5)
    password_entry = tk.Entry(edit_win, width=40)
    password_entry.insert(0, old_password)
    password_entry.pack(pady=5)

    def save_edit() -> None:
        """
        Save the edited password to the file and update the table.

        Uses:
            service_entry, login_entry, password_entry - for new values.
            old_service, old_login, old_passwords - for matching.
            load_passwords, save_passwords - for file I/O.
            messagebox - for error/success dialogs.
        """
        new_service = service_entry.get().strip()
        new_login = login_entry.get().strip()
        new_password = password_entry.get().strip()

        if not new_service or not new_login or not new_password:
            messagebox.showwarning("Error", "All fields are required.", parent=parent_window)
            return
        try:
            all_passwords = load_passwords(file_path)
        except ValueError as e:
            messagebox.showerror('Error', str(e), parent=parent_window)
            return

        for p in all_passwords:
            if p["service"] == old_service and p["login"] == old_login and p["password"] == old_password:
                p["service"] = new_service
                p["login"] = new_login
                p["password"] = new_password
                break

        save_passwords(file_path, all_passwords)

        tree.item(selected[0], values=(new_service, new_login, new_password))

        edit_win.destroy()
        messagebox.showinfo("Success", "Password updated!", parent=parent_window)

    btn_frame = tk.Frame(edit_win)
    btn_frame.pack(pady=10)

    tk.Button(btn_frame, text="💾 Save", command=save_edit, bg='#4CAF50', fg='white',
                  padx=15, pady=5).pack(side='left', padx=5)
    tk.Button(btn_frame, text="❌ Cancel", command=edit_win.destroy, bg='#f44336',
                  fg='white', padx=15, pady=5).pack(side='left', padx=5)

    edit_win.update()
    edit_win.grab_set()


def export_passwords(tree: ttk.Treeview, file_path: str, parent_window: tk.Toplevel) -> None:
    """
    Export the current table data to a file.

    Uses: tree.get_children, tree.item - to read current rows.
    save_passwords - to write to the selected format.
    filedialog.asksaveasfilename - for file selection.
    messagebox - for error/success dialogs.

    Args:
        tree: The Treeview widget containing passwords.
        file_path: Path to the original passwords file (unused, kept for compatibility).
        parent_window: The parent window for the dialog.
    """
    passwords = []
    for row in tree.get_children():
        values = tree.item(row, 'values')
        if values:
            passwords.append({
                "service": values[0],
                "login": values[1],
                "password": values[2]
            })

    if not passwords:
        messagebox.showinfo("Export", "No data to export.", parent=parent_window)
        return

    export_path = filedialog.asksaveasfilename(
        title="Export passwords",
        filetypes=[
            ("PDF files", "*.pdf"),
            ("CSV files", "*.csv"),
            ("JSON files", "*.json"),
            ("Text files", "*.txt"),
            ("Word files", "*.docx"),
        ],
        parent=parent_window
    )

    if not export_path:
        return

    save_passwords(export_path, passwords)

    messagebox.showinfo("Export", f"✅ Exported to: {export_path}", parent=parent_window)


def import_passwords(root: tk.Tk) -> None:
    """
    Import passwords from a file.

    Uses:
        load_passwords - to read imported passwords.
        load_passwords_file_path - to get current file file.
        save_passwords - to save combined list.
        filedialog.askopenfilename - for file selection.
        messagebox - for dialogs.

    Args:
        root: The parent Tkinter window.
    """
    file_path = filedialog.askopenfilename(
        title="Import passwords",
        filetypes=[
            ("All supported", "*.txt *.csv *.json *.docx *.pdf"),
            ("Text files", "*.txt"),
            ("CSV files", "*.csv"),
            ("JSON files", "*.json"),
            ("Word files", "*.docx"),
            ("PDF files", "*.pdf")
        ],
        parent=root
    )

    if not file_path:
        return

    try:
        imported = load_passwords(file_path)
    except ValueError as e:
        messagebox.showerror('Error', str(e), parent=root)
        return

    if not imported:
        messagebox.showinfo("Import", "No passwords found in file.", parent=root)
        return

    answer = messagebox.askyesno(
        "Import",
        f"Found {len(imported)} passwords. \n\nDo you want to add them to your current file?",
        parent=root
    )

    if answer:
        current_path = load_password_file_path()
        if current_path and os.path.exists(current_path):
            current_passwords = load_passwords(current_path)
        else:
            current_passwords = []

        combined = current_passwords + imported
        save_passwords(current_path or "passwords.txt", combined)
        messagebox.showinfo("Import", f"✅ Added {len(imported)} passwords.")
    else:
        messagebox.showinfo("Import", "Import cancelled.")


def delete_selected_password(tree: ttk.Treeview, file_path: str, parent_window: tk.Toplevel) -> None:
    """
    Delete the currently selected password from the table and the file.

    Uses:
        tree.selection - to get the selected row.
        load_passwords, save_passwords - for file I/O.
        tree.delete - to remove the row.
        messagebox - for confirmation/dialogs.

    Args:
        tree: The Treeview widget containing passwords.
        file_path: Path to the passwords file.
        parent_window: The parent window for the dialog.
    """
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("No selection", "Please select a password to delete.", parent=parent_window)
        return

    values = tree.item(selected[0], 'values')
    if not values:
        return

    service, login, password = values

    # Ask for confirmation
    if not messagebox.askyesno("Delete", f"Delete password for '{service}'?", parent=parent_window):
        return

    # Reload passwords, filter out the selected one and save
    try:
        all_passwords = load_passwords(file_path)
    except ValueError as e:
        messagebox.showerror('Error', str(e), parent=parent_window)
        return

    # Filter all passwords
    new_passwords = [
        p for p in all_passwords
        if not (p['service'] == service and p['login'] == login and p['password'] == password)
    ]

    # Save in file
    save_passwords(file_path, new_passwords)

    # Remove the row from the table
    tree.delete(selected[0])


def save_password_file_path(new_path: str) -> None:
    """
    Save the path to the password file in settings.json.

    Uses:
        SETTINGS_FILE (from src.generator) - path to the settings file.
        json.load - to read existing settings.
        json.dump - to write updated settings.

    Args:
        new_path: Path to the passwords file.
    """
    data = {}
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    data = json.loads(content)
        except (json.JSONDecodeError, ValueError):
            data = {}

        data["passwords_file"] = new_path

        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)


def load_password_file_path() -> str | None:
    """
    Load the saved password file path from settings.json.


    Uses:
        SETTINGS_FILE (from src.generator) - path to the settings file.
        json.load - to parse settings.

    Returns:
        The saved path, or None if the file doesn't exist or is invalid.
    """
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:
                    data = json.loads(content)
                    if content:
                        data = json.loads(content)
                        return data.get("passwords_file")
        except (json.JSONDecodeError, ValueError):
            return None
    return None


def copy_selected_password(tree: ttk.Treeview, parent_window: tk.Toplevel, root: tk.Tk) -> None:
    """
    Copy the selected password to the clipboard.

    Uses:
        tree.selection -to get the selected row.
        root.clipboard_clear, root.clipboard_append - for clipboard access.
        messagebox - for feedback.

    Args:
        tree: The Treeview widget containing passwords.
        parent_window: The parent window for the dialog.
        root: The main Tkinter window (for clipboard access).
    """
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("No selection", "Please select a password to copy.", parent=parent_window)
        return

    values = tree.item(selected[0], 'values')
    if values:
        root.clipboard_clear()
        root.clipboard_append(values[2])
        messagebox.showinfo("Copied", "Password copied to clipboard!", parent=parent_window)


def main() -> None:
    """
    Initialize the main application window and run the Tkinter event loop.

    Uses:
        check_for_updated - scheduled after 1 second.
        build_character_pool, generate_password, check_strength - for generation.
        show_passwords, import_passwords - for navigation.
        apply_theme, toggle_theme - for theme switching.
        save_password - for saving generated passwords.
        filedialog - for file selection.
        messagebox - for dialogs.
    """
    root = tk.Tk()
    root.title("🔐 Personal Password Generator")
    root.geometry("700x800")
    root.after(1000, check_for_updates)
    root.focus_set()

    # --- Styles ---
    style = ttk.Style()
    style.theme_use('clam')
    style.configure('TLabel', font=('Arial', 12))
    style.configure('TButton', font=('Arial', 12), padding=5)

    # --- Main frame ---
    main_frame = ttk.Frame(root, padding='20', borderwidth=0, relief='flat')
    main_frame.pack(fill='both', expand=True)

    # --- Variables ---
    theme_var = tk.StringVar(value='light')
    length_var = tk.IntVar(value=16)
    use_letters = tk.BooleanVar(value=True)
    use_digits = tk.BooleanVar(value=True)
    use_symbols = tk.BooleanVar(value=True)
    password_var = tk.StringVar(value="")
    service_var = tk.StringVar(value="")
    login_var = tk.StringVar(value="")

    # --- Header ---
    header_frame = ttk.Frame(main_frame)
    header_frame.pack(fill='x', pady=(0, 15))

    title = ttk.Label(header_frame, text="🔐 Personal Password Generator", font=('Arial', 18, 'bold'))
    title.pack(side='left')

    theme_toggle = tk.Button(
        header_frame,
        text="🌙 Dark Theme",
        command=lambda: toggle_theme(),
        font=('Arial', 12),
        bg='#2196F3',
        fg='white',
        padx=10,
        pady=5,
    )
    theme_toggle.pack(side='right')

    # --- Password settings ---
    settings_frame = ttk.LabelFrame(main_frame, text="Password settings", padding=10)
    settings_frame.pack(fill='x', pady=(0, 10))

    ttk.Label(settings_frame, text="Length:").pack(anchor='w')
    scale_frame = ttk.Frame(settings_frame)
    scale_frame.pack(fill='x', pady=(0, 5))

    scale = tk.Scale(
        main_frame,
        from_=16,
        to=64,
        orient="horizontal",
        variable=length_var,
        length=400,
        resolution=1,
        highlightthickness=0,
        troughcolor='lightgray',
        sliderlength=0,
    )
    scale.pack(pady=(0, 10))


    # --- View passwords button ---
    view_btn = tk.Button(
        main_frame,
        text="🔍 View Passwords",
        command=lambda: show_passwords(root, theme_var.get()),
        font=('Arial', 12),
        bg='#9C27B0',
        fg='white',
        padx=15,
        pady=5
    )
    view_btn.pack(pady=5)

    # --- Import button ---
    import_btn = tk.Button(
        main_frame,
        text="📥 Import Passwords",
        command=lambda: import_passwords(root),
        font=('Arial', 12),
        bg='#4CAF50',
        fg='white',
        padx=15,
        pady=5
    )
    import_btn.pack(pady=5)

    copy_status_label = tk.Label(main_frame, text="", font=('Arial', 10))
    copy_status_label.pack()

    # --- Mouse wheel handler ---
    def on_mouse_wheel(event: tk.Event) -> None:
        """
        Adjust password length using the mouse wheel.

        Uses:
            length_var - to get/set current length.
            entry_service, entry_email, entry_password - to ignore events over entries.

        Args:
            event: The mouse wheel event.
        """
        if event.widget in (entry_service, entry_email, entry_password):
            return

        current = length_var.get()

        if hasattr(event, 'delta') and event.delta:
            delta = event.delta
            new_value = current + (1 if delta > 0 else -1)
        else:
            if event.num == 4:
                new_value = current + 1
            elif event.num == 5:
                new_value = current - 1
            else:
                return

        if 16 <= new_value <= 64:
            length_var.set(new_value)

    # --- Password generation ---
    def on_generate() -> None:
        """
        Generate a password based on user settings.

        Uses:
            length_var, use_letters, use_digits, use_symbols - for settings.
            build_character_pool, generate_password - for generation.
            password_var - to display the result.
            check_strength - to update the strength indicator.
            strength_label - to show strength.
        """
        length = length_var.get()
        letters = use_letters.get()
        digits = use_digits.get()
        symbols = use_symbols.get()

        if not (letters or digits or symbols):
            return password_var.set("⚠️ Select at least one character type.")

        pool = build_character_pool(letters, digits, symbols)
        password = generate_password(length, pool)
        password_var.set(password)

        # Update strength indicator
        strength = check_strength(password)
        if strength == "Not Safe":
            strength_label.config(text="🔴 Not Safe!", fg='red')
        elif strength == 'Moderate':
            strength_label.config(text="🟡 Moderate", fg='orange')
        else:
            strength_label.config(text="🟢 Very Strong!", fg='green')

    # --- Copy password to clipboard ---
    def copy_password() -> None:
        """
        Copy the generated password to clipboard.

        Uses:
            password_var - to get the password.
            root.clipboard_clear, root.clipboard_append - for clipboard access.
            copy_status_label - for feedback.
        """
        password = password_var.get()
        if password:
            root.clipboard_clear()
            root.clipboard_append(password)
            copy_status_label.config(text="✅ Copied!")
            root.after(2000, lambda: copy_status_label.config(text=""))

    # --- Theme management ---
    def apply_theme(theme: str) -> None:
        """
        Apply light or dark theme to the entire interface.

        Uses:
            top_frame, main_frame, root - for background colors.
            style - for ttk widget styles.
            scale, length_label, strength_label, copy_button, save_button - for manual widgets.
            generate_btn - for dark theme button styling.

        Args:
            theme: 'light' or 'dark'
        """
        if theme == 'light':
            top_frame.config(bg='#f0f0f0')
            root.configure(bg='#f0f0f0')
            style.configure('TFrame', background='#f0f0f0')
            style.configure('TLabel', background='#f0f0f0', foreground='black')
            style.configure('TEntry', fieldbackground='#f0f0f0')
            style.configure('TCheckbutton', background='#f0f0f0', foreground='black')
            style.configure('TButton', background='#f0f0f0', foreground='black')
            length_label.config(background='#f0f0f0', foreground='black')

            # Scale
            scale.config(background='#f0f0f0', foreground='black', troughcolor='lightgray')

            # Checkboxes
            style.map('TCheckbutton', background=[('active', '#f0f0f0'), ('selected', '#f0f0f0')])

            # Manual widgets
            strength_label.config(background='#f0f0f0', foreground='black')
            copy_button.config(background='#2196F3', foreground='white')
            save_button.config(background='#FF9800', foreground='white')

            main_frame.configure(style="TFrame")

        if theme == 'dark':
            top_frame.config(bg='#1e1e1e')
            root.configure(background='#1e1e1e')
            style.configure('TFrame', background='#1e1e1e', borderwidth=0, relief='flat')
            style.configure('TCheckbutton', background='#1e1e1e', foreground='white')
            style.configure('TLabel', background='#1e1e1e', foreground='white')
            length_label.config(background='#1e1e1e', foreground='white')
            style.configure('TEntry', fieldbackground='#2d2d2d', foreground='white', insertcolor='white')

            # Scale
            scale.config(background='#1e1e1e', foreground='white', troughcolor='#2b2b2b')

            # Checkboxes
            style.map('TCheckbutton', background=[('active', '#1e1e1e'), ('selected', '#1e1e1e')])

            # Manual widgets
            generate_btn.config(background='#4CAF50', foreground='white')
            strength_label.config(background='#1e1e1e', foreground='white')
            copy_button.config(background='#0d47a1', foreground='white')
            save_button.config(background='#e65100', foreground='white')

            main_frame.configure(style="TFrame")

    def toggle_theme() -> None:
        """
        Switch between light and dark themes.

        Uses:
            theme_var - to get/set current theme.
            apply_theme - to apply the new theme.
            theme_toggle - to update button text.
        """
        theme_var.get()
        if theme_var.get() == "light":
            theme_var.set('dark')
            apply_theme('dark')
            theme_toggle.config(text="☀️ Light Theme")
        else:
            theme_var.set('light')
            apply_theme('light')
            theme_toggle.config(text="🌙 Dark Theme")

    # --- Save password to file ---
    def save_password() -> None:
        """
        Save the generated password to a file selected by the user.

        Uses:
            password_var, service_var, login_var - for data.
            entry_service, entry_email - for actual input.
            filedialog.asksaveasfilename - for file selection/
            save_password_file_path - to persist path.
            load_passwords, save_passwords - for file I/O.
            messagebox - for error dialogs.
        """
        password = password_var.get()
        service = entry_service.get().strip()
        login = entry_email.get().strip()

        if not password:
            return password_var.set("⚠️ Generate a password!")
        if not service:
            return service_var.set("⚠️ Empty a service name!")
        if not login:
            return login_var.set("⚠️ Empty a login/email name!")

        file_path = filedialog.asksaveasfilename(
            title="Save password file",
            defaultextension=".txt",
            filetypes=[
                ("Text files", "*.txt"),
                ("CSV files", "*.csv"),
                ("JSON files", "*.json"),
                ("Word files", "*.docx")
            ]
        )
        if not file_path:
            return

        save_password_file_path(file_path)

        try:
            existing = load_passwords(file_path) if os.path.exists(file_path) else []
        except ValueError as e:
            messagebox.showerror('Error', str(e), parent=root)
            return

        existing.append({
            "service": service,
            "login": login,
            "password": password,
        })

        save_passwords(file_path, existing)

        password_var.set(f"✅ Saved to: {file_path}")
        service_var.set("")
        login_var.set("")
        root.after(2000, lambda: password_var.set(password))

    # ============================ INTERFACE ELEMENTS ===================================

    # Length mark
    ttk.Label(main_frame, text="Length Password:").pack(anchor='center')

    # Mouse wheel control linked to the main window
    root.bind("<MouseWheel>", on_mouse_wheel)
    root.bind("<Button-4>", on_mouse_wheel)
    root.bind("<Button-5>", on_mouse_wheel)

    length_label = tk.Label(
        main_frame,
        textvariable=length_var,
        font=("Arial", 12),
        bg='lightgray',
        fg='black',
        highlightthickness=0
    )

    # Checkboxes
    ttk.Checkbutton(main_frame, text="Use Letters", variable=use_letters).pack(anchor='w')
    ttk.Checkbutton(main_frame, text="Use Digits", variable=use_digits).pack(anchor='w')
    ttk.Checkbutton(main_frame, text="Use Symbols", variable=use_symbols).pack(anchor='w', pady=(0, 10))

    # Your service name
    ttk.Label(main_frame, text="Service name:").pack(anchor='w')
    entry_service = tk.Entry(
        main_frame,
        textvariable=service_var,
        width=40,
        font=('Arial', 12),
        bg='white',
        fg='black',
        insertbackground='white',
    )
    entry_service.pack(fill='x', pady=(0, 5))

    # Your login/email
    ttk.Label(main_frame, text="Login or email:").pack(anchor='w')
    entry_email = tk.Entry(
        main_frame,
        textvariable=login_var,
        width=40,
        font=('Arial', 12),
        bg='white',
        fg='black',
        insertbackground='white',
    )
    entry_email.pack(fill='x', pady=(0, 10))

    # Button
    generate_btn = tk.Button(
        main_frame,
        text="🎲 Generate Password",
        command=on_generate,
        font=('Arial', 12),
        bg='#4CAF50',
        fg='white',
        padx=20,
        pady=8
    )
    generate_btn.pack(pady=(10, 5))

    # Password field
    entry_password = tk.Entry(
        main_frame,
        textvariable=password_var,
        width=40,
        font=('Arial', 12),
        bg='white',
        fg='black',
        insertbackground='white',
    )
    entry_password.pack(fill='x', pady=(5, 5))

    # Password strength indicator
    strength_label = tk.Label(
        main_frame,
        text="",
        font=('Arial', 12, 'bold'),
        pady=5,
    )
    strength_label.pack()

    # Copy Button
    copy_button = tk.Button(
        main_frame,
        text="📋 Copy to clipboard",
        command=copy_password,
        font=('Arial', 12),
        bg='#2196F3',
        fg='white',
        padx=15,
        pady=5,
    )
    copy_button.pack(pady=5)

    # Save Button
    save_button = tk.Button(
        main_frame,
        text="💾 Save the password to file",
        command=save_password,
        font=('Arial', 12),
        bg='#FF9800',
        fg='white',
        padx=15,
        pady=5,
    )
    save_button.pack(pady=5)

    # Button Change Theme
    top_frame = tk.Frame(main_frame, borderwidth=0, highlightthickness=0, bg='lightgray')
    top_frame.pack(pady=(0, 15))

    # Launch Window
    apply_theme('light')
    root.mainloop()


if __name__ == "__main__":
    main()


