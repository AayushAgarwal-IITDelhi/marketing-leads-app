import json
import os
import sys
from pathlib import Path

import subprocess
import yaml


def load_config(path="config.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)


def check_checkpoint(contacts_path="data/contacts.json"):
    if not os.path.exists(contacts_path):
        return 0
    try:
        with open(contacts_path) as f:
            data = json.load(f)
        return len(data)
    except (json.JSONDecodeError, ValueError):
        return 0


def run_script(script_name):
    proc = subprocess.Popen(
        [sys.executable, script_name],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    for line in proc.stdout:
        print(line, end="", flush=True)
    proc.wait()
    return proc.returncode


def main():
    n = check_checkpoint()
    if n > 0:
        print(f"Existing checkpoint found ({n} companies already scraped).")
        print("To start fresh: delete data/contacts.json and re-run.")
    else:
        print("Starting fresh run.")

    print()
    print("━━━ Step 1/2: Generating company list ━━━")
    code = run_script("company_generator.py")
    if code != 0:
        print(f"✗ company_generator.py failed with exit code {code}.")
        sys.exit(1)

    print()
    print("━━━ Step 2/2: Finding contacts ━━━")
    code = run_script("contact_finder.py")
    if code != 0:
        print(f"✗ contact_finder.py failed with exit code {code}.")
        sys.exit(1)

    print()
    print("━━━ Done ━━━")
    cfg = load_config()
    output_path = Path(cfg["output_path"]).expanduser().resolve()
    print(f"contacts.xlsx → {output_path}")


if __name__ == "__main__":
    main()
