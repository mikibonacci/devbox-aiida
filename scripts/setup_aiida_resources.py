#!/usr/bin/env python
"""Setup an AiiDA computer and its codes from a configuration directory.

Usage:
    python scripts/setup_aiida_resources.py                  # list the computers
    python scripts/setup_aiida_resources.py <name> [--codes-only] [--computer-only]
    python scripts/setup_aiida_resources.py <path> [--codes-only] [--computer-only]

Examples:
    python scripts/setup_aiida_resources.py corvina
    python scripts/setup_aiida_resources.py aiida_configurations/corvina

A bare name (no "/") is looked up in work/aiida_configurations/, which is a copy of
the templates in aiida_configurations/ created by scripts/init_hook.sh. Edit that
copy before using it. Anything containing "/" is used as the path you give.

The configuration directory must contain:
  - exactly one file matching *-setup.yaml  (verdi computer setup)
  - exactly one file matching *-config.yaml (verdi computer configure)
  - a codes/ subdirectory with *.yaml files  (verdi code create)

What already exists is skipped. A computer that exists but is not configured (for
example after an interrupted run) is configured. For ssh transports, a warning is
printed if the host has no "Host" entry in ~/.ssh/config.
"""

import argparse
import filecmp
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "aiida_configurations"
WORK_DIR = ROOT / "work" / "aiida_configurations"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def run(cmd: list[str], check: bool = True, quiet: bool = False) -> subprocess.CompletedProcess:
    """Run a shell command, printing it first.

    With quiet, the output is captured (returned in result.stdout/stderr, not printed): use it
    for queries whose output is parsed. Otherwise the command inherits the terminal, so its
    output is shown live and it can prompt you for missing inputs (verdi asks interactively).
    """
    print(f"  $ {' '.join(cmd)}", flush=True)
    if quiet:
        result = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    else:
        sys.stdout.flush()
        result = subprocess.run(cmd)
    if check and result.returncode != 0:
        sys.exit(f"Command failed (exit {result.returncode})")
    return result


def computer_exists(label: str) -> bool:
    result = run(["verdi", "computer", "show", label], check=False, quiet=True)
    return result.returncode == 0


def computer_configured(label: str) -> bool:
    """True if the computer is configured for the current user.

    'verdi computer list --raw' shows only the configured computers, one per line,
    prefixed by '* ' ('-a' would also show the unconfigured ones).
    """
    result = run(["verdi", "computer", "list", "--raw"], check=False, quiet=True)
    return any(line.strip().removeprefix("*").strip() == label for line in result.stdout.splitlines())


def code_exists(label: str, computer_label: str) -> bool:
    """Check if a code with this label@computer already exists."""
    result = run(["verdi", "code", "list", "--raw"], check=False, quiet=True)
    target = f"{label}@{computer_label}"
    return any(target in line for line in result.stdout.splitlines())


def load_yaml(path: Path) -> dict:
    with path.open() as f:
        return yaml.safe_load(f)


# ---------------------------------------------------------------------------
# Locate the configuration directory
# ---------------------------------------------------------------------------

def require_work_dir() -> None:
    if not WORK_DIR.is_dir():
        sys.exit(
            f"{WORK_DIR} not found.\n"
            "It is a copy of the templates, created by scripts/init_hook.sh: run any devbox command "
            "or 'source scripts/init_hook.sh' from the repository root, or pass an explicit path."
        )


def available_computers() -> list[Path]:
    return sorted(p for p in WORK_DIR.iterdir() if p.is_dir() and any(p.glob("*-setup.yaml")))


def list_computers() -> None:
    """Show the computers in work/aiida_configurations (no registration)."""
    require_work_dir()
    print(f"Computers in {WORK_DIR}:\n")
    for folder in available_computers():
        label = load_yaml(next(folder.glob("*-setup.yaml"))).get("label", "?")
        n_codes = len(list((folder / "codes").glob("*.yaml"))) if (folder / "codes").is_dir() else 0
        print(f"  {folder.name:<20} computer label: {label:<24} {n_codes} code file(s)")
    print("\nEdit the files of a folder, then register it with:")
    print("  python scripts/setup_aiida_resources.py <name>")


