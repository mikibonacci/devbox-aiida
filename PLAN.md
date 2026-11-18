# Plan: what is still missing

Status: **everything agreed so far is implemented and tested; nothing is pending on my side.** This file lists only the steps that are yours. Everything is uncommitted.

## Yours (I cannot do these)

- **Services are not running.** Nothing listened on ports 5432 and 5672 when I last checked, and the machine had been up 8 days: they most likely stopped at a reboot. Start them with `devbox services up -b`.
- **First devbox command after the `devbox.json` edit.** The only change is one script line (`create-aiida-profile` now runs `devbox services up -b 2>/dev/null || true`, as you asked). No package changed, but devbox re-reads the configuration on the next command, which can take some seconds.
- **Delete the leftover test folder** `/Users/mbonacci/Documents/codes/AiiDA/zz_cr` (a throwaway devbox copy; nothing uses it). My cleanup was blocked by a safety check because it was the session's working directory, so I left it: `rm -rf ~/Documents/codes/AiiDA/zz_cr`.
- **Commit** the changes: the docs, the workflow edit for `develop`, the init hook, the registration script, the README and `devbox.json`.
- **Create the `develop` branch** (only `main` exists on GitHub).
- **Repository settings:** Pages → Source: GitHub Actions; Environments → github-pages → Deployment branches: allow `develop`.
- **Push**, then check that the "Docs" run is green and that the site opens at `https://mikibonacci.github.io/devbox-aiida/`. If you want, I can read the run status with the GitHub CLI (it must be logged in).

## Known limits (documented, not planned)

- The GitHub Pages deployment itself has not been tested.
- The registration script was tested against a real AiiDA with local and ssh-transport computers, but it never opened an ssh connection to a remote machine (`verdi computer test` on a remote host is yours to run).
- The `~/.ssh/config` check is deliberately simple: it does not follow `Include` files (the warning says so when there is an `Include` line), and a catch-all `Host *` does not count as an entry.
- Inside a `devbox run` script, the `devbox services up -b --env ...` override is not applied; use the `env` section of `devbox.json` for permanent port changes.
