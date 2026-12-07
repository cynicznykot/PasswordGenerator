"""
Core logic for the Password Generator application.

This module provides functions for:
- Generating cryptographically secure passwords
- Evaluating password strength
- Saving and loading passwords in various formats (TXT, CSV, JSON, DOCX, PDF)

It is used by both the CLI and GUI versions of the application.
"""

import json
from typing import TypedDict
from secrets import choice
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
import string
import time
import os
import csv


def get_app_data_dir() -> str:
    """
    Return the path to the application data directory.

    The directory is platform-dependent:
    - Windows: %APPDATA%/PasswordGenerator
    - Linux/macOS: ~/.config/PasswordGenerator

    The directory is created if it does not exist.

    Returns:
        Absolute path to the application data directory.
    """
    if os.name == 'nt':
        base = os.getenv('APPDATA')
    else:
        base = os.path.expanduser("~/.config")

    app_dir = os.path.join(base, "PasswordGenerator")
    os.makedirs(app_dir, exist_ok=True)
    return app_dir


APP_DATA_DIR = get_app_data_dir()
PASSWORDS_FILE = os.path.join(APP_DATA_DIR, "passwords.txt")
SETTINGS_FILE = os.path.join(APP_DATA_DIR, "settings.json")
SYMBOLS = string.punctuation


class PasswordEntry(TypedDict):
    service: str
    login: str
    password: str


# ===============================================================================================
# 1. AUXILIARY FUNCTIONS
# ===============================================================================================


def show_welcome() -> None:
    """
    Display the welcome message for the CLI version.

    Prints a formatted greeting explaining the purpose of the application
    and the allowed password length range.
    """
    print("\n" + "=" * 50)
    print("🔑 Welcome to the 'Personal Password Generator'!")
    print("=" * 50)

    time.sleep(0.5)
    print("🛡️ You can create a password of the developer's specified "
          "length (from 16 to 64) and flexibly customize it to suit "
          "your needs!")


def get_number(prompt: str) -> int:
    """
    Prompt the user for an integer within the valid range.

    Repeatedly asks for input until a valid integer between 16 and 64
    is entered. Handles non-integer input gracefully.

    Args:
        prompt: The text displayed to the user before input.

    Returns:
        A valid integer in the range [16, 64].
    """
    while True:
        try:
            user_length = int(input(prompt))
            if user_length < 16:
                print("⚠️ Warning! Your password is too short!")
                print("🛡️ The password must be at least 16 characters long!")
                continue
            if user_length > 64:
                print("⚠️ Warning! The password is too long!")
                print("🛡️ The password must be no more than 64 characters long!")
                continue
            return user_length
        except ValueError:
            print("❌ Error! Please enter a number!")


# ==============================================================================================
# 2. APP LOGIC
# ==============================================================================================


def get_character_options() -> tuple[bool, bool, bool]:
    """
    Ask the user which character types to include in the password.

    Returns:
        A tuple of three booleans: (use_letters, use_digits, use_symbols).
    """
    user_letters = input("Include letters? (y/n): ").lower() == 'y'
    user_digits = input("Include digits? (y/n): ").lower() == 'y'
    user_symbols = input("Include symbols? (y/n): ").lower() == 'y'
    return user_letters, user_digits, user_symbols


def build_character_pool(
        user_letters: bool,
        user_digits: bool,
        user_symbols: bool
) -> str:
    """
    Build a string of allowed characters based on user preferences.

    Args:
        user_letters: Whether to include ASCII letters (a-z, A-Z).
        user_digits: Whether to include digits (0-9).
        user_symbols: Whether to include punctuation symbols.

    Returns:
        A string containing all allowed characters.
        Empty string if no character types were selected.
    """
    characters = ""
    if user_letters:
        characters += string.ascii_letters
    if user_digits:
        characters += string.digits
    if user_symbols:
        characters += SYMBOLS
    return characters


def generate_password(length: int, character_pool: str) -> str | None:
    """
    Generate a cryptographically secure password.

    Uses 'secrets.choice' to select characters randomly from the pool.

    Args:
        length: Desired password length.
        character_pool: String of allowed characters.

    Returns:
        A generated password string, or None if the character pool is empty.
        Callers must check for None before using the result (e.g., passing it
        to check_strength, which would raise TypeError on None).

    Note:
        If the pool is empty, this function prints an error message and
        returns None instead of raising an exception. This is intentional
        for CLI compatibility, but GUI callers may prefer to validate the
        pool before calling.
    """
    if not character_pool:
        print("❌ Error! No characters selected!")
        return None
    return "".join(choice(character_pool) for _ in range(length))


