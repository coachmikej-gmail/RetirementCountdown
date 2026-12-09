# Retirement Countdown

A small, semi-transparent desktop widget that counts down to your retirement date.

It shows:

- the target retirement date
- the time remaining in days, hours, and minutes
- the number of workdays left (based on your work schedule, holidays, vacation, and extra workdays)
- a message that changes every 1 to 24 hours

The window has no title bar, stays on top of other windows by default, and remembers its position between runs.

## Requirements

- Windows, macOS, or Linux
- Python 3.8 or newer with tkinter (included with the standard Windows and macOS installers from python.org)

It uses only the Python standard library, so there is nothing to install.

## Running

On Windows, double-click `RetirementCountdown.pyw`. The `.pyw` extension runs it without a console window. You can also start it from a command prompt:

```
pythonw RetirementCountdown.pyw
```

To see error output while troubleshooting, run it with a console:

```
python RetirementCountdown.pyw
```

On the first run, you'll be asked for your retirement date. Use a format like `June 1 2027 17:00:00` or `June 1 2027`.

To launch it at sign-in on Windows, put a shortcut to `RetirementCountdown.pyw` in your Startup folder. Press Win+R and run `shell:startup` to open that folder.

## Using it

| Action | Result |
| --- | --- |
| Left-drag (or middle-drag) | Move the window |
| Right-click | Open the menu |

Menu options:

- **Stay on Top**: keep the window above other windows
- **Reset Position**: move the window back to the bottom-right corner
- **Update Retirement Date**: change the target date (Cancel keeps the current one)
- **Work Schedule**: pick 5/40, 4/10, 9/80 A, or 9/80 B (see [Work schedules](#work-schedules))
- **Holidays...**: add or remove holidays (see [Holidays and vacation](#holidays-and-vacation))
- **Vacation...**: add or remove vacation days, the same way as holidays
- **Extra Workdays...**: add days you'll work that are normally off (see [Extra workdays](#extra-workdays))
- **Messages...**: add or remove the messages shown at the bottom, and set how often they change (see [Messages](#messages))
- **About**: version information
- **Close App**: save the window position and exit

### Work schedules

| Schedule | Days off |
| --- | --- |
| 5/40 (default) | Weekends |
| 4/10 | Weekends and every Friday |
| 9/80 A | Weekends and every other Friday |
| 9/80 B | Weekends and the Fridays that 9/80 A works |

Employers don't all use the letters A and B the same way. The menu shows the next Friday off beside each 9/80 schedule, so pick the one whose date matches yours.

### Holidays and vacation

**Holidays...** and **Vacation...** each open a list of dates that are left out of the workday count.

- **Add a day**: type it in "Date" and click Add or press Enter. Formats like `12/25/2026`, `2026-12-25`, and `Dec 25 2026` all work.
- **Add a range**: also fill in "Through", for example for a trip or a holiday shutdown. Weekends in the range are skipped.
- **Remove days**: select them in the list and click Remove or press Delete.
- **Save** keeps your changes, and **Cancel** discards them.

Dates that are already off for another reason are marked in the list.

If you used **Workday Offset** in version 1.0.3, it has been replaced by the vacation list. Your old offset is no longer subtracted, so enter those days as dates instead.

### Extra workdays

Use **Extra Workdays...** for a day you'll work even though you normally have it off, such as a Saturday, a Friday off on a 9/80 or 4/10 schedule, or a holiday. Each one adds a day to the workday count.

It works like the holiday and vacation lists, except that a range includes weekends and skips days you already work. An extra workday always counts, even if the same date is listed as a holiday or vacation.

### Messages

The bottom line shows a message picked at random from your list. It changes every hour unless you set a different time, and the same message is never shown twice in a row unless it's the only one. The app comes with a set of built-in messages, and **Messages...** lets you change them:

- **Add**: type a message and click Add or press Enter. Longer messages are shown in smaller text, and ones that still don't fit are rejected.
- **Remove**: select messages, including built-in ones, and click Remove or press Delete. At least one message must stay in the list.
- **Change message every**: set how often the message changes, from 1 to 24 hours. Changes happen on the hour, and 24 changes it once a day at midnight.
- **Restore Defaults**: add back any built-in messages you removed. Your own messages are kept.
- **Save** keeps your changes, and **Cancel** discards them.

## Settings

Settings are stored in `retirement_settings.json` in your Documents folder. If Windows redirects Documents to OneDrive, the file goes in the OneDrive folder.

```json
{
  "retirement_date": "June 1 2027 17:00:00",
  "window_position": {"x": 1715, "y": 920, "width": 200, "height": 110},
  "schedule": "9/80A",
  "holidays": ["2026-11-26", "2026-12-25", "2027-01-01"],
  "vacation": ["2027-03-15", "2027-03-16"],
  "extra_workdays": ["2027-01-09"],
  "messages": ["Happy Retirement!", "Gone fishing!"],
  "message_hours": 1
}
```

The app saves all of these for you. If you edit the file by hand, close the app first. `schedule` is `5/40`, `4/10`, `9/80A`, or `9/80B`, and `holidays`, `vacation`, and `extra_workdays` use `YYYY-MM-DD` dates. Entries it can't read are ignored. If `messages` is missing or empty, the built-in messages are used. `message_hours` is a whole number from 1 to 24.

### How workdays are counted

Today is not counted. Every scheduled workday from tomorrow through the retirement date is counted, including the retirement day itself if you're scheduled to work it, except any listed holidays and vacation days. Each day is only subtracted once, even if it's listed as both a holiday and vacation or falls on a day you already have off. Extra workdays are then included, even on weekends, holidays, and vacation days.

## Contact

Michael Jacobson: [coachmikej@gmail.com](mailto:coachmikej@gmail.com)

## License

MIT. See [LICENSE](LICENSE).
