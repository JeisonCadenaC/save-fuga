<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="marca/horizontal-oscuro.svg">
    <img src="marca/horizontal-claro.svg" alt="Save Fuga" width="420">
  </picture>
</p>

<p align="center">The most direct way to move your GTA VI saves between <b>Vodka</b> and your <b>jailbroken PS5</b>, both ways.</p>

<p align="center">
  <a href="https://github.com/JeisonCadenaC/save-fuga/releases/latest"><b>Download for Windows</b></a> ·
  <a href="#how-to-use-it">How to use it</a> ·
  <a href="#credits">Credits</a> ·
  <a href="README.md">Español</a>
</p>

![The Save Fuga window, with the PC saves on the left and the PS5 saves on the right](docs/window-en.png)

Open the app, jailbreak the console and accept. No typing the console's IP, no opening anything on it, no decrypting files by hand.

## What it does

- **Finds your PS5 on the network** and recognises it even if its IP changes.
- **Waits for the jailbreak** and loads the module that reads the saves into the console by itself.
- **Moves any slot to any other slot.** Your PC slot 2 can go to PS5 slot 3, and the app remembers the pair.
- **Tells you which side is ahead** and suggests what to copy and where.
- **Backs up whatever it replaces**, reads back what it wrote and checks that it's identical. Backups restore with one button, on the PS5 too.
- **Refuses to write while the game is open**, on the PC or the PS5, and warns you if you're about to lose progress.
- **Has locks** for the slots you don't want touched.
- **Sends other `.elf` files** to the console, for example to update your autoloader.
- Available in **English and Spanish**.

### Using another emulator, an Xbox or a PS5 without a jailbreak?

Then you want [GTA 6 Save to Anything](https://github.com/Noamb15/gta6-save-to-anything) by Noamb15: it works with many more systems, and on Linux too. Save Fuga covers a single route, Vodka and a jailbroken PS5, and tries to make it as short as possible.

## How to use it

1. Download the `.zip` from the [latest release](https://github.com/JeisonCadenaC/save-fuga/releases/latest) and unzip the whole folder.
2. Open `Save Fuga.exe`. There's nothing to install.
3. The first time, press **Download** to get the two missing pieces (explained below).
4. Jailbreak the PS5 and choose your console when it shows up.
5. Close GTA VI on both sides, check what the app suggests and accept.

On the PS5 you can only write to slots that already exist: to use a new one, save to it once in the game first.

The app follows your Windows language. You can change it in **Settings**.

Windows may warn that the publisher is unknown, because the app isn't signed. If it asks about the firewall, allow private networks: that's how the console is found.

## What it downloads and from where

These pieces aren't part of Save Fuga and aren't included. The app gets a fixed version of each and **only uses it if its SHA-256 matches**.

| Piece | What for | Source |
|---|---|---|
| Save keys | GTA VI encrypts its saves. Four values are read from the file, which is never run. | [alfizari/GTA-6-Save-decrypt](https://github.com/alfizari/GTA-6-Save-decrypt) |
| PS5 module | Reads and writes the saves on the console. | [chewlord76/save-garage-jb-ps5](https://github.com/chewlord76/save-garage-jb-ps5) v1.68.6 |

Other than that, the app only talks to your PS5. It doesn't send your saves or any other data to the internet.

## Status

Tested on Windows 11 with Vodka Continued 1.1.3 and a PS5 Pro on firmware 14.42.

- **PS5 → PC:** tested with a real console.
- **PC → PS5:** a regular slot was tested on the console with the same engine. Writing from the window, autosave included, has only been tested with a simulated console.
- The game's list may show the old name and time for a save you just moved, until the game saves again.

Back up anything you don't want to lose. If something goes wrong, open an [issue](https://github.com/JeisonCadenaC/save-fuga/issues), and first remove from the log anything you don't want to publish.

## Disclaimer

Save Fuga is not affiliated with or endorsed by Rockstar Games, Take-Two Interactive, Sony Interactive Entertainment or Microsoft. Grand Theft Auto, PlayStation and Xbox are trademarks of their owners.

It doesn't include the game, any part of it, or any jailbreak. It's meant for moving your own story mode saves. Modifying a console may break its terms of use and cost you the warranty or access to its services. You use it at your own risk, with no warranty.

## From source

You need Windows and Python 3.13 or later.

```powershell
pip install -r requirements.txt
python programa/app.py
```

- `python empaquetar.py` builds the portable `.zip` in `dist`.
- `python programa/pruebas/idiomas.py` checks that no translation is missing.
- `python programa/pruebas/prueba.py <temp folder> <backups from a PS5>` tests everything else with a simulated PS5 and a copy of your Vodka saves, never the originals.

The code is written in Spanish. The English texts are in `programa/textos.py`.

## Credits

Made by **[JeisonCadenaC](https://github.com/JeisonCadenaC)**.

Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)

Save Fuga is a modified version of Save Garage and not the official one: NotHGM doesn't make, check or maintain it. It also uses [chewlord76](https://github.com/chewlord76/save-garage-jb-ps5)'s PS5 bridge and [Noamb15](https://github.com/Noamb15/gta6-save-to-anything)'s work on the save format. The full list is in [CREDITOS.md](CREDITOS.md) (in Spanish).

[GPL v3](LICENSE) licence with the additional terms in [NOTICE](NOTICE).

The mark joins two runes on a single stave: **Sowilo**, the S, and **Fehu**, the F, “wealth that moves”.
