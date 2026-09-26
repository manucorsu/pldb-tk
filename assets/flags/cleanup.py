"""
Removes every file that is not a .png file with a 2-letter country code as its name.
"""

from pathlib import Path


def _should_remove(p: Path) -> bool:
    return p.is_file() and p.suffix.lower() == ".png" and len(p.stem) != 2


for file in Path(
    input("flags directory path (for safety, prefer absolute path): ")
).iterdir():
    if _should_remove(file):
        file.unlink()
        print(f"Deleted: {file.name}")
