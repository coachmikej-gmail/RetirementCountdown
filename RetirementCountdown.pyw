# Retirement Countdown GUI
# A compact desktop countdown application for tracking a retirement date.
# Displays the target date, remaining time, and a rotating message.
# Version: 1.0.0  Initial release
# Version: 1.0.1  Added settings file to Documents folder for persistence
# Version: 1.0.2  Daily message, date validation, consistent window size, holiday support,
#                 settings follow redirected (OneDrive) Documents folder
# Version: 1.0.3  Workday offset option for vacation and holidays
# Version: 1.1.0  Work schedules (5/40, 4/10, 9/80 A, 9/80 B), holiday editor,
#                 and vacation editor (replaces the workday offset)
# Version: 1.2.0  Message editor
# Version: 1.3.0  Message changes every 1 to 24 hours, set by the user
# Version: 1.4.0  Extra workdays, for working a day that is normally off
# Licensed under the MIT License; see LICENSE.
# by Michael Jacobson

import tkinter as tk
from tkinter import font, simpledialog, messagebox
import datetime
import random
import json
import os

APP_NAME = "Retirement Countdown"
VERSION = "1.4.0"
WINDOW_WIDTH = 200
WINDOW_HEIGHT = 110
MENU_PAD = "  "  # Keeps the check mark from covering the start of menu labels
DATE_FORMATS = ("%B %d %Y %H:%M:%S", "%B %d %Y")
DAY_OFF_FORMATS = ("%m/%d/%Y", "%Y-%m-%d", "%B %d %Y", "%b %d %Y")
MAX_RANGE_DAYS = 366

# Work schedules: settings key -> menu label.
SCHEDULES = {
    "5/40": "5/40 (Monday to Friday)",
    "4/10": "4/10 (Fridays off)",
    "9/80A": "9/80 A",
    "9/80B": "9/80 B",
}
DEFAULT_SCHEDULE = "5/40"
# A Friday that is off on 9/80 A. Every second Friday from here is off on A, the others on B.
SCHEDULE_A_FRIDAY_OFF = datetime.date(2026, 1, 2)

# Largest and smallest font sizes for the message; longer messages shrink to fit the window.
MESSAGE_FONT = "Helvetica"
MESSAGE_MAX_SIZE = 12
MESSAGE_MIN_SIZE = 8

# How often the message changes, in hours.
DEFAULT_MESSAGE_HOURS = 1
MIN_MESSAGE_HOURS = 1
MAX_MESSAGE_HOURS = 24

# Built-in messages, used until the user changes the list.
DEFAULT_MESSAGES = [
    "Happy Retirement!",
    "Congratulations!",
    "Well deserved!",
    "Ski resorts await!",
    "Enjoy your freedom!",
    "Adventure awaits!",
    "Time for new hobbies!",
    "Relax and celebrate!",
    "We earned it!",
    "Cheers to us!",
    "No alarm clocks!",
    "Travel the world!",
    "Freedom at last!"
]

SETTINGS_FILENAME = "retirement_settings.json"

# Return the user's actual Documents folder, which may be redirected (e.g. to OneDrive).
def get_documents_dir():
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes
            CSIDL_PERSONAL = 5  # My Documents
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, CSIDL_PERSONAL, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")

# Return True if the date is a scheduled workday, before holidays and vacation are considered.
def is_scheduled_workday(date, schedule):
    if date.weekday() >= 5:
        return False
    if date.weekday() != 4 or schedule == "5/40":
        return True
    if schedule == "4/10":
        return False
    is_a_friday_off = (date - SCHEDULE_A_FRIDAY_OFF).days % 14 == 0
    return is_a_friday_off != (schedule == "9/80A")

# Return the first Friday off on or after the given date. Not meaningful for 5/40.
def next_friday_off(date, schedule):
    date += datetime.timedelta(days=(4 - date.weekday()) % 7)
    while is_scheduled_workday(date, schedule):
        date += datetime.timedelta(days=7)
    return date

