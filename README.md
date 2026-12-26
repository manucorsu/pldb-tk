<img src="./src/pldb/assets/pldb-logo.png" alt="logo" width="100" height="100">

# pldb

It's a bad Python Tkinter app I made for getting stats about the music in your library.

<img src="./readme-screenshot.png" alt="app screenshot showing a pygal-maps-world-neo graph of artists countries by song count in the intersection between playlists ⚡ ∩ ☕">

The user inputs data about their music manually, it's stored on a local SQLite database (managed via SQLAlchemy ORM). The stats can be displayed as either tables (Tk treeviews) or pygal / pygal-maps-world-neo charts.

The app requires zero internet access apart from loading the pygal.js styles if the user chooses to view the interactive graphs.

It has both Spanish and English language support, with the ability to easily add more by adding JSON language files to [`languages`](./languages)

Tested on various Linux system configurations:
- Linux Mint (Cinnamon / X)
- CachyOS (KDE Plasma / Wayland)
- Fedora Workstation (GNOME / Wayland)
- Debian (Xfce / X)

...as well as Windows 11.

## Installation
1. Have a Python 3.15 version **with proper Tk support** installed.
  - **`uv`'s managed Python 3.15 is not suitable** as it has many isues with tkinter (font rendering mostly)
2. Clone the repository. Create and activate a venv using that Python 3.15 version
  - e.g. in bash `python3.15 -m venv .venv&&source .venv/bin/activate`
  - On Windows, the venv is activated with `call .venv\bin\activate` with cmd or `.\venv\Scripts\Activate.ps1` with PowerShell
3. Install the required dependencies: `pip install .`
  - if you want to edit the project: `pip install -e ".[dev]"`
4. Test if it works: run `pldb` in the venv

I should probably get to packaging it properly and releasing binaries soon

## Usage
- Create artists, albums and playlists, maybe some custom tags as well. Then add songs to the albums, selecting which playlists you want them in
  - This (+ it's ugly design and some things in the code) is why I called it a bad app: You need to load everything manually. There is currently no way to import data from streaming services or a local music library.
- You can then get detailed stats about the songs in your playlists. Playlists can have duplicate songs, but in this context they will be treated as sets (so duplicates are ignored). I did it for all 639 songs in my library; it took a while but I like looking at the results.
- **Back up your database frequently** if you plan on using this app seriously. It should be located in `~/.local/share/pldb/pl.db` on Linux or `%LOCALAPPDATA%\manucorsu\pl.db` on Windows

## License
Licensed under the [MIT License](./src/pldb/assets/licenses/LICENSE). It bundles country/territory flags from [lipis/flag-icons](https://github.com/lipis/flag-icons); that project is (c) 2013 Panayiotis Lipiridis and also MIT-licensed. For its license text, as well as those of this project's other dependencies, see [THIRDPARTYLICENSES](./src/pldb/assets/licenses/THIRDPARTYLICENSES)
