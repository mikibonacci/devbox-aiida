# Plan: what is still missing

Status: **everything agreed so far is implemented and tested; nothing is pending on my side.** This file lists only the steps that are yours. Everything is uncommitted.

## Yours (I cannot do these)

- **Restart the kernel of any notebook that was open** before `aiida_devbox_path.pth` was created in `.venv`: Python reads it only at startup. After that, `structure.ipynb` finds the profile without changes (tested with a minimal notebook: a kernel started with `AIIDA_PATH` unset loaded `presto-1`).
- **Decide about the stray last line of `README.md`.** Your shell's history expansion (`!echo ...`) appended `# ESP32-GUI /Users/.../aiida` after the closing code fence. I have not touched it.
- **Delete the leftover test folder** `/Users/mbonacci/Documents/codes/AiiDA/zz_cr` (a throwaway devbox copy; nothing uses it). My cleanup was blocked by a safety check because it was the session's working directory: `rm -rf ~/Documents/codes/AiiDA/zz_cr`.
- **Commit** the changes: the docs, the workflow edit for `develop`, the init hook, the registration script, the README and `devbox.json`.
- **Create the `develop` branch** (only `main` exists on GitHub).
- **Repository settings:** Pages → Source: GitHub Actions; Environments → github-pages → Deployment branches: allow `develop`.
- **Push**, then check that the "Docs" run is green and that the site opens at `https://mikibonacci.github.io/devbox-aiida/`. If you want, I can read the run status with the GitHub CLI (it must be logged in).

## Known limits (documented, not planned)

- The GitHub Pages deployment itself has not been tested.
- The registration script never opened an ssh connection to a remote machine (`verdi computer test` on a remote host is yours to run).
- The `~/.ssh/config` check does not follow `Include` files, and a catch-all `Host *` does not count as an entry.
- Inside a `devbox run` script, the `devbox services up -b --env ...` override is not applied; use the `env` section of `devbox.json` for permanent port changes.
- `aiida_devbox_path.pth` makes the `.venv` Python default to this repository's profile. Anyone who wants that venv to use `~/.aiida` must export `AIIDA_PATH` explicitly.
