# Changelog

All notable changes to this project are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/).

## [1.4.0] - 2026-12-08

### Added
- **Extra Workdays...** in the right-click menu, for days you'll work that are normally off, such as a Saturday, a scheduled Friday off, or a holiday.

### Changed
- Adding a range of dates with nothing to add, such as a weekend in the holiday list, now shows a message instead of doing nothing.

## [1.3.0] - 2026-12-08

### Added
- **Change message every** in the Messages window, for setting how often the message changes, from 1 to 24 hours.

### Changed
- The bottom message now changes every hour by default instead of once a day, and never repeats twice in a row unless it's the only message.

## [1.2.0] - 2026-12-08

### Added
- **Messages...** in the right-click menu, for adding and removing the messages shown at the bottom. At least one message is required, and Restore Defaults brings back the built-in ones.
- Longer messages are shown in smaller text so they fit the window.

## [1.1.0] - 2026-12-07

### Added
- **Work Schedule** in the right-click menu, with 5/40 (the default), 4/10, 9/80 A, and 9/80 B. The menu shows the next Friday off for each 9/80 schedule.
- **Holidays...** in the right-click menu, for adding and removing holidays one at a time or as a date range. Previously, holidays could only be added by editing the settings file.
- **Vacation...** in the right-click menu, for listing vacation days the same way. Days drop out of the count on their own as they pass.

### Fixed
- The **Stay on Top** check mark was black on a dark menu and hard to see. It's now white and no longer covers the menu text.

### Removed
- **Workday Offset...**, replaced by the vacation list. A saved `workday_offset` is now ignored.

## [1.0.3] - 2026-10-21

### Added
- **Workday Offset...** in the right-click menu. It asks for a whole number of days (vacation, holidays) to subtract from the remaining workdays. The number is saved as `workday_offset` in the settings file.

## [1.0.2] - 2026-10-02

### Added
- Optional `holidays` list in the settings file. These dates are left out of the workday count.
- README, LICENSE (MIT), and this changelog.

### Changed
- Renamed `RetirementCountdown.py` to `RetirementCountdown.pyw` so it runs without a console window on Windows.
- The bottom message is now picked once per day instead of changing every 30 seconds.
- The settings file now goes in the real Documents folder, including when it's redirected to OneDrive. Settings from the old `%USERPROFILE%\Documents` location are read automatically and moved on the next save.
- Cancelling the date dialog now keeps the current date instead of showing a "using default" message.

### Fixed
- The source file used non-breaking spaces for indentation, which stopped Python from running it.
- An unreadable date entered through "Update Retirement Date" was saved anyway, which caused an error popup on every launch. Invalid dates are now rejected, and you're asked again.
- The default window height didn't match between Reset Position (110 px) and restoring a saved position (130 px).

## [1.0.1]

### Added
- The retirement date and window position are saved in a settings file in the Documents folder.

## [1.0.0]

### Added
- Initial release: a translucent, borderless countdown window with the target date, time remaining, workdays remaining, and a rotating message.
