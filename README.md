# nautilus-notas

Sticky notes ("post-its") on files and folders in GNOME Files (Nautilus).

*[Leia em português](README.pt-BR.md)*

Write a short note on any file or folder, such as "outdated, needs updating" or "waiting for the signed version", and see it right there in the file manager.

![A folder in list view: a note banner at the top and colored notes under the file names](screenshots/folder-en.png)

![The note window, with the text box and the six colors](screenshots/note-en.png)

## What it does

- **Notes on items:** right-click a file or folder and choose **Add note…**. The text appears under the item's name, in both the icon grid and the list view.
- **Notes on the open folder:** right-click an empty area and choose **Add note to folder…**. The note appears as a banner at the top of the folder.
- **Six colors:** yellow, orange, pink, purple, blue and green.
- **All notes:** a window listing every note in your Home folder and on connected external drives, with a color filter and a search box. Clicking a note opens its folder with the file selected.
- **"Note" column:** available in list view, so you can sort by note.
- **Keyboard:** Enter saves, Shift+Enter adds a line break, Esc cancels.
- **Language:** Portuguese when the system language is Portuguese, English otherwise.

## Requirements

- GNOME Files (Nautilus) with **nautilus-python**:
  - Debian/Ubuntu: `sudo apt install python3-nautilus`
  - Fedora: `sudo dnf install nautilus-python`
  - Arch: `sudo pacman -S python-nautilus`
- GTK 4.12 and libadwaita 1.5 or newer (GNOME 46 or newer).

**Tested on one setup only:** Ubuntu 26.10 with Nautilus 51, nautilus-python 4.1, GTK 4.24 and libadwaita 1.10. It has not been tried on any other version or distribution.

## Install

```sh
git clone https://github.com/gustavo-da-ursal/nautilus-notas.git
cd nautilus-notas
sh install.sh
nautilus -q
```

`install.sh` copies files into your own user folder and does not need root. `nautilus -q` closes Files so that it loads the extension the next time it opens.

To install by hand, copy `notas.py` to `~/.local/share/nautilus-python/extensions/` and the files in `icons/` to `~/.local/share/icons/hicolor/scalable/emblems/`.

## Uninstall

```sh
sh uninstall.sh
nautilus -q
```

Your notes stay stored on the files and show up again if you reinstall.

## How notes are stored

There is no database. Each note lives on the file or folder itself, in the extended attribute `user.xdg.comment` (the freedesktop.org shared attribute for comments). The color goes in `user.nautilus-notas.cor`. On disks that do not accept extended attributes, the note goes to GVfs metadata instead.

What follows from that:

- **The file is not changed.** Its content and modification date stay the same.
- **Renaming and moving keep the note,** as long as the item stays on the same disk.
- **Copies usually lose the note.** A plain `cp`, a zip file, an upload to cloud storage or an e-mail attachment do not carry extended attributes. Copy and paste inside Files was not tested.
- **Size limit:** about 3,000 characters per note.

## Known limits

- **The banner and the text under names depend on Nautilus internals.** Nautilus has no public way for an extension to draw there, so the extension finds the right widgets by their internal names. A future Nautilus version may rename them, and those two parts would stop showing until the extension is updated. The menu entries and the column use the public extension API.
- **"All notes" looks in Home and external drives only** (`/media/<user>` and `/run/media/<user>`), and does not go into hidden folders.
- **The regular Files search does not see notes.** Use the search box in "All notes".

## Credits

The idea, the requirements and the testing are by Gustavo ([gustavo-da-ursal](https://github.com/gustavo-da-ursal)). All the code was written by Claude, Anthropic's AI model, over a conversation with him. Putting the package together and publishing it on GitHub was also Claude's work: Gustavo does not know his way around GitHub, but he followed and supervised all of it.

No person has reviewed the code line by line. It is one Python file of about 600 lines; please read it before trusting it with anything important.

## License

[GPL-3.0-or-later](LICENSE).