# Convert a holiday, vacation, or extra workday entry into a date. Raises ValueError if it can't be parsed.
def parse_day_off(text):
    cleaned = " ".join(text.replace(",", " ").split())
    for fmt in DAY_OFF_FORMATS:
        try:
            return datetime.datetime.strptime(cleaned, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Could not understand the date \"{text.strip()}\".\nUse a format like 12/25/2026.")

# Return the largest font size at which a message fits the window, or None if it is too long.
def get_message_font_size(widget, message):
    for size in range(MESSAGE_MAX_SIZE, MESSAGE_MIN_SIZE - 1, -1):
        if font.Font(root=widget, family=MESSAGE_FONT, size=size).measure(message) <= WINDOW_WIDTH - 10:
            return size
    return None

# Base for dialogs that edit a list: a scrolling list with Save and Cancel buttons.
class ListDialog(simpledialog.Dialog):
    # Build the count label and the scrolling list.
    def create_list(self, frame):
        self.resizable(False, False)
        self.count_label = tk.Label(frame, anchor="w")
        self.count_label.grid(row=0, column=0, columnspan=4, sticky="w")
        self.listbox = tk.Listbox(frame, width=44, height=12, selectmode=tk.EXTENDED, activestyle="none")
        self.listbox.grid(row=1, column=0, columnspan=4, sticky="nsew")
        scrollbar = tk.Scrollbar(frame, command=self.listbox.yview)
        scrollbar.grid(row=1, column=4, sticky="ns")
        self.listbox.config(yscrollcommand=scrollbar.set)
        self.listbox.bind("<Delete>", self.remove_selected)

    # Use Save and Cancel; Enter is left to the entry fields so it adds an item instead of closing.
    def buttonbox(self):
        box = tk.Frame(self)
        tk.Button(box, text="Save", width=10, command=self.ok).pack(side=tk.LEFT, padx=5, pady=5)
        tk.Button(box, text="Cancel", width=10, command=self.cancel).pack(side=tk.LEFT, padx=5, pady=5)
        self.bind("<Escape>", self.cancel)
        box.pack()

