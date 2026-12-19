# Sound-BirdQuiz 🐦

![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Flet](https://img.shields.io/badge/UI-Flet%201.1.2-purple)
![Recordings](https://img.shields.io/badge/recordings-xeno--canto-green)
![License](https://img.shields.io/badge/license-GPL--3.0-blue)

A flexible quiz for training and testing your knowledge of bird sounds, using recordings from the
[xeno-canto.org](https://xeno-canto.org) online library.

**Highlights**
- Random recordings from the large xeno-canto library, so you learn the species in all its variation, not single recordings
- Ready-made lists of similar-sounding species, plus lists by habitat and taxon, or your own lists
- Confusion matrix showing which species you mix up, with targeted practice of exactly those species
- 728 European bird species, plus German bats (ultrasound slowed down) and grasshoppers
- Spectrogram view for every recording
- Learning-progress graph and per-species scores
- Free choice of sound type (song, call, ...), recording quality and length
- 6 languages for species names and interface (English, German, Italian, Spanish, French, Portuguese)

*A fun project by Julie Pieper and Lukas Griem.*

---

**Contents:** [Download and start](#download-and-start) · [xeno-canto API key](#last-step-xeno-canto-api-key) · [Alternative: run it with Python](#alternative-run-it-with-python) · [Using the quiz](#using-the-quiz) · [Troubleshooting](#troubleshooting) · [Requirements](#requirements) · [License](#license)

---

## Download and start

The easiest way: download the ready-made program. You don't need Python or any other setup.

Open the **[latest release](https://github.com/JuliePi/SoundBirdQuiz/releases/latest)** and, under **Assets**,
click the file for your system (`<version>` stands for the version number):

| Your system | File |
|---|---|
| **Windows 10/11** | `Sound-BirdQuiz-<version>-Windows.exe` |
| **Mac with Apple chip** (M1 or newer) | `Sound-BirdQuiz-<version>-macOS-AppleChip.zip` |
| **Mac with Intel chip** | `Sound-BirdQuiz-<version>-macOS-Intel.zip` |
| **Ubuntu 24.04 or newer**, Linux Mint 22, Debian 13 | `Sound-BirdQuiz-<version>-Linux-Ubuntu24.tar.gz` |
| **Ubuntu 22.04**, Linux Mint 21 | `Sound-BirdQuiz-<version>-Linux-Ubuntu22.tar.gz` |

The files are large because everything the quiz needs is included, and the first start takes a little longer.
The program is not signed, so Windows and macOS show a warning the first time.

### Windows

1. Double-click the downloaded `.exe`.
2. If “Windows protected your PC” appears: click **More info** → **Run anyway**.

### macOS

1. Double-click the downloaded `.zip` to unpack it, and move `SoundBirdQuiz.app` to your Applications folder.
2. Open it. If macOS blocks it: **System Settings** → **Privacy & Security** → scroll down → **Open Anyway**.

### Linux

1. Install the system packages for sound and the program window (asks for your password):
   ```bash
   sudo apt update
   sudo apt install libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0
   ```
   On Ubuntu 22.04 / Mint 21, write `libmpv1` instead of `libmpv2`.
2. Open a terminal in the download folder, then unpack and start the quiz:
   ```bash
   tar -xzf Sound-BirdQuiz-*-Linux-*.tar.gz
   ./SoundBirdQuiz
   ```

### Last step: xeno-canto API key

The recordings come from [xeno-canto.org](https://xeno-canto.org). To load them, the quiz needs a free personal key:

1. Register for free at <https://xeno-canto.org> and log in.
2. Click your name / **Account** at the top. Your **API key** is shown there. Copy it.
3. In the quiz: **gear icon** at the bottom left → **Xeno-Canto** → paste the key → **Save**.

That’s it: pick **Quiz with 10 random species** and have fun!

---

## Alternative: run it with Python

Instead of the ready-made program, you can run the quiz from its source code, for example if you want to change
something, add your own pictures, or there is no file for your system.

### Windows with Python

1. **Download the quiz:** click the green **Code** button at the top of this page → **Download ZIP**.
   Right-click the downloaded file → **Extract all**, and put the folder somewhere easy to find, e.g. `C:\Sound-BirdQuiz`
   (not inside OneDrive).
2. **Install Python 3.12** (the free program the quiz runs on): go to <https://www.python.org/downloads/windows/>
   and download the “Windows installer (64-bit)”. Start it and **tick “Add python.exe to PATH”** at the very bottom
   of the first window, then click **Install Now**.
3. **Set up the quiz:** open the quiz folder and double-click **`Einrichten.bat`** (German for “set up”).
   A black window opens and installs everything the quiz needs. This takes a few minutes; wait until it says
   **“Fertig”** (done). You only need to do this once.
4. **Start the quiz:** double-click **`Vogelquiz_starten.bat`**.
   Tip: right-click it → **Send to** → **Desktop (create shortcut)**, so you can start it from your desktop next time.
   On the very first start the quiz downloads its program window once (about 100 MB), so it takes a little longer.
5. **Get your free xeno-canto key** (needed for the recordings), see [above](#last-step-xeno-canto-api-key).

### Linux / Ubuntu with Python

1. **Download the quiz:** click the green **Code** button at the top of this page → **Download ZIP**.
   Unzip it into your home folder, e.g. `~/Sound-BirdQuiz` (not onto a USB stick).
2. **Open a terminal in the quiz folder:** press **Ctrl + Alt + T** and type `cd ~/Sound-BirdQuiz`.
3. **Install the system packages** for Python, sound and the program window (asks for your password):
   ```bash
   sudo apt update
   sudo apt install python3 python3-venv python3-pip libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0
   ```
   On Ubuntu 22.04 / Mint 21, write `libmpv1` instead of `libmpv2`.
4. **Set up the quiz:** type `bash einrichten.sh` (German for “set up”) and wait until it says **“Fertig”** (done).
   You only need to do this once.
5. **Start the quiz:** type `bash starten.sh`.
   On the very first start the quiz downloads its program window once (about 100 MB), so it takes a little longer.
6. **Get your free xeno-canto key** (needed for the recordings), see [above](#last-step-xeno-canto-api-key).

### Setting it up by hand

On a Mac, or if the setup scripts don’t work for you, install everything manually from inside the quiz folder.

Windows (open a command prompt in the folder by typing `cmd` into the Explorer address bar):
```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

Linux and macOS:
```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

---

## Using the quiz

- **Quiz with new settings:** type species names (comma-separated, in any of the six languages or
  scientific) or use **Choose list** for a ready-made list. **My problem species** lives there too.
- **Game mode:** **Free practice**, or **3 lives**, where the game ends after your third mistake.
  Skipping is free, and your score goes into the record list for that species list.
- **During the quiz:** keys **1–9, 0, A–Z** pick an answer (arrow keys + Enter work too),
  **Space** replays the recording and **Enter** moves on. Hover over the **©** to see where and
  when the recording was made.
- **Results:** overview, per-species scores, **Confusions** (who you mixed up with whom),
  species trend and daily stats.
- **Gear icon (General settings):** language, minimum recording quality, maximum recording length,
  size of the spectrogram, statistics, and deleting results or record lists.

---

## Troubleshooting

### Downloaded program

| Problem | Solution |
|---|---|
| Windows: “Windows protected your PC” | The program is not signed. Click **More info** → **Run anyway**. |
| macOS: the app “cannot be opened” or is blocked | **System Settings** → **Privacy & Security** → **Open Anyway**. Also check that you downloaded the right file for your chip (Apple menu → About This Mac). |
| Linux: `error while loading shared libraries: libmpv.so…` | The system packages are missing (see [Linux](#linux)), or you have the file for the other Ubuntu version. |
| Linux: `Permission denied` | Run `chmod +x SoundBirdQuiz` once. |
| Your virus scanner blocks the program | Allow it in the scanner, or [run the quiz with Python](#alternative-run-it-with-python) instead. |

The tips on sound, recordings and bird pictures in the tables below apply to the downloaded program too.

### Windows with Python (problems)

| Problem | Solution |
|---|---|
| `py` or “Python wurde nicht gefunden” (Python not found) | Python is not installed, or “Add python.exe to PATH” was not ticked. Run the installer again → “Modify”, or reinstall. |
| Message about “execution policies” when running `activate` | You are in PowerShell. Type `cmd`, press Enter and try again. |
| `No module named ...` | The environment is not active (the prompt must start with `(.venv)`), or setup did not finish. Run `Einrichten.bat` again. |
| The window does not open | Run `Einrichten.bat` again. If that does not help, make sure you unzipped the folder (“Extract all”) and are not starting it from inside the ZIP. |
| First start: `PermissionError: [WinError 5] … \.flet\client\flet-desktop-…` | Your virus scanner briefly locks Flet’s freshly unpacked files. The quiz retries up to 4 times by itself. If it still fails, close all quiz windows, delete the folder `%USERPROFILE%\.flet\client` (type it into the Explorer address bar) and start again. Don’t double-click the start file several times in a row. |
| Which Python version? | 3.12 is best. 3.10 to 3.14 work too (tested with 3.14). To switch versions, delete the `.venv` folder and run `Einrichten.bat` again. If several versions are installed, `Einrichten.bat` picks 3.12 automatically. |
| No recordings / xeno-canto error | The API key is missing or wrong. Check your internet connection. xeno-canto is sometimes overloaded, so wait a moment and try again. |
| No sound | Check the audio output device in Windows. On “Windows N” editions: Settings → Apps → Optional features → install the “Media Feature Pack”. |
| Many errors while loading bird pictures | Wikipedia slows down too many requests. Wait a moment; pictures that have loaded are kept. |
| The folder is in OneDrive and things are slow or fail | Move the folder, e.g. to `C:\Sound-BirdQuiz`. |

### Linux with Python (problems)

| Problem | Solution |
|---|---|
| `error while loading shared libraries: libmpv.so…` or `libsecret…` | The system packages are missing. Run the `sudo apt install …` command from step 3 again. |
| `PermissionError: [Errno 13] Permission denied: …/data/user` | The folder does not belong to you or is not writable (happens after copying with `sudo` or from a USB stick). Run `sudo chown -R $USER:$USER ~/Sound-BirdQuiz` and `chmod -R u+rwX ~/Sound-BirdQuiz` once (adjust the path). If the folder is on a USB stick or a Windows partition, copy it to your home directory first. `einrichten.sh` and `starten.sh` check this and tell you what to do. |
| The terminal prompt starts with `(base)` (Conda/Miniconda/Anaconda is active) | Usually no problem, because the quiz uses its own Python in `.venv` and `einrichten.sh` picks Ubuntu’s Python. If something still goes wrong: `conda deactivate`, delete `.venv` (`rm -rf .venv`) and run `bash einrichten.sh` again. |
| `ensurepip is not available` or `venv` fails | `sudo apt install python3-venv python3-pip`, then run `bash einrichten.sh` again. |
| `Permission denied` for `./einrichten.sh` | Start it with `bash einrichten.sh`; then the file does not need to be executable. |
| `No module named ...` | Setup did not finish. Run `bash einrichten.sh` again. |
| The window opens but there is no sound | `gstreamer1.0-plugins-good` from step 3 is missing, or check the volume and output device in your system settings. |
| No recordings / xeno-canto error | The API key is missing or wrong. Check your internet connection. xeno-canto is sometimes overloaded, so wait a moment and try again. |
| Many errors while loading bird pictures | Wikipedia slows down too many requests. Wait a moment; pictures that have loaded are kept. |

### Starting fresh

Your results, settings and API key are stored in the `data/user/` folder, downloaded pictures and recordings in `cache/`.
Delete `cache/` to free space, or both folders to reset the quiz completely. You find them here:

| | Folder |
|---|---|
| Downloaded program, Windows | `%LOCALAPPDATA%\SoundBirdQuiz` (type it into the Explorer address bar) |
| Downloaded program, macOS and Linux | `SoundBirdQuiz` in your home folder |
| Run with Python | the quiz folder itself |

### Requirements

| | |
|---|---|
| **Windows 10/11**, **macOS** or **Linux** | Linux tested on Ubuntu 24.04 (22.04, Debian 12 and Mint work too) |
| **Internet** | for the download and for the recordings |
| **Python 3.12** | only if you run the quiz with Python; 3.10 to 3.14 work too |
| **xeno-canto API key** | free, see [above](#last-step-xeno-canto-api-key) |

If you run the quiz with Python: all packages are listed in `requirements.txt` and are installed automatically during setup:
`flet 1.1.2`, `flet-desktop`, `flet-audio`, `flet-charts` (interface, sound, charts),
`pandas`, `numpy`, `matplotlib`, `seaborn` (analysis), `requests`, `aiohttp`, `beautifulsoup4` (internet).

| Files | Used for |
|---|---|
| `Einrichten.bat`, `Vogelquiz_starten.bat` | running it with Python on Windows |
| `einrichten.sh`, `starten.sh` | running it with Python on Linux |
| `main.py`, `vogelquiz/`, `data/`, `assets/` | the quiz itself (the same on every system) |
| `.github/workflows/release.yml`, `tools/` | builds the program files for each release |

---

## Credits

Recordings: [xeno-canto.org](https://xeno-canto.org) (licence per recording, see © in the quiz).
Bird pictures: Wikipedia/Wikimedia Commons (author and licence per picture, see ©) and Lukas Griem.

## License

The code and the bundled images are licensed under the [GNU General Public License v3.0](LICENSE).
Recordings and Wikipedia images are not part of this repository; they are loaded at runtime and keep their own licenses (shown via © in the quiz).
