import subprocess
import sys


def check():
    """Runs basedpyright, ruff check, and ruff format sequence."""
    commands = [
        ["basedpyright"],
        ["ruff", "check", "--fix", "--show-fixes"],
        ["ruff", "format"],
    ]

    for cmd in commands:
        print(f"Running {' '.join(cmd)}...")
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            print(f"❌ '{' '.join(cmd)}' failed with exit code {result.returncode}")
            sys.exit(result.returncode)
        print()

    print("✅ All checks passed.")