# Dialog for viewing, adding, and removing dates (holidays, vacation, or extra workdays).
# get_note(date) returns a note to show beside a date, or None.
# include_in_range(date) returns False for dates to skip when a range is added; hint explains this.
# After it closes, result is the new set of dates, or None if the user cancelled.
class DaysDialog(ListDialog):
    def __init__(self, parent, title, days, hint, get_note, include_in_range):
        self.days = set(days)
        self.hint = hint
        self.get_note = get_note
        self.include_in_range = include_in_range
        super().__init__(parent, title)

    # Build the list of dates and the entry fields.
    def body(self, frame):
        self.create_list(frame)
        tk.Label(frame, text="Date:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.first_entry = tk.Entry(frame, width=18)
        self.first_entry.grid(row=2, column=1, sticky="w", pady=(8, 0))
        tk.Label(frame, text="Through (optional):").grid(row=3, column=0, sticky="w", pady=(4, 0))
        self.last_entry = tk.Entry(frame, width=18)
        self.last_entry.grid(row=3, column=1, sticky="w", pady=(4, 0))
        for entry in (self.first_entry, self.last_entry):
            entry.bind("<Return>", self.add_from_entries)
        tk.Button(frame, text="Add", width=8, command=self.add_from_entries).grid(row=2, column=2, padx=(8, 0), pady=(8, 0))
        tk.Button(frame, text="Remove", width=8, command=self.remove_selected).grid(row=3, column=2, padx=(8, 0), pady=(4, 0))
        tk.Label(frame, text=f"Example: 12/25/2026. {self.hint}", fg="#666666").grid(
            row=4, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self.refresh_list()
        return self.first_entry

    # Show the dates in order, with any notes.
    def refresh_list(self):
        self.dates = sorted(self.days)
        self.listbox.delete(0, tk.END)
        for date in self.dates:
            text = date.strftime("%a, %b %d, %Y")
            note = self.get_note(date)
            if note:
                text += f"  ({note})"
            self.listbox.insert(tk.END, text)
        self.count_label.config(text=f"Days listed: {len(self.dates)}")

    # Add the entered date or range. Returns False if the entry is invalid.
    def add_from_entries(self, event=None):
        first_text = self.first_entry.get().strip()
        last_text = self.last_entry.get().strip()
        try:
            first = parse_day_off(first_text)
            last = parse_day_off(last_text) if last_text else first
            if last < first:
                raise ValueError("The \"Through\" date is before the first date.")
            if (last - first).days > MAX_RANGE_DAYS:
                raise ValueError("That range is longer than a year. Check the dates.")
        except ValueError as error:
            messagebox.showerror("Invalid date", str(error), parent=self)
            return False
        days = [first + datetime.timedelta(days=i) for i in range((last - first).days + 1)]
        if len(days) > 1:
            days = [day for day in days if self.include_in_range(day)]
            if not days:
                messagebox.showerror("Nothing to add", f"There are no days to add in that range.\n{self.hint}", parent=self)
                return False
        self.days.update(days)
        self.refresh_list()
        self.first_entry.delete(0, tk.END)
        self.last_entry.delete(0, tk.END)
        self.first_entry.focus_set()
        self.listbox.see(self.dates.index(days[0]))
        return True

    # Remove the highlighted dates from the list.
    def remove_selected(self, event=None):
        for index in self.listbox.curselection():
            self.days.discard(self.dates[index])
        self.refresh_list()

    # On Save, include a date that was typed but not added yet.
    def validate(self):
        if self.first_entry.get().strip() or self.last_entry.get().strip():
            return self.add_from_entries()
        return True

    def apply(self):
        self.result = self.days

# Dialog for viewing, adding, and removing messages. At least one message is always kept.
# Also sets how often the message changes.
# After it closes, result is (messages, hours), or None if the user cancelled.
class MessagesDialog(ListDialog):
    def __init__(self, parent, messages, hours):
        self.messages = list(messages)
        self.hours = hours
        super().__init__(parent, "Messages")

    # Build the list of messages and the entry field.
    def body(self, frame):
        self.create_list(frame)
        tk.Label(frame, text="New message:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.entry = tk.Entry(frame, width=30)
        self.entry.grid(row=2, column=1, columnspan=3, sticky="ew", pady=(8, 0))
        self.entry.bind("<Return>", self.add_from_entry)
        buttons = tk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=4, sticky="w", pady=(6, 0))
        tk.Button(buttons, text="Add", width=8, command=self.add_from_entry).pack(side=tk.LEFT)
        tk.Button(buttons, text="Remove", width=8, command=self.remove_selected).pack(side=tk.LEFT, padx=6)
        tk.Button(buttons, text="Restore Defaults", command=self.restore_defaults).pack(side=tk.LEFT)
        tk.Label(frame, text="Restore Defaults adds back built-in messages and keeps yours.", fg="#666666").grid(
            row=4, column=0, columnspan=4, sticky="w", pady=(4, 0))
        interval = tk.Frame(frame)
        interval.grid(row=5, column=0, columnspan=4, sticky="w", pady=(10, 0))
        tk.Label(interval, text="Change message every").pack(side=tk.LEFT)
        self.hours_box = tk.Spinbox(interval, from_=MIN_MESSAGE_HOURS, to=MAX_MESSAGE_HOURS, width=4)
        self.hours_box.delete(0, tk.END)
        self.hours_box.insert(0, str(self.hours))
        self.hours_box.pack(side=tk.LEFT, padx=4)
        tk.Label(interval, text=f"hours ({MIN_MESSAGE_HOURS} to {MAX_MESSAGE_HOURS})").pack(side=tk.LEFT)
        self.refresh_list()
        return self.entry

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        self.listbox.insert(tk.END, *self.messages)
        self.count_label.config(text=f"Messages: {len(self.messages)} (at least 1 is required)")

    # Add the entered message. Returns False if it is blank, already listed, or too long.
    def add_from_entry(self, event=None):
        message = " ".join(self.entry.get().split())
        error = None
        if not message:
            error = "Type a message first."
        elif message.lower() in (existing.lower() for existing in self.messages):
            error = "That message is already in the list."
        elif get_message_font_size(self, message) is None:
            error = "That message is too long to fit in the window. Try a shorter one."
        if error:
            messagebox.showerror("Can't add message", error, parent=self)
            return False
        self.messages.append(message)
        self.refresh_list()
        self.listbox.see(tk.END)
        self.entry.delete(0, tk.END)
        self.entry.focus_set()
        return True

    # Remove the highlighted messages, unless that would leave none.
    def remove_selected(self, event=None):
        selected = self.listbox.curselection()
        if len(selected) == len(self.messages):
            messagebox.showerror("Can't remove", "At least one message is required.\nAdd another message first.", parent=self)
            return
        self.messages = [message for index, message in enumerate(self.messages) if index not in selected]
        self.refresh_list()

    # Add back any built-in messages that were removed.
    def restore_defaults(self):
        listed = [message.lower() for message in self.messages]
        self.messages += [message for message in DEFAULT_MESSAGES if message.lower() not in listed]
        self.refresh_list()

    # On Save, check the hours and include a message that was typed but not added yet.
    def validate(self):
        try:
            self.hours = int(self.hours_box.get())
            if not MIN_MESSAGE_HOURS <= self.hours <= MAX_MESSAGE_HOURS:
                raise ValueError
        except ValueError:
            messagebox.showerror(
                "Invalid hours",
                f"Enter a whole number of hours from {MIN_MESSAGE_HOURS} to {MAX_MESSAGE_HOURS}.",
                parent=self
            )
            self.hours_box.focus_set()
            return False
        if self.entry.get().strip():
            return self.add_from_entry()
        return True

    def apply(self):
        self.result = (self.messages, self.hours)

class RetirementCountdown:
    # Initialize the countdown window and application state.
    def __init__(self, master):
        self.default_date = "June 1 2027 17:00:00"
        # Store the settings file in the user's Documents folder (follows OneDrive redirection).
        self.settings_file = os.path.join(get_documents_dir(), SETTINGS_FILENAME)
        # Location used by earlier versions; settings are read from here if not yet migrated.
        self.legacy_settings_file = os.path.join(os.path.expanduser("~"), "Documents", SETTINGS_FILENAME)
        self.settings = self.load_settings()
        self.master = master
        master.title("Retirement Countdown")
        master.configure(bg="#1a1a1a")
        master.overrideredirect(True)  # Remove title bar
        master.attributes('-alpha', 0.7)  # Make window translucent
        self.is_topmost = tk.BooleanVar(value=True)

        # Try to load a previously saved retirement date; if not available, prompt the user.
        saved_date = self.load_saved_date()
        if saved_date:
            self.retirement_date = saved_date
        else:
            self.retirement_date = self.prompt_for_date(self.default_date) or self.default_date
            self.save_retirement_date(self.retirement_date)
        self.target_dt = self.parse_date(self.retirement_date)
        self.holidays = self.load_days("holidays")
        self.vacation = self.load_days("vacation")
        self.extra_workdays = self.load_days("extra_workdays")
        self.messages = self.load_messages()
        self.message = None
        self.message_period = None
        self.message_hours = self.load_message_hours()
        self.schedule = tk.StringVar(value=self.load_schedule())
        self.setup_ui()
        self.update_countdown()
        self.setup_popup_menu()
        self.set_topmost()
        # Restore previous window position if available; otherwise use default reset.
        if not self.restore_window_position():
            self.reset_position()
        self.master.protocol("WM_DELETE_WINDOW", self.on_close)

    # Build the visible labels and mouse bindings for the window.
    def setup_ui(self):
        self.frame = tk.Frame(self.master, bg="#1a1a1a")
        self.frame.pack(expand=True, fill=tk.BOTH)
        self.target_label = tk.Label(self.frame, text="", font=("Helvetica", 10, "italic"), fg="#888888", bg="#1a1a1a")
        self.target_label.pack(pady=(1,1))
        self.countdown_label = tk.Label(self.frame, text="", font=("Helvetica", 16, "bold"), fg="#00ffcc", bg="#1a1a1a")
        self.countdown_label.pack(pady=(2,2))
        self.workdays_label = tk.Label(self.frame, text="", font=("Helvetica", 10), fg="#99ddff", bg="#1a1a1a")
        self.workdays_label.pack(pady=(1,2))
        self.message_label = tk.Label(self.frame, text="", font=(MESSAGE_FONT, MESSAGE_MAX_SIZE), fg="#cccccc", bg="#1a1a1a")
        self.message_label.pack(pady=(1,3))
        self.frame.bind("<Button-3>", self.show_popup)
        self.master.bind("<Button-3>", self.show_popup)
        # Left click (Button-1) to drag and Right click (Button-2) to popup menu
        self.frame.bind("<ButtonPress-1>", self.start_move)
        self.frame.bind("<B1-Motion>", self.do_move)
        self.master.bind("<ButtonPress-1>", self.start_move)
        self.master.bind("<B1-Motion>", self.do_move)
        self.frame.bind("<ButtonPress-2>", self.start_move)
        self.frame.bind("<B2-Motion>", self.do_move)
        self.master.bind("<ButtonPress-2>", self.start_move)
        self.master.bind("<B2-Motion>", self.do_move)

    # Create the right-click popup menu and its commands.
    def setup_popup_menu(self):
        self.menu = tk.Menu(self.master, tearoff=0, bg="#222", fg="#fff", activebackground="#444",
                            activeforeground="#fff", selectcolor="#fff")
        self.menu.add_checkbutton(label=MENU_PAD + "Stay on Top", variable=self.is_topmost, command=self.set_topmost)
        self.menu.add_command(label=MENU_PAD + "Reset Position", command=self.reset_position)
        self.menu.add_separator()
        self.menu.add_command(label=MENU_PAD + "Update Retirement Date", command=self.update_retirement_date)
        self.schedule_menu = tk.Menu(self.menu, tearoff=0, bg="#222", fg="#fff", activebackground="#444",
                                     activeforeground="#fff", selectcolor="#fff", postcommand=self.refresh_schedule_menu)
        for key, label in SCHEDULES.items():
            self.schedule_menu.add_radiobutton(label=MENU_PAD + label, value=key, variable=self.schedule, command=self.update_schedule)
        self.menu.add_cascade(label=MENU_PAD + "Work Schedule", menu=self.schedule_menu)
        self.menu.add_command(label=MENU_PAD + "Holidays...", command=self.update_holidays)
        self.menu.add_command(label=MENU_PAD + "Vacation...", command=self.update_vacation)
        self.menu.add_command(label=MENU_PAD + "Extra Workdays...", command=self.update_extra_workdays)
        self.menu.add_command(label=MENU_PAD + "Messages...", command=self.update_messages)
        self.menu.add_separator()
        self.menu.add_command(label=MENU_PAD + "About", command=self.show_about)
        self.menu.add_separator()
        self.menu.add_command(label=MENU_PAD + "Close App", command=self.on_close)

    # Show the next Friday off beside each 9/80 schedule, so the right one can be picked by date.
    def refresh_schedule_menu(self):
        today = datetime.date.today()
        for index, (key, label) in enumerate(SCHEDULES.items()):
            if key.startswith("9/80"):
                friday = next_friday_off(today, key)
                self.schedule_menu.entryconfig(index, label=f"{MENU_PAD}{label} (next Friday off: {friday.strftime('%b %d')})")

    # Record the starting mouse and window position for dragging.
    def start_move(self, event):
        self._drag_start_x = event.x_root
        self._drag_start_y = event.y_root
        self._start_win_x = self.master.winfo_x()
        self._start_win_y = self.master.winfo_y()

    # Move the window based on mouse drag distance.
    def do_move(self, event):
        dx = event.x_root - self._drag_start_x
        dy = event.y_root - self._drag_start_y
        new_x = self._start_win_x + dx
        new_y = self._start_win_y + dy
        self.master.geometry(f"+{new_x}+{new_y}")

    # Show the popup menu at the mouse position.
    def show_popup(self, event):
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    # Show an About dialog with version information.
    def show_about(self):
        about_text = (
            f"{APP_NAME}\n"
            f"Version {VERSION}\n"
            "By Michael Jacobson\n\n"
            "A compact desktop countdown for tracking a retirement date, "
            "with saved settings in your Documents folder.\n\n"
            "Released under the MIT License.\n\n"
            "Use the right-click menu to set your work schedule, holidays, vacation, "
            "extra workdays, and messages."
        )
        messagebox.showinfo(f"About {APP_NAME}", about_text, parent=self.master)

    # Apply the current stay-on-top setting to the window.
    def set_topmost(self):
        self.master.attributes("-topmost", self.is_topmost.get())

    # Reset the window to the default position in the bottom-right corner, above the taskbar.
    def reset_position(self):
        w, h = WINDOW_WIDTH, WINDOW_HEIGHT
        screen_w = self.master.winfo_screenwidth()
        screen_h = self.master.winfo_screenheight()
        x = screen_w - w - 5
        y = screen_h - h - 50
        self.master.geometry(f"{w}x{h}+{x}+{y}")

    # Prompt until the user enters a valid retirement date string.
    # Returns the date string, or None if the user cancels.
    def prompt_for_date(self, initial):
        while True:
            date_str = self.ask_date_string(initial)
            if not date_str:
                return None
            date_str = date_str.strip()
            try:
                self.parse_date(date_str)
                return date_str
            except ValueError:
                messagebox.showerror(
                    "Invalid date",
                    "Could not understand that date.\n"
                    "Use a format like: June 1 2027 17:00:00 or June 1 2027",
                    parent=self.master
                )
                initial = date_str

    # Create a hidden parent window so that dialogs open centered on the screen.
    def create_dialog_parent(self):
        self.master.update_idletasks()
        temp_parent = tk.Toplevel(self.master)
        temp_parent.withdraw()
        temp_parent.transient(self.master)
        dialog_width = 320
        dialog_height = 120
        screen_w = self.master.winfo_screenwidth()
        screen_h = self.master.winfo_screenheight()
        x = (screen_w - dialog_width) // 2
        y = (screen_h - dialog_height) // 2
        temp_parent.geometry(f"{dialog_width}x{dialog_height}+{x}+{y}")
        return temp_parent

    # Show the date entry dialog centered on the screen.
    def ask_date_string(self, initial):
        temp_parent = self.create_dialog_parent()
        date_str = simpledialog.askstring(
            "Set Retirement Date",
            "Enter retirement date (e.g. June 1 2027 17:00:00):",
            initialvalue=initial,
            parent=temp_parent
        )
        temp_parent.destroy()
        return date_str

    # Load all settings from JSON (retirement date, window position, etc.).
    def load_settings(self):
        try:
            path = self.settings_file
            if not os.path.exists(path):
                # Fall back to the old location; the next save writes to the new one.
                path = self.legacy_settings_file
            if not os.path.exists(path):
                return {}
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
            return {}
        except Exception:
            return {}

    # Load a previously saved retirement date from JSON, if available.
    def load_saved_date(self):
        date_str = self.settings.get("retirement_date")
        if not date_str:
            return None
        # Validate the date string can be parsed; if not, ignore it.
        try:
            self.parse_date(date_str)
        except (ValueError, TypeError):
            return None
        return date_str

    # Load a list of days ("holidays", "vacation", or "extra_workdays") from settings.
    # Days are stored as "YYYY-MM-DD" strings. Invalid entries are ignored.
    def load_days(self, key):
        days = set()
        entries = self.settings.get(key, [])
        if not isinstance(entries, list):
            return days
        for entry in entries:
            try:
                days.add(datetime.datetime.strptime(str(entry), "%Y-%m-%d").date())
            except ValueError:
                pass
        return days

    # Load the user's messages from settings. Blank or invalid entries are ignored,
    # and the built-in messages are used if none are left.
    def load_messages(self):
        entries = self.settings.get("messages")
        if not isinstance(entries, list):
            entries = []
        messages = [" ".join(entry.split()) for entry in entries if isinstance(entry, str) and entry.strip()]
        return messages or list(DEFAULT_MESSAGES)

    # Load how often the message changes; anything missing or out of range means the default.
    def load_message_hours(self):
        hours = self.settings.get("message_hours")
        if type(hours) is int and MIN_MESSAGE_HOURS <= hours <= MAX_MESSAGE_HOURS:
            return hours
        return DEFAULT_MESSAGE_HOURS

    # Load the work schedule from settings; anything missing or invalid means 5/40.
    def load_schedule(self):
        schedule = self.settings.get("schedule")
        return schedule if isinstance(schedule, str) and schedule in SCHEDULES else DEFAULT_SCHEDULE

    # Save the current retirement date to JSON.
    def save_retirement_date(self, date_str):
        try:
            self.settings["retirement_date"] = date_str
            self.save_settings()
        except Exception:
            # If saving fails, fail silently; the app still functions, just without persistence.
            pass

    # Save all settings to JSON.
    def save_settings(self):
        try:
            os.makedirs(os.path.dirname(self.settings_file), exist_ok=True)
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f)
        except Exception:
            pass

    # Restore window position from settings, if available.
    def restore_window_position(self):
        try:
            pos = self.settings.get("window_position")
            if not pos:
                return False
            x = pos.get("x")
            y = pos.get("y")
            w = pos.get("width", WINDOW_WIDTH)
            h = pos.get("height", WINDOW_HEIGHT)
            if x is None or y is None:
                return False
            self.master.geometry(f"{w}x{h}+{x}+{y}")
            return True
        except Exception:
            return False

    # Save the current window position into settings.
    def save_window_position(self):
        try:
            x = self.master.winfo_x()
            y = self.master.winfo_y()
            w = self.master.winfo_width()
            h = self.master.winfo_height()
            self.settings["window_position"] = {"x": x, "y": y, "width": w, "height": h}
            self.save_settings()
        except Exception:
            pass

    # Handle application close: save window position and then close.
    def on_close(self):
        self.save_window_position()
        self.master.destroy()

    # Ask for a new retirement date and refresh the display.
    # Cancelling the dialog keeps the current date.
    def update_retirement_date(self):
        date_str = self.prompt_for_date(self.retirement_date)
        if not date_str:
            return
        self.retirement_date = date_str
        self.target_dt = self.parse_date(date_str)
        self.save_retirement_date(self.retirement_date)
        self.update_countdown(force=True)

    # Save the schedule picked in the menu and refresh the display.
    def update_schedule(self):
        self.settings["schedule"] = self.schedule.get()
        self.save_settings()
        self.update_countdown(force=True)

    # Open the holiday editor.
    def update_holidays(self):
        self.holidays = self.edit_days_off("Holidays", "holidays", self.holidays, self.vacation, "also vacation")
        self.update_countdown(force=True)

    # Open the vacation editor.
    def update_vacation(self):
        self.vacation = self.edit_days_off("Vacation", "vacation", self.vacation, self.holidays, "also a holiday")
        self.update_countdown(force=True)

    # Open the editor for days that are normally off but will be worked.
    def update_extra_workdays(self):
        self.extra_workdays = self.edit_days(
            "Extra Workdays", "extra_workdays", self.extra_workdays,
            "Days you already work are skipped in a range.",
            lambda date: "already a workday" if self.is_normal_workday(date) else None,
            lambda date: not self.is_normal_workday(date)
        )
        self.update_countdown(force=True)

    # Edit holidays or vacation, marking dates that are already off for another reason
    # and dates that still count because they are extra workdays.
    def edit_days_off(self, title, key, days, other_days, other_note):
        def get_note(date):
            if date in self.extra_workdays:
                return "extra workday, still counted"
            if not is_scheduled_workday(date, self.schedule.get()):
                return "already a day off"
            return other_note if date in other_days else None
        return self.edit_days(title, key, days, "Weekends in a range are skipped.", get_note,
                              lambda date: date.weekday() < 5)

    # Let the user edit a list of days, save it under the given settings key, and return it.
    # Cancelling the dialog keeps the current days.
    def edit_days(self, title, key, days, hint, get_note, include_in_range):
        temp_parent = self.create_dialog_parent()
        result = DaysDialog(temp_parent, title, days, hint, get_note, include_in_range).result
        temp_parent.destroy()
        if result is None:
            return days
        self.settings[key] = [date.isoformat() for date in sorted(result)]
        self.save_settings()
        return result

    # Open the message editor and refresh the display.
    # Cancelling the dialog keeps the current messages and hours.
    def update_messages(self):
        temp_parent = self.create_dialog_parent()
        result = MessagesDialog(temp_parent, self.messages, self.message_hours).result
        temp_parent.destroy()
        if result is None:
            return
        self.messages, self.message_hours = result
        # Keep the current message on screen until the next change is due.
        self.message_period = self.get_message_period(datetime.datetime.now())
        self.settings["messages"] = self.messages
        self.settings["message_hours"] = self.message_hours
        self.save_settings()
        self.update_countdown(force=True)

    # Convert a date string into a datetime value. Raises ValueError if it can't be parsed.
    def parse_date(self, date_str):
        for fmt in DATE_FORMATS:
            try:
                return datetime.datetime.strptime(date_str, fmt)
            except ValueError:
                pass
        raise ValueError(f"Unrecognized date: {date_str!r}")

    # Return a number that goes up by one each time the message is due to change.
    # Changes fall on the hour, and at midnight when the hours divide evenly into a day.
    def get_message_period(self, now):
        return (now.toordinal() * 24 + now.hour) // self.message_hours

    # Return the current message. A different one is picked at random when a change is due,
    # or when the current one is removed from the list.
    def get_current_message(self, now):
        period = self.get_message_period(now)
        if period != self.message_period or self.message not in self.messages:
            others = [message for message in self.messages if message != self.message]
            self.message = random.choice(others or self.messages)
            self.message_period = period
        return self.message

    # Return True if the date is a workday before extra workdays are considered.
    def is_normal_workday(self, date):
        return (is_scheduled_workday(date, self.schedule.get())
                and date not in self.holidays and date not in self.vacation)

    # Count workdays after today, up to and including the target date. Extra workdays always
    # count, even if they are also listed as a holiday or vacation. Today is not counted; the retirement day itself is,
    # since it is still a day of work.
    def get_workdays_remaining(self, now, target_dt):
        start_date = now.date()
        end_date = target_dt.date()
        if end_date <= start_date:
            return 0
        workdays = 0
        current = start_date
        while current < end_date:
            current += datetime.timedelta(days=1)
            if current in self.extra_workdays or self.is_normal_workday(current):
                workdays += 1
        return workdays

    # Refresh the countdown text and schedule the next update.
    def update_countdown(self, force=False):
        now = datetime.datetime.now()
        diff = self.target_dt - now
        if diff.total_seconds() <= 0:
            self.countdown_label.config(text="Retired!")
            self.workdays_label.config(text="0 workdays")
        else:
            days = diff.days
            hours = diff.seconds // 3600
            mins = (diff.seconds % 3600) // 60
            self.countdown_label.config(text=f"{days}d, {hours}h, {mins}m")
            workdays = self.get_workdays_remaining(now, self.target_dt)
            self.workdays_label.config(text=f"{workdays} workdays")
        self.target_label.config(text=f"Target: {self.target_dt.strftime('%b %d, %Y')}")
        message = self.get_current_message(now)
        size = get_message_font_size(self.master, message) or MESSAGE_MIN_SIZE
        self.message_label.config(text=message, font=(MESSAGE_FONT, size))
        if not force:
            self.master.after(30000, self.update_countdown)

if __name__ == "__main__":
    root = tk.Tk()
    app = RetirementCountdown(root)
    root.mainloop()