def resolve_config_dir(arg: str) -> Path:
    """A bare name is a folder of work/aiida_configurations; anything with a '/' is a path."""
    if "/" in arg:
        return Path(arg).resolve()
    require_work_dir()
    config_dir = WORK_DIR / arg
    if not config_dir.is_dir():
        names = ", ".join(p.name for p in available_computers()) or "none"
        sys.exit(f"No folder '{arg}' in {WORK_DIR}. Available: {names}")
    return config_dir


def same_tree(a: Path, b: Path) -> bool:
    """True if two directories have the same files with the same content."""
    ignore = filecmp.DEFAULT_IGNORES + [".DS_Store"]
    cmp = filecmp.dircmp(a, b, ignore=ignore)
    if cmp.left_only or cmp.right_only or cmp.funny_files:
        return False
    _, mismatch, errors = filecmp.cmpfiles(a, b, cmp.common_files, shallow=False)
    if mismatch or errors:
        return False
    return all(same_tree(a / d, b / d) for d in cmp.common_dirs)


def warn_if_template(config_dir: Path) -> None:
    template = TEMPLATES_DIR / config_dir.name
    if config_dir == template.resolve():
        print(
            f"WARNING: {config_dir} is the template itself, not your copy in {WORK_DIR}.\n"
            "         Use the copy (python scripts/setup_aiida_resources.py <name>) once you have edited it.\n"
        )
    elif template.is_dir() and same_tree(config_dir, template):
        print(
            f"WARNING: {config_dir} is identical to the template {template}.\n"
            "         Did you edit it? Check hostname, work_dir, the ssh host and the code paths.\n"
        )


# ---------------------------------------------------------------------------
# ssh configuration
# ---------------------------------------------------------------------------

SSH_TRANSPORTS = ("core.ssh", "core.ssh_async")


def warn_if_no_ssh_entry(transport: str | None, host: str | None) -> None:
    """Warn (never fail) if an ssh host has no 'Host' entry in ~/.ssh/config.

    The ssh transports use your ssh configuration (user name, key, jump hosts).
    Only simple 'Host' lines are read: 'Include' files are not followed, and a
    catch-all 'Host *' does not count as an entry for this host.
    """
    if transport not in SSH_TRANSPORTS or not host:
        return

    ssh_config = Path.home() / ".ssh" / "config"
    if not ssh_config.is_file():
        print(f"WARNING: {ssh_config} does not exist, so there is no 'Host {host}' entry for the {transport} transport.\n"
              "         Add one (user name, key...) before using the computer.\n")
        return

    patterns, has_include = [], False
    for line in ssh_config.read_text(errors="ignore").splitlines():
        line = line.split("#", 1)[0]
        match = re.match(r"^\s*Host(?:\s*=\s*|\s+)(.+?)\s*$", line, re.IGNORECASE)
        if match:
            patterns += [p.strip("\"'") for p in match.group(1).split()]
        elif re.match(r"^\s*Include\s", line, re.IGNORECASE):
            has_include = True

    if any(p != "*" and not p.startswith("!") and fnmatch.fnmatchcase(host, p) for p in patterns):
        return

    note = "\n         (Include lines are not followed: the entry may be in an included file.)" if has_include else ""
    print(f"WARNING: no 'Host {host}' entry in {ssh_config}. The {transport} transport uses your ssh configuration\n"
          f"         (user name, key, jump hosts): add an entry for {host} before using the computer.{note}\n")


# ---------------------------------------------------------------------------
# Setup computer
# ---------------------------------------------------------------------------

