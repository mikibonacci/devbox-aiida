#!/usr/bin/env bash

# This file is sourced by devbox with POSIX sh (dash on Debian/Ubuntu) and by users from
# bash/zsh: keep it POSIX-compatible (no ${BASH_SOURCE[0]}, [[ ]] or `source`).
#
# Repository root. Inside devbox, DEVBOX_PROJECT_ROOT is set. Otherwise it is computed from the
# location of this file: sourcing the hook from any folder is harmless
# (${BASH_SOURCE} is element 0 in bash; $0 of a sourced file in zsh).
if [ -n "${DEVBOX_PROJECT_ROOT:-}" ]; then
    _aiida_devbox_root="$DEVBOX_PROJECT_ROOT"
else
    _aiida_devbox_src="${BASH_SOURCE:-$0}"
    _aiida_devbox_root="$(cd "$(dirname "$_aiida_devbox_src")/.." 2>/dev/null && pwd)"
    unset _aiida_devbox_src
fi
if [ ! -f "$_aiida_devbox_root/scripts/init_hook.sh" ]; then
    # last resort: devbox runs scripts from the project root
    if [ -f "$PWD/scripts/init_hook.sh" ]; then
        _aiida_devbox_root="$PWD"
    else
        echo "Error: cannot locate the devbox_aiida repository root (got '$_aiida_devbox_root')." >&2
        unset _aiida_devbox_root
        return 1 2>/dev/null || exit 1
    fi
fi

export VENV_DIR="$_aiida_devbox_root/.venv"

if [ ! -d "$VENV_DIR" ]; then
    echo 'Creating virtual environment...' && python -m venv "$VENV_DIR"
fi

if [ ! -d "$_aiida_devbox_root/aiida" ]; then
    echo 'Creating AiiDA configuration folder...' && mkdir "$_aiida_devbox_root/aiida"
fi

if [ ! -d "$_aiida_devbox_root/work" ]; then
    echo 'Creating work folder...' && mkdir "$_aiida_devbox_root/work"
fi

# copy the computer/code templates to work/ once: edit the copy, not the templates
# (never overwritten, and not recreated if you delete a folder inside it)
if [ -d "$_aiida_devbox_root/aiida_configurations" ] && [ ! -d "$_aiida_devbox_root/work/aiida_configurations" ]; then
    echo 'Copying the computer/code templates to work/aiida_configurations (edit this copy)...' \
        && cp -R "$_aiida_devbox_root/aiida_configurations" "$_aiida_devbox_root/work/aiida_configurations" \
        && find "$_aiida_devbox_root/work/aiida_configurations" -name .DS_Store -delete
fi

# initialise the PostgreSQL data directory once (only inside devbox, where initdb exists)
if command -v initdb >/dev/null 2>&1 && [ -n "${PGDATA:-}" ] && [ ! -s "$PGDATA/PG_VERSION" ]; then
    echo 'Initialising the PostgreSQL data directory...' && initdb >/dev/null
fi

. "$VENV_DIR/bin/activate" && echo "Virtual environment activated: $VENV_DIR"

# Make this virtual environment default AIIDA_PATH to the aiida/ folder of the repository,
# whoever starts its Python: notebook kernels started by VS Code do not inherit the AIIDA_PATH
# of a terminal. An AIIDA_PATH exported by you still wins (setdefault). Created once.
_aiida_devbox_site="$("$VENV_DIR/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])' 2>/dev/null)"
if [ -n "$_aiida_devbox_site" ] && [ -d "$_aiida_devbox_site" ] && [ ! -f "$_aiida_devbox_site/aiida_devbox_path.pth" ]; then
    echo 'import os, sys; os.environ.setdefault("AIIDA_PATH", os.path.join(os.path.dirname(sys.prefix), "aiida"))' > "$_aiida_devbox_site/aiida_devbox_path.pth" \
        && echo "Created $_aiida_devbox_site/aiida_devbox_path.pth: this virtual environment now defaults AIIDA_PATH to the aiida/ folder of the repository."
fi
unset _aiida_devbox_site

# setting verdi completion for bash or zsh, and AiiDA path (only in interactive shells)
case $- in
*i*)
    if [ -n "${ZSH_VERSION:-}" ]; then
        # zsh: needs the completion system (compinit), which most zsh setups already load
        if whence compdef >/dev/null 2>&1; then
            eval "$(_VERDI_COMPLETE=zsh_source verdi)"
        fi
    elif [ -n "${BASH_VERSION:-}" ]; then
        eval "$(_VERDI_COMPLETE=bash_source verdi | sed 's/ -o nosort//')"
    fi
    ;;
esac
export AIIDA_PATH="$_aiida_devbox_root/aiida"

echo "Your AiiDA configuration directory is here: $AIIDA_PATH"
echo "A work directory is here: $_aiida_devbox_root/work"

echo "To start the PostgreSQL and Rabbitmq servers, run: 'devbox services up -b'"
echo "To create an AiiDA profile, run: 'devbox run create-aiida-profile'"

echo "Scripts available in this devbox:"
echo "  - devbox run install-requirements: Install the required Python packages for AiiDA development"
echo "  - devbox run create-aiida-profile: Create an AiiDA profile"
echo "  - devbox run install-pseudos: Install pseudos in AiiDA"
echo "  - python scripts/setup_aiida_resources.py corvina: installs corvina computer and codes in AiiDA, from work/aiida_configurations/corvina (run it without arguments to list them)"

echo "The PostgreSQL data directory is initialised automatically the first time you run a devbox command."

unset _aiida_devbox_root
