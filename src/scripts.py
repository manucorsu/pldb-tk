import subprocess
import sys


def check():
    """Runs basedpyright, ruff check, and ruff format sequence."""
    commands = [
        ["basedpyright"],
        ["ruff", "check", "--fix", "--show-fixes"],
        ["ruff", "format", "."],
    ]

    for cmd in commands:
        pretty_cmd = " ".join(cmd)
        print(f"Running `{pretty_cmd}`...")
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            print(f"❌ `{pretty_cmd}` failed with exit code {result.returncode}")
            sys.exit(result.returncode)
        print()

    print("✅ All checks passed.")