def check_strength(password: str) -> str:
    """
    Evaluate the strength of a password.

    The score is based on:
    - Length (16-29 -> +1, 30+ -> +2)
    - Presence of lowercase, uppercase, digits, and symbols (each +1)

    Args:
        password: The password string to evaluate.

    Returns:
        One of: "Not Safe", "Moderate", "Very Strong".
    """
    score = 0

    # Check length
    if 16 <= len(password) <= 29:
        score += 1
    if len(password) >= 30:
        score += 2

    # Check all symbols
    if any(c.islower() for c in password):
        score += 1
    if any(c.isupper() for c in password):
        score += 1
    if any(c.isdigit() for c in password):
        score += 1
    if any(c in SYMBOLS for c in password):
        score += 1

    # Return result
    if score <= 2:
        return "Not Safe"
    elif score <= 4:
        return "Moderate"
    else:
        return "Very Strong"


def generate_again() -> bool:
    """
    Ask the user whether to generate another password.

    Returns:
        True if the user wants to continue, False otherwise.
    """
    while True:
        user_answer = input("Do you want to generate another password? (y/n): ").lower()
        positive = ['y', 'yes']
        negative = ['n', 'no']

        if user_answer in positive:
            return True
        elif user_answer in negative:
            return False
        print("⚠️ Please answer 'y' or 'n'!")


def save_passwords_txt(file_path: str, passwords: list[PasswordEntry], append: bool = False) -> None:
    """
    Save passwords to a plain text file.

    Each password is written on a separate line in the format:
    "Service: ... | Login/email: ... | Password: ..."

    Args:
        file_path: Path to the output .txt file.
        passwords: List of dictionaries with keys "service", "login", "password".

    Raises:
        OSError: If the file cannot be written (e.g., permission denied,
            invalid path, or disk full).
    """
    mode = 'a' if append else 'w'
    with open(file_path, mode, encoding="utf-8") as f:
        for p in passwords:
            f.write(f"Service: {p['service']} | Login/email: {p['login']} | Password: {p['password']}\n")


def load_passwords_txt(file_path: str | None = None) -> list[PasswordEntry]:
    """
    Load passwords from a plain text file.

    Args:
        file_path: Path to the .txt file. If None, uses the default
            PASSWORDS_FILE path.

    Returns:
        A list of dictionaries with keys "service", "login", "password".
        Empty list if the file does not exist or is empty.
    """
    if file_path is None:
        file_path = PASSWORDS_FILE

    if not os.path.exists(file_path):
        return []

    passwords = []

    with open(file_path, 'r', encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            parts = line.split(" | ")
            if len(parts) != 3:
                continue

            service = parts[0].replace("Service: ", "")
            login = parts[1].replace("Login/email: ", "")
            password = parts[2].replace("Password: ", "")

            passwords.append({
                "service": service,
                "login": login,
                "password": password
            })

    return passwords


def save_passwords_csv(file_path: str, passwords: list[PasswordEntry]) -> None:
    """
    Save passwords to a CSV file with headers: service, login, password.

    Args:
        file_path: Path to the output .csv file.
        passwords: List of dictionaries with keys "service", "login", "password".
    """
    with open(file_path, 'w', encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["service", "login", "password"])
        writer.writeheader()
        writer.writerows(passwords)


def load_passwords_csv(file_path: str) -> list[PasswordEntry]:
    """
    Load passwords from a CSV file.

    Args:
        file_path: Path to the .csv file.

    Returns:
        A list of dictionaries with keys "service", "login", "password".
    """
    passwords = []
    with open(file_path, 'r', encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            passwords.append({
                "service": row.get("service", ""),
                "login": row.get("login", ""),
                "password": row.get("password", "")
            })
    return passwords


def save_passwords_json(file_path: str, passwords: list[PasswordEntry]) -> None:
    """
    Save passwords to a JSON file as a list of dictionaries.

    Args:
        file_path: Path to the output .json file.
        passwords: List of dictionaries with keys "service", "login", "password".
    """
    with open(file_path, 'w', encoding="utf-8") as f:
        json.dump(passwords, f, ensure_ascii=False, indent=4)


def load_passwords_json(file_path: str) -> list[PasswordEntry]:
    """
    Load passwords from a JSON file.

    Args:
        file_path: Path to the .json file.

    Returns:
        A list of dictionaries with keys "service", "login", "password".
        Empty list if the file does not exist or is empty.
    """
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        return []
    with open(file_path, 'r', encoding="utf-8") as f:
        return json.load(f)


def save_passwords_docx(file_path: str, passwords: list[PasswordEntry]) -> None:
    """
    Save passwords to a Word (.docx) document as a table.

    Args:
        file_path: Path to the output .docx file.
        passwords: List of dictionaries with keys "service", "login", "password".
    """
    if not passwords:
        return

    doc = Document()
    doc.add_heading("Saved Passwords", level=1)

    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Service"
    hdr[1].text = "Login / Email"
    hdr[2].text = "Password"

    for p in passwords:
        row = table.add_row().cells
        row[0].text = p["service"]
        row[1].text = p["login"]
        row[2].text = p["password"]

    doc.save(file_path)


def load_passwords_docx(file_path: str) -> list[PasswordEntry]:
    """
    Load passwords from a Word (.docx) document.

    Reads the first table in the document.

    Args:
        file_path: Path to the .docx file.

    Returns:
        A list of dictionaries with keys "service", "login", "password".
    """
    doc = Document(file_path)
    passwords = []

    if not doc.tables:
        return []
    table = doc.tables[0]

    for row in table.rows[1:]:
        cells = row.cells
        passwords.append({
            "service": cells[0].text.strip(),
            "login": cells[1].text.strip(),
            "password": cells[2].text.strip()
        })

    return passwords


def save_passwords_pdf(file_path: str, passwords: list[PasswordEntry]) -> None:
    """
    Save passwords to a PDF file as a table.

    Args:
        file_path: Path to the output .pdf file.
        passwords: List of dictionaries with keys "service", "login", "password".
    """
    doc = SimpleDocTemplate(file_path, pagesize=A4, title="Saved Passwords")

    styles = getSampleStyleSheet()
    title = Paragraph("Saved Passwords", styles['Title'])
    spacer = Spacer(1, 12)

    data = [["Service", "Login / Email", "Password"]]
    for p in passwords:
        data.append([p["service"], p["login"], p["password"]])

    table = Table(data, colWidths=[150, 200, 150])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTSIZE', (0, 1), (-1, -1), 10),

    ]))

    elements = [title, spacer, table]
    doc.build(elements)


