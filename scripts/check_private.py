"""Stops a commit that contains your contact details or an API key.

Git hooks call it with the names of the staged files. The contact details to look for are read from
data/master_cv.yaml, which never leaves your computer. In a fresh clone without that file it still
looks for API keys.
"""

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
MASTER_CV = ROOT / "data" / "master_cv.yaml"

# Anthropic and freehire keys
API_KEY = re.compile(r"sk-ant-[\w-]{20,}|fhk_\w{8,}")


def private_strings(path: Path) -> list[str]:
    if not path.exists():
        return []
    basics = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("basics") or {}
    values = [str(basics.get(key) or "") for key in ("phone", "email", "address")]
    return [v for v in values if len(v) >= 6]


def contains(text: str, secret: str) -> bool:
    digits = re.sub(r"\D", "", secret)
    if len(digits) >= 8:  # a phone number, however its spaces are written
        return digits[-10:] in re.sub(r"\D", "", text)
    return secret.casefold() in text.casefold()


def main(names: list[str], master_cv: Path = MASTER_CV) -> int:
    secrets = private_strings(master_cv)
    bad = []
    for name in names:
        try:
            text = Path(name).read_text(encoding="utf-8")
        except UnicodeDecodeError, OSError:
            continue  # pictures and deleted files
        if API_KEY.search(text):
            bad.append(f"{name}: contains an API key")
        if any(contains(text, secret) for secret in secrets):
            bad.append(f"{name}: contains a contact detail from your master CV")
    print("\n".join(bad), end="\n" if bad else "")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
