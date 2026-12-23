"""Fail if any installed package has a license outside our allowlist (B2 Legal rule 1).

Why a script instead of `pip-licenses --allow-only`: many packages report several license
strings ("MIT; MIT License") or an "A OR B" choice, which the built-in flag handles poorly.
"""

import json
import subprocess
import sys

# Normalised (lower-case) names for the permissive licenses we accept.
ALLOWED = {
    "mit", "mit license", "isc", "isc license",
    "bsd", "bsd license", "bsd-2-clause", "bsd-3-clause",
    "apache-2.0", "apache software license", "apache license 2.0",
    "psf-2.0", "python software foundation license", "python-2.0.1",
}  # fmt: skip

# Approved by the owner on 2026-12-23 (B2 Legal rule 1). Transitive, dev-time only, not shipped.
PENDING_APPROVAL = {
    "certifi": "MPL-2.0 (transitive dependency of detect-secrets via requests)",
    "pathspec": "MPL-2.0 (transitive dependency of mypy)",
}


def part_ok(part: str) -> bool:
    """A part like 'Apache-2.0 OR BSD-2-Clause' is fine if any alternative is allowed."""
    return any(alt.strip().lower() in ALLOWED for alt in part.split(" OR "))


def main() -> int:
    # Optional argument: the python of another environment to scan (e.g. TodoCorp's venv).
    target = ["--python", sys.argv[1]] if len(sys.argv) > 1 else []
    out = subprocess.run(
        [sys.executable, "-m", "piplicenses", "--format=json", *target],
        check=True, capture_output=True, text=True,
    ).stdout  # fmt: skip
    bad = []
    for pkg in json.loads(out):
        name, lic = pkg["Name"], pkg["License"]
        if name.lower() in PENDING_APPROVAL:
            print(f"NOTE  {name}: {lic} - exception approved by owner 2026-12-23")
        elif not all(part_ok(p) for p in lic.split(";")):
            bad.append(f"{name} {pkg['Version']}: {lic}")
    for line in bad:
        print(f"DISALLOWED  {line}")
    if not bad:
        print("License check OK.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