SAVE_HANDLERS = {
    ".csv": save_passwords_csv,
    ".json": save_passwords_json,
    ".txt": save_passwords_txt,
    ".docx": save_passwords_docx,
    ".pdf": save_passwords_pdf
}


def save_passwords(file_path: str, passwords: list[PasswordEntry], append: bool = False) -> None:
    """
    Save passwords to a file, choosing the format by extension.

    Supported extensions: .txt, .csv, .json, .docx, .pdf.
    Defaults to plain text if the extension is unknown.

    Args:
        file_path: Path to the output file.
        passwords: List of dictionaries with keys "service", "login", "password".
        append: If True, append to the file instead of overwriting it.
            Only applies to .txt files and unknown extensions (which default
            to .txt). Other formats are always overwritten.
    """
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".txt" or ext not in SAVE_HANDLERS:
        save_passwords_txt(file_path, passwords, append)
    else:
        SAVE_HANDLERS[ext](file_path, passwords)


def load_passwords(file_path: str) -> list[PasswordEntry]:
    """
    Load passwords from a file, choosing the format by extension.

    Supported extensions: .txt, .csv, .json, .docx.
    Defaults to plain text if the extension is unknown.

    Args:
        file_path: Path to the input file.

    Returns:
        A list of dictionaries with keys "service", "login", "password".

    Raises:
        ValueError: If the file extension is .pdf (PDF is not supported
            for reading) or if the file cannot be parsed.
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".csv":
        return load_passwords_csv(file_path)
    elif ext == ".json":
        return load_passwords_json(file_path)
    elif ext == ".docx":
        return load_passwords_docx(file_path)
    elif ext == ".pdf":
        raise ValueError("PDF files are not supported for reading passwords")
    else:
        return load_passwords_txt(file_path)


# ============================================================================================
# 3. MAIN FUNC
# ============================================================================================


def main() -> None:
    """
    Run the CLI version of the Password Generator.

    Greets the user, prompts for password parameters, generates a password,
    evaluates its strength, and asks whether to repeat.
    """
    while True:
        show_welcome()
        user_length = get_number("Enter your password length: ")

        print("\nChoose character types: ")
        user_letters, user_digits, user_symbols = get_character_options()

        character_pool = build_character_pool(user_letters, user_digits, user_symbols)

        if not character_pool:
            print("❌ You must choose at least one character type!")
            continue

        user_password = generate_password(user_length, character_pool)
        if user_password is None:
            print("❌ Failed to generate password.")
            continue

        print("\n" + "=" * 50)
        print(f"✅ Your generated password: {user_password}")
        print("=" * 50)

        print(check_strength(user_password))

        if not generate_again():
            print("\n" + "=" * 55)
            print("👋 Thank you for using my Password Generator! Goodbye!")
            print("=" * 55)
            break

        else:
            print("\nReloading..", end="", flush=True)
            for _ in range(3):
                time.sleep(1)
                print(".", end="", flush=True)