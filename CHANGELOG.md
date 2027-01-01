# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [1.09] - 2026-12-31

### Added
- Light and dark mode. The window follows the Windows setting, also while it is open.
- The window can be made as small as 360 × 480. The boxes then stand one below the
  other, buttons become icons and the content scrolls.
- Suggested Alternatives has a field to type your own word, in Persian or English.
  It works for typed, spoken and translated words. For typed Pinglish the word is
  remembered; for spoken and translated words it changes only the current text.

### Changed
- New design with calmer colours, larger small texts and shorter hints. Suggested
  Alternatives is now next to Persian Output.
- Text sizes stay between a smallest and a largest value, and the content has a
  largest width (about 70 characters per line in the text boxes), so nothing gets
  huge on a large monitor.
- The window opens in the size you used last and never larger than the screen.

### Fixed
- After a spelling was chosen once, the other spellings of that word were no longer
  offered.
- When the same word stands in a text twice, correcting one no longer changes the
  other while you continue typing.

## [1.08] - 2026-12-31

### Added
- English text is also written as Pinglish in Pinglish Input, so people see how to
  type and say the Persian sentence. A hyphen marks the linking -e that Persian
  does not write: `doost-e man`. Typing `-e` or `-ye` works too.
- Some spoken English terms that speech recognition writes in Persian letters
  stay in English, such as Agent, Prompt and API.

### Changed
- The English meaning of Pinglish and spoken text now appears in the English box,
  which has its own copy button, instead of under Persian Output.
- Speech and Pinglish without punctuation are translated sentence by sentence.
  `salam amir khoobi` now gives "Hey, Amir. How are you?", and sentences no
  longer get lost in long speech.
- About 5,000 more words convert correctly where the engine gave no real word,
  such as `manba` (منبع) and `biyayand` (بیایند).
- Spoken words are written with their vowels in Pinglish Input (`mobarak`, not
  `mebark`).

## [1.07] - 2026-12-31

### Added
- English box next to Pinglish Input: English is translated into Persian as you
  type, offline on your PC, with Mozilla's Firefox Translations models. Text in
  double quotes stays in English there too.
- English meaning of Pinglish and spoken text under Persian Output, with a copy
  button. It is always made on your PC.
- Optional online translation for the English box with your own Google Cloud or
  Microsoft Translator key. If the service fails, the offline model steps in.
- Button that opens the current text in Google Translate in the browser.

### Changed
- The privacy policy describes the optional online translation.
- The installer is larger because it contains the translation models.

### Fixed
- Text in Pinglish Input uses the full width of the box before it wraps.
- Spelling of everyday verb forms such as `shode` (شده), `rafte` (رفته),
  `oomade` (اومده) and `miaram` (میارم).

## [1.06] - 2026-12-31 (not published separately, included in 1.07)

### Added
- Text in double quotes stays in English: `man az "Agents" estefade mikonam`
  becomes `من از "Agents" استفاده می‌کنم`. It works for one or several words,
  with straight or curly quotes, and already while the closing quote is missing.
- German README (`README.de.md`), linked from the English and Persian READMEs.

### Changed
- Pinglish is in the Microsoft Store
  (https://apps.microsoft.com/detail/9PLPN1KMX104). Both READMEs now offer the
  Store as the recommended download, with the GitHub installer as an option.

### Fixed
- Text before the first Pinglish word no longer disappears from Persian Output:
  `5 ta ketab` gives `5 تا کتاب`, not `تا کتاب`.

## [1.05] - 2026-11-26

### Added
- Microsoft Store package (MSIX), built and tested by GitHub Actions next to
  the .exe installer. Windows asks before the first microphone use; starting
  with Windows is off by default and can be switched on in Settings; typing
  `pinglish` in the Run box (Win+R) starts the app.
- winget manifests for 1.04 in `packaging/winget/`, with steps to submit them
  to the Windows Package Manager catalog.

### Changed
- In the Store version, Pinglish leaves its taskbar identity and start
  command to Windows, so pinning it to the taskbar works there. The .exe
  version behaves as before.
- README, release notes and the signing guide now say plainly that the
  installer is not code-signed (the SignPath Foundation application was
  declined for now), and how to check a download with its checksum.

## [1.04] - 2026-11-26

### Changed
- Only one Pinglish runs at a time. Opening it again (Start menu, desktop
  icon) brings the running window to the front instead of starting a second
  copy.
- The installer says when Pinglish is already installed: it asks before
  installing the same version again, says when it updates an older version,
  and asks before replacing a newer version with an older one.

### Fixed
- A window size saved while Pinglish was hidden in the tray (e.g. 160 x 28)
  is no longer kept.

## [1.03] - 2026-11-26

### Added
- The mic works right after installation: Chromium's public speech key is built
  in as the default.
- Installer build recipe in `installer/` (PyInstaller + Inno Setup), bundling
  Flet's window program so nothing is downloaded at start-up.
- Privacy policy (PRIVACY.md), shown by the installer, with an option to turn
  speech recognition off.
- GitHub Actions workflow that builds the installer from source, ready for
  free code signing via SignPath Foundation.
- Optional own Google Cloud Speech-to-Text key (`data/google_cloud_key.txt`
  or `GOOGLE_CLOUD_SPEECH_KEY`), used instead of the free endpoint when set.

### Changed
- When installed, user files live in `%LOCALAPPDATA%\Pinglish`; from source
  they stay in `data/`.
- Clearer status messages when a speech service refuses a request.

## [1.02] - 2026-11-26

First public release.

### Added
- Speech is also written into Pinglish Input as Pinglish, so typing can
  continue after dictation.
- Persian punctuation (`؟` `،` `؛`) in Persian Output, including spoken
  "علامت سوال" after a pause.
- Taskbar pin name "Pinglish" with the app icon and launcher.
- The free-endpoint key can be overridden with `GOOGLE_SPEECH_KEY` or `data/speech_key.txt`.

### Fixed
- Live speech results now appear without moving the mouse.
- The last words before stopping, and soft word endings, are no longer cut.
- A soft first word right after pressing the mic is kept.
- A silent headset no longer freezes the mic, and Stop always ends.
- A crash when the mic was pressed during the start-up check.
- Quit always ends the app, and the window never stays on "Working...".
- Live convert always starts switched on.
