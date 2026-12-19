# Sound-BirdQuiz 🐦

![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Flet](https://img.shields.io/badge/UI-Flet%201.1.2-purple)
![Recordings](https://img.shields.io/badge/recordings-xeno--canto-green)
![License](https://img.shields.io/badge/license-GPL--3.0-blue)

A flexible quiz for training and testing your knowledge of bird sounds, using recordings from the
[xeno-canto.org](https://xeno-canto.org) online library.

<!-- Screenshots: save them in docs/screenshots/ and remove this comment around the two lines below.
<img src="docs/screenshots/quiz.png" width="49%"> <img src="docs/screenshots/confusions.png" width="49%">
-->

*A fun project by Julie Pieper and Lukas Griem.*

**Contents:** [Features](#features) · [Download and start](#download-and-start) · [xeno-canto API key](#xeno-canto-api-key) · [Using the quiz](#using-the-quiz) · [Run from source](#run-from-source) · [Troubleshooting](#troubleshooting) · [License](#license)

---

## Features

- Random recordings from the large xeno-canto library, so you learn the species in all its variation, not single recordings
- Confusion matrix showing which species you mix up, with targeted practice of exactly those species
- Ready-made lists of similar-sounding species, plus lists by habitat and taxon, or your own lists
- "Several at once" mode with overlapping recordings, like a real dawn chorus
- 728 European bird species, plus German bats (ultrasound slowed down) and grasshoppers
- Spectrogram view for every recording
- Learning-progress graph, per-species scores and your top 3 best and worst species
- Seeds to replay exactly the same round, or to challenge friends
- Free choice of sound type (song, call, ...), recording quality and length
- 6 languages (English, German, Italian, Spanish, French, Portuguese), light and dark theme

---

## Download and start

Open the **[latest release](https://github.com/JuliePi/SoundBirdQuiz/releases/latest)** and, under **Assets**,
download the file for your system. No Python or other setup needed.

| Your system | File |
|---|---|
| Windows 10/11 | `…-Windows.exe` |
| Mac with Apple chip (M1 or newer) | `…-macOS-AppleChip.zip` |
| Mac with Intel chip | `…-macOS-Intel.zip` |
| Ubuntu 24.04 or newer, Mint 22, Debian 13 | `…-Linux-Ubuntu24.tar.gz` |
| Ubuntu 22.04, Mint 21 | `…-Linux-Ubuntu22.tar.gz` |

- **Windows:** double-click the `.exe`. If “Windows protected your PC” appears, click **More info** → **Run anyway**.
- **macOS:** unpack the `.zip`, move `SoundBirdQuiz.app` to Applications and open it. If macOS blocks it:
  **System Settings** → **Privacy & Security** → **Open Anyway**.
- **Linux:** install the sound packages once, then unpack and start:
  ```bash
  sudo apt install libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0
  tar -xzf Sound-BirdQuiz-*-Linux-*.tar.gz
  ./SoundBirdQuiz
  ```
  On Ubuntu 22.04 / Mint 21, use `libmpv1` instead of `libmpv2`.

The quiz downloads recordings and bird pictures live while you play, so it needs an internet connection.
The first start takes a little longer.

### xeno-canto API key

The quiz needs a free key to load recordings:

1. Register at <https://xeno-canto.org> and log in.
2. Click your name / **Account** at the top and copy your **API key**.
3. In the quiz: **gear icon** at the bottom left → **Xeno-Canto** → paste the key → **Save**.

Then pick **Quiz with 10 random species** and have fun!

---

## Using the quiz

- **Quiz with new settings:** type species names (in any of the six languages or scientific), pick a
  ready-made list with **Choose list**, or browse all species with **Show species**.
- **Game modes:** **Free practice**, **3 lives** (with a record list per species list), or **Several at once**
  (2–5 overlapping recordings; tick every species you hear).
- **During the quiz:** keys **1–9, 0, A–Z** pick an answer, **Space** replays, **Enter** moves on.
  Hover over **©** to see where and when the recording was made.
- **Results:** **This round** (overview, per species, confusions) and **Overall** (top 3, analysis, species trend, daily stats).
  **Same round** replays the round with its seed.
- **Gear icon:** language and theme, recording quality and length, spectrogram size, your own species lists, and resetting results.

---

## Run from source

For developers, or if there is no file for your system. Needs Python 3.10–3.14 (3.12 recommended).

```bash
git clone https://github.com/JuliePi/SoundBirdQuiz.git
cd SoundBirdQuiz
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt   # Windows: .venv\Scripts\python
.venv/bin/python main.py
```

On Linux, also install `python3-venv` and the sound packages from [Download and start](#download-and-start).
On Windows, `Einrichten.bat` (set up) and `Vogelquiz_starten.bat` (start) do the same with a double-click;
on Linux, `einrichten.sh` and `starten.sh`.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| Windows: the `.exe` is blocked with no “Run anyway” | **Smart App Control** is on and blocks all unsigned programs. Use [Run from source](#run-from-source) instead. |
| Your virus scanner blocks the program | Allow it in the scanner, or use [Run from source](#run-from-source). |
| macOS: the app “cannot be opened” | **System Settings** → **Privacy & Security** → **Open Anyway**. Check that the file matches your chip (Apple menu → About This Mac). |
| Linux: `error while loading shared libraries: libmpv.so…` | The sound packages are missing, or you have the file for the other Ubuntu version. |
| Linux: `Permission denied` | Run `chmod +x SoundBirdQuiz` once. |
| No recordings / xeno-canto error | Check the API key and your internet connection. xeno-canto is sometimes overloaded; try again in a moment. |
| The quiz is slow / recordings take long to load | Every recording is downloaded live, and some are several minutes long. Under **gear icon** → **Maximum recording length**, choose **Up to 15 seconds** or **Up to 30 seconds**. Switching off **Show spectrogram** in the quiz settings can help too. xeno-canto is sometimes overloaded; then it helps to wait a moment. |
| No sound | Check your audio output device. Windows “N” editions: install the “Media Feature Pack” under Optional features. |
| Errors while loading bird pictures | Wikipedia slows down too many requests. Wait a moment; loaded pictures are kept. |
| Start fresh | Delete the data folder: `%LOCALAPPDATA%\SoundBirdQuiz` (Windows), `~/SoundBirdQuiz` (macOS/Linux), or `data/user/` and `cache/` when run from source. |

**Requirements:** Windows 10/11, macOS or Linux (tested on Ubuntu 22.04/24.04), an internet connection while you play
and a free xeno-canto API key. Running from source also needs Python 3.10–3.14 and the packages in `requirements.txt`.

---

## Credits

Recordings: [xeno-canto.org](https://xeno-canto.org) (licence per recording, see © in the quiz).
Bird pictures: Wikipedia/Wikimedia Commons (author and licence per picture, see ©) and Lukas Griem.

## License

The code and the bundled images are licensed under the [GNU General Public License v3.0](LICENSE).
Recordings and Wikipedia images are not part of this repository; they are loaded at runtime and keep their own licenses (shown via © in the quiz).
