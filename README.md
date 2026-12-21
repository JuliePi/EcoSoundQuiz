<h1><picture><source media="(prefers-color-scheme: dark)" srcset="assets/images/logo/logo_dark.png"><img src="assets/images/logo/logo_light.png" height="64" align="absmiddle" alt="EcoSoundQuiz logo"></picture> EcoSoundQuiz</h1>

![Python](https://img.shields.io/badge/python-3.10%E2%80%933.14-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Flet](https://img.shields.io/badge/UI-Flet%201.1.2-purple)
![Recordings](https://img.shields.io/badge/recordings-xeno--canto-green)
![License](https://img.shields.io/badge/license-GPL--3.0-blue)

A flexible quiz for training and testing your knowledge of animal sounds, using recordings from the
[xeno-canto.org](https://xeno-canto.org) online library.

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/quiz-dark.png"><img src="docs/screenshots/quiz-light.png" width="49%" alt="Quiz round with spectrogram and answer buttons"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/confusions-dark.png"><img src="docs/screenshots/confusions-light.png" width="49%" alt="Results page showing which species were confused"></picture>

**Contents:** [Highlights](#highlights) · [Download and start](#download-and-start) · [xeno-canto API key](#xeno-canto-api-key) · [Using the quiz](#using-the-quiz) · [Run from source](#run-from-source) · [Troubleshooting](#troubleshooting) · [License](#license)

---

## Highlights

- **Random recordings:** every question draws a random recording from the huge xeno-canto library, so you learn each species in all its variation instead of memorising single
  recordings
- **Species coverage:** select from over 12,000 species worldwide, including birds, bats, grasshoppers and crickets, frogs and land mammals
- **Detailed feedback:** a confusion matrix shows which species you mix up, and you can practise exactly those species, while a progress graph shows how you improve
- **Personal and pre-defined lists:** build your own lists of animal sounds you want to practice or use ready-made lists of species that are easy to confuse
- **Language support:** play in English, German, Italian, Spanish, French or Portuguese, or with scientific names

---

## Download and start

Open the **[latest release](https://github.com/JuliePi/EcoSoundQuiz/releases/latest)** and, under **Assets**,
download the file for your system. 

| Your system | File |
|---|---|
| Windows 10/11 | `…-Windows.exe` |
| Mac with Apple chip (M1 or newer) | `…-macOS-AppleChip.zip` |
| Mac with Intel chip | `…-macOS-Intel.zip` |
| Ubuntu 24.04 or newer, Mint 22, Debian 13 | `…-Linux-Ubuntu24.tar.gz` |
| Ubuntu 22.04, Mint 21 | `…-Linux-Ubuntu22.tar.gz` |

- **Windows:** double-click the `.exe`. If “Windows protected your PC” appears, click **More info** → **Run anyway**.
- **macOS:** unpack the `.zip`, move `EcoSoundQuiz.app` to Applications and open it. If macOS blocks it:
  **System Settings** → **Privacy & Security** → **Open Anyway**.
- **Linux:** install the sound packages once, then unpack and start:
  ```bash
  sudo apt install libmpv2 libgstreamer-plugins-base1.0-0 gstreamer1.0-plugins-good libsecret-1-0
  tar -xzf EcoSoundQuiz-*-Linux-*.tar.gz
  ./EcoSoundQuiz
  ```
  On Ubuntu 22.04 / Mint 21, use `libmpv1` instead of `libmpv2`.

The quiz downloads recordings and animal pictures live while you play, so it needs an internet connection.
The first start takes a little longer.

### xeno-canto API key

The quiz needs a free key to load recordings:

1. Register at <https://xeno-canto.org> and log in.
2. Click your name / **Account** at the top and copy your **API key**.
3. In the quiz: **gear icon** at the bottom left → **Xeno-Canto** → paste the key → **Save**.

Then you are ready to start!

---

## Using the quiz

- **Quiz with new settings:** type species names (in any of the six languages or scientific), pick a
  ready-made list with **Choose list**, or browse all species with **Show species**.
- **Game modes:**
  - **Free practice:** play as many rounds as you like.
  - **3 lives:** the game ends after three mistakes, with a record list per species list.
  - **Increasing difficulty:** start with 2 species. Every 5 correct answers in a row add a new one, first from your
    list, then from related lists.
  - **Several at once:** up to 5 recordings overlap; tick every species you hear.
- **During the quiz:** keys **1–9, 0, A–Z** pick an answer, **Space** replays, **Enter** moves on.
  Hover over **©** to see where and when the recording was made. The **sun/moon** at the right end of the top bar
  switches between light and dark colours at any time, also in the middle of a round.
- **Results:** **This round** (overview, per species, confusions) and **Overall** (top 3, analysis, species trend, daily stats).
  Under **Confusions** you can play both species of a mix-up again and add notes on how to tell them apart.
  **Repeat round** starts again with the same species and settings but new recordings, **Change species** opens the
  quiz settings. To hear exactly the same recordings again, enter the seed of the round there.
- **Gear icon:** language and theme, recording quality and length, spectrogram size, your own species lists,
  species notes, and resetting results.
- **Species notes:** write down features of a sound or a mnemonic to link it to the species. Notes are off in the quiz
  by default; switch them on under **gear icon** → **Species notes**. The **light bulb** then shows your note for the
  species you hear, and after answering, the **pen** lets you write or change it. A few notes come with the quiz; your
  own win over them.
- **Your data stays on updates:** your own lists, notes, results and settings are saved on your computer, separately
  from the program (folders: see “Start fresh” under [Troubleshooting](#troubleshooting)). When you run the quiz from
  source, they are in `data/user/`: `git pull` leaves that folder alone; if you download the project again, copy it over.

---

## Run from source

For developers, or if there is no file for your system. Needs Python 3.10–3.14 (3.12 recommended).

```bash
git clone https://github.com/JuliePi/EcoSoundQuiz.git
cd EcoSoundQuiz
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt   # Windows: .venv\Scripts\python
.venv/bin/python main.py
```

On Linux, also install `python3-venv` and the sound packages from [Download and start](#download-and-start).
On Windows, `Einrichten.bat` (set up) and `EcoSoundQuiz_starten.bat` (start) do the same with a double-click;
on Linux, `einrichten.sh` and `starten.sh`.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| Windows: the `.exe` is blocked with no “Run anyway” | **Smart App Control** is on and blocks all unsigned programs. Use [Run from source](#run-from-source) instead. |
| Your virus scanner blocks the program | Allow it in the scanner, or use [Run from source](#run-from-source). |
| macOS: the app “cannot be opened” | **System Settings** → **Privacy & Security** → **Open Anyway**. Check that the file matches your chip (Apple menu → About This Mac). |
| Linux: `error while loading shared libraries: libmpv.so…` | The sound packages are missing, or you have the file for the other Ubuntu version. |
| Linux: `Permission denied` | Run `chmod +x EcoSoundQuiz` once. |
| No recordings / xeno-canto error | Check the API key and your internet connection. xeno-canto is sometimes overloaded; try again in a moment. |
| The quiz is slow / recordings take long to load | Every recording is downloaded live, and some are several minutes long. Under **gear icon** → **Maximum recording length**, choose **Up to 15 seconds** or **Up to 30 seconds**. Switching off **Show spectrogram** in the quiz settings can help too. xeno-canto is sometimes overloaded; then it helps to wait a moment. |
| No sound | Check your audio output device. Windows “N” editions: install the “Media Feature Pack” under Optional features. |
| Errors while loading animal pictures | Wikipedia slows down too many requests. Wait a moment; loaded pictures are kept. |
| Start fresh | Delete the data folder: `%LOCALAPPDATA%\EcoSoundQuiz` (Windows), `~/EcoSoundQuiz` (macOS/Linux), or `data/user/` and `cache/` when run from source. |

**Requirements:** Windows 10/11, macOS or Linux (tested on Ubuntu 22.04/24.04), an internet connection while you play
and a free xeno-canto API key. Running from source also needs Python 3.10–3.14 and the packages in `requirements.txt`.

---

## Credits

A fun project by Julie Pieper & Lukas Griem.

Recordings: [xeno-canto.org](https://xeno-canto.org) (licence per recording, see © in the quiz).
Animal pictures: Wikipedia/Wikimedia Commons (author and licence per picture, see ©) Pixabay (author and licence per picture, see ©) and Lukas Griem.

Spectrogram in the quiz screenshots: Common Blackbird, recorded by steve, [XC815302](https://xeno-canto.org/815302), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

## License

The code and the bundled images are licensed under the [GNU General Public License v3.0](LICENSE).
Recordings and Wikipedia images are not part of this repository; they are loaded at runtime and keep their own licenses (shown via © in the quiz).
The only exception is the spectrogram in the quiz screenshots, which is licensed under CC BY-SA 4.0 (see [Credits](#credits)).