def setup_computer(config_dir: Path) -> str | None:
    """Run 'verdi computer setup' and 'verdi computer configure'.

    Returns the computer label, or None if skipped.
    """
    setup_files = sorted(config_dir.glob("*-setup.yaml"))
    config_files = sorted(config_dir.glob("*-config.yaml"))

    if not setup_files:
        print("[computer] No *-setup.yaml found – skipping computer setup.")
        return None
    if len(setup_files) > 1:
        sys.exit(f"[computer] Multiple *-setup.yaml files found: {setup_files}. Aborting.")

    setup_file = setup_files[0]
    setup_data = load_yaml(setup_file)
    label = setup_data.get("label")
    transport = setup_data.get("transport")

    if not label:
        sys.exit("[computer] 'label' field missing from setup yaml.")

    print(f"\n[computer] Processing computer: {label}")

    exists = computer_exists(label)
    if exists and computer_configured(label):
        print(f"[computer] '{label}' already exists – skipping setup.")
        return label

    # an interrupted earlier run leaves the computer set up but not configured: finish it
    if exists:
        print(f"[computer] '{label}' already exists but is not configured – configuring it.")

    config_file = config_files[0] if len(config_files) == 1 else None
    config_data = (load_yaml(config_file) or {}) if config_file else {}
    warn_if_no_ssh_entry(transport, config_data.get("host") or setup_data.get("hostname"))

    # --- setup ---
    if not exists:
        print("[computer] Running: verdi computer setup")
        run(["verdi", "computer", "setup", "--config", str(setup_file)])

    # --- configure ---
    if not config_files:
        print("[computer] No *-config.yaml found – skipping configure step.")
        return label

    if len(config_files) > 1:
        sys.exit(f"[computer] Multiple *-config.yaml files found: {config_files}. Aborting.")

    if not transport:
        sys.exit("[computer] 'transport' field missing from setup yaml – cannot configure.")

    print(f"[computer] Running: verdi computer configure {transport} {label}")
    run(["verdi", "computer", "configure", transport, label, "--config", str(config_file), "--non-interactive"])

    print(f"[computer] '{label}' set up and configured successfully.")
    return label


# ---------------------------------------------------------------------------
# Setup codes
# ---------------------------------------------------------------------------

def setup_codes(config_dir: Path, computer_label: str | None) -> None:
    codes_dir = config_dir / "codes"
    if not codes_dir.is_dir():
        print("[codes] No codes/ directory found – skipping code setup.")
        return

    code_files = sorted(codes_dir.glob("*.yaml"))
    if not code_files:
        print("[codes] No yaml files found in codes/ – nothing to do.")
        return

    print(f"\n[codes] Found {len(code_files)} code file(s) in {codes_dir}")

    for code_file in code_files:
        code_data = load_yaml(code_file)
        label = code_data.get("label")
        comp = code_data.get("computer") or computer_label

        if not label:
            print(f"[codes] WARNING: 'label' missing in {code_file.name} – skipping.")
            continue

        print(f"\n[codes] Processing code: {label}@{comp}")

        if comp and code_exists(label, comp):
            print(f"[codes] '{label}@{comp}' already exists – skipping.")
            continue

        run(["verdi", "code", "create", "core.code.installed",
             "--config", str(code_file), "--non-interactive"])
        print(f"[codes] '{label}' created successfully.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "config_dir",
        nargs="?",
        help="Name of a folder in work/aiida_configurations (e.g. corvina) or, if it contains a '/', "
        "a path (e.g. aiida_configurations/corvina). Without it, the computers are listed.",
    )
    parser.add_argument("--codes-only", action="store_true", help="Skip computer setup; only register codes.")
    parser.add_argument("--computer-only", action="store_true", help="Skip code registration; only set up the computer.")
    args = parser.parse_args()

    if args.config_dir is None:
        list_computers()
        return

    config_dir = resolve_config_dir(args.config_dir)
    if not config_dir.is_dir():
        sys.exit(f"Configuration directory not found: {config_dir}")

    warn_if_template(config_dir)

    computer_label = None

    if not args.codes_only:
        computer_label = setup_computer(config_dir)

    if not args.computer_only:
        # If codes-only, try to infer computer label from a code yaml
        if computer_label is None:
            code_files = list((config_dir / "codes").glob("*.yaml")) if (config_dir / "codes").is_dir() else []
            if code_files:
                computer_label = load_yaml(code_files[0]).get("computer")

        setup_codes(config_dir, computer_label)

    print("\nDone.")


if __name__ == "__main__":
    main()
