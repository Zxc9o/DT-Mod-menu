# DT Mod Loader — by Zxc9o

**An installer for Dirt Town mods.** Drop in the zips you downloaded, and DT Mod Loader puts every mod where the game reads it, checked and the right shape, the first time.

> **Installer only: changes no game code itself. Not the third-party Dirt Town Mod Loader.**

## What it does
- **Drag and drop** zips or folders onto the window, **click the drop area** to pick zips from a folder, or drop them into the **Inbox** folder (button at the top). It waits for a download to finish before picking it up.
- **Sorts every mod for you:**
  - **Official mods** (machines, trailers, attachments, mod format 2) go into the game's own `mods` folder. They're multiplayer safe.
  - **Loader mods** (all current maps, and DLL tools) go into the `mods` folder beside `dirttown.exe`. These are only installed if you already have the third-party Dirt Town Mod Loader.
- **Fixes folder shapes:** a zip nested one folder too deep, or an official mod with subfolders.
- **Checks before installing,** in plain words: missing files, bad ids, id clashes with your other mods, a missing required mod, mods over the game's 256 MB limit, and loader mods made for another game version.
- **Lists what's installed** in two tabs, with **Turn off / Turn on**, **Uninstall** and **Open folder**.
- **Shows the game's verdict:** after you press RELOAD on the game's MODS page, each official mod shows *Loaded* or *Refused: reason*, read from the game's log.
- **Never deletes anything.** Replaced and uninstalled mods go to **Backups**, where you can restore them.

## Multiplayer-safe switch
Loader mods change the game's code. While the loader is on, you can't join players who don't have exactly the same mods.

If you have the third-party loader, a button at the top turns it **OFF** in one click: `version.dll` and `compat_ship.toml` are moved aside, not deleted. Then you can join anyone. Click again to turn it back **ON**. Close Dirt Town before switching.

## Install
1. Unzip `DT_Mod_Loader_v0.1.1.zip` anywhere, for example in Documents.
2. Run **DT Mod Loader.exe**. On first start it finds your Dirt Town folder. If you have more than one Steam profile, it asks which one to use.
3. Drop mods in. For vehicles and other official mods, press **RELOAD** on the game's MODS page, at the main menu. For loader mods and maps, restart Dirt Town: they only load when the game starts.

Windows only. If Windows SmartScreen warns about an unknown app, choose *More info → Run anyway* (the app isn't code-signed).

## Where things go
| What | Where |
|---|---|
| Official mods | `%APPDATA%\Dirt Town\<your id>\mods\<mod id>\` |
| Loader mods | `<Steam library>\steamapps\common\Dirt Town\mods\<name>\` |
| Inbox, backups, turned-off mods, settings | `%APPDATA%\DT Mod Loader\` |

## Not included
- It doesn't download the third-party loader. Get it from keemm4's page, then drop that zip in and press **Install loader**. Your old `version.dll` is backed up first.
- It doesn't manage Steam Workshop mods; Steam does that.
- It doesn't install `.7z` or `.rar` files yet. Unpack them first, then drop the folder in.

## Help and updates
Discord: https://discord.gg/Y2XetJCvpV
