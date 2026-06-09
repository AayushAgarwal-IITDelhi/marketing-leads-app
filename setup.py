import subprocess
import sys
import os
import venv

VENV_DIR = "./venv"
PACKAGES = ["groq", "requests", "openpyxl", "pyyaml"]
DIRS = ["data", "output"]


def run(cmd, **kwargs):
    result = subprocess.run(cmd, **kwargs)
    if result.returncode != 0:
        print(f"ERROR: command failed: {' '.join(cmd)}")
        sys.exit(1)


def main():
    print("── Step 1/4: Creating virtual environment ──")
    venv.create(VENV_DIR, with_pip=True)
    print(f"  Created {VENV_DIR}/")

    pip = os.path.join(VENV_DIR, "bin", "pip") if os.name != "nt" else os.path.join(VENV_DIR, "Scripts", "pip.exe")

    print("── Step 2/4: Upgrading pip ──")
    run([pip, "install", "--upgrade", "pip"], check=False)
    print("  pip upgraded.")

    print("── Step 3/4: Installing packages ──")
    for pkg in PACKAGES:
        print(f"  Installing {pkg}...")
        run([pip, "install", pkg])
    print("  All packages installed.")

    print("── Step 4/4: Creating project directories ──")
    for d in DIRS:
        os.makedirs(d, exist_ok=True)
        print(f"  {d}/ ready.")

    print()
    print("Setup complete. Fill in config.yaml, then double-click START.command")


if __name__ == "__main__":
    main()
