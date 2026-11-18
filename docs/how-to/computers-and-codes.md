# Set up computers and codes

A computer and its codes are described by YAML files, one folder per computer. The repository ships **templates**; you edit **your own copy** of them, and a script registers that copy in AiiDA.

## Templates and your copy

| Folder | Role | In git? |
| --- | --- | --- |
| `aiida_configurations/` | Templates: examples for `corvina`, `aries` and `leonardo` | yes |
| `work/aiida_configurations/` | **Your copy**: this is what you edit and register | no (`work/` is ignored by git) |

The copy is created **automatically**, once: the init hook copies `aiida_configurations/` to `work/aiida_configurations/` the first time you run any `devbox` command, or `source scripts/init_hook.sh`, and the folder does not exist yet. After that:

- your edits are never overwritten, and a folder you delete is not brought back;
- the copy is not versioned, so your computers, hostnames and paths stay out of git. Back it up yourself if it matters to you.

!!! warning "Edit the copy, not the templates"
    Change the files in `work/aiida_configurations/`. The templates are examples from the author's sites: they point at specific hostnames, scratch folders and module names, and they will not work on your machines as they are.

To see what changed in the templates after a `git pull`:

```bash
diff -r aiida_configurations work/aiida_configurations
```

To add the template files that are missing from your copy, without overwriting any file you edited:

```bash
cp -Rn aiida_configurations/. work/aiida_configurations/
```

This also brings back any template folder or file you had deleted from your copy, and it prints "not overwritten" and exits with status 1 for the files you edited: both are expected.

## Folder layout

```text
work/aiida_configurations/corvina/
├── corvina-direct-setup.yaml     # verdi computer setup --config
├── corvina-direct-config.yaml    # verdi computer configure --config
└── codes/
    ├── qe-7.5-gcc-spack@corvina-direct.yaml   # verdi code create --config
    ├── yambo-5.3.0-gcc@corvina-direct.yaml
    └── ...
```

| File | Required | Content |
| --- | --- | --- |
| `*-setup.yaml` (exactly one) | for the computer | description of the machine and its scheduler |
| `*-config.yaml` (exactly one) | for the computer | how AiiDA connects to it |
| `codes/*.yaml` | for the codes | one file per executable |

## What to change

### `*-setup.yaml`: the computer

| Key | What to put |
| --- | --- |
| `label` | The name of the computer in AiiDA. **Every code file refers to it** (`computer:`) |
| `hostname` | The machine to connect to |
| `scheduler` | `core.direct` (no queue) or `core.slurm` |
| `transport` | `core.ssh_async` for a remote machine |
| `work_dir` | Where AiiDA runs calculations on the machine. Keep the `{username}` placeholder: AiiDA replaces it with your remote username |
| `mpiprocs_per_machine` | MPI processes per node (`1` for a workstation without a queue, the cores per node on a cluster) |
| `mpirun_command` | Usually `mpirun -np {tot_num_mpiprocs}` |
| `prepend_text`, `append_text` | Lines added to every job script, for example `export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK` |
| `default_memory_per_machine` | A number (kB), or `null` |

### `*-config.yaml`: the connection

| Key | What to put |
| --- | --- |
| `host` | Must be the same host as in `hostname` and must match a `Host` entry of your `~/.ssh/config` (see below) |
| `backend` | `asyncssh` for `core.ssh_async` |
| `safe_interval` | Seconds between two connections: raise it if the machine complains about too many logins |
| `max_io_allowed`, `use_login_shell` | Usually unchanged |

### `codes/*.yaml`: the codes

| Key | What to put |
| --- | --- |
| `label` | The name of the code. A code is identified by `label@computer` |
| `computer` | **Must equal the `label` of the computer** in the setup file |
| `filepath_executable` | Absolute path of the executable on the machine |
| `default_calc_job_plugin` | The plugin that uses the code, for example `quantumespresso.pw` or `yambo.yambo` |
| `prepend_text` | Commands to run before the executable, typically `module load ...` |
| `description` | Free text |

By convention each file is called `<label>@<computer>.yaml`. The name is only for you: the script reads the `label` and `computer` keys inside the file.

!!! tip
    The easiest way to write these files is to configure one computer or code once by hand and export it: `verdi computer export setup LABEL file.yaml`, `verdi computer export config LABEL file.yaml`, `verdi code export LABEL file.yaml`. Put the results in a folder of `work/aiida_configurations/`.

## Register a computer and its codes

List the computers of your copy:

```bash
python scripts/setup_aiida_resources.py
```

```text
Computers in <repository>/work/aiida_configurations:

  corvina              computer label: corvina-direct           9 code file(s)
  leonardo             computer label: leonardo_ext_async       9 code file(s)
```

Without an argument the script only lists: nothing is registered. Then register one computer and all its codes, by the name of its folder:

```bash
python scripts/setup_aiida_resources.py corvina
```

The script:

1. skips the computer if one with the same `label` exists **and is configured**; otherwise runs `verdi computer setup` (only if the computer does not exist yet) and `verdi computer configure <transport> <label>`. A computer that exists but is not configured, for example after an interrupted run, is configured;
2. for an ssh transport, warns if the host has no entry in your `~/.ssh/config` (see below);
3. for every file in `codes/`, skips the code if `label@computer` exists, otherwise runs `verdi code create core.code.installed`.

| Option | Effect |
| --- | --- |
| `--computer-only` | Set up the computer and skip the codes |
| `--codes-only` | Register the codes and skip the computer |

A bare name (`corvina`) is always looked up in `work/aiida_configurations/`, whatever your current directory. An argument containing a `/` is used as the path you give, for example `aiida_configurations/corvina` for the template itself.

If a folder is **identical to its template**, the script prints a warning before registering anything:

```text
WARNING: .../work/aiida_configurations/corvina is identical to the template .../aiida_configurations/corvina.
         Did you edit it? Check hostname, work_dir, the ssh host and the code paths.
```

It is a warning, not an error: the script carries on. Check the result with:

```bash
verdi computer list
verdi computer test corvina-direct
verdi code list
```

## Add a computer

Copy a folder that is close to what you need, rename it and its files, and edit them as described above:

```bash
cp -R work/aiida_configurations/corvina work/aiida_configurations/mycluster
cd work/aiida_configurations/mycluster
mv corvina-direct-setup.yaml mycluster-setup.yaml
mv corvina-direct-config.yaml mycluster-config.yaml
# edit the three kinds of file: label, hostname, host, work_dir, code paths, ...
cd -
python scripts/setup_aiida_resources.py mycluster
```

## Remove or change a computer

- **Stop offering one:** delete its folder in `work/aiida_configurations/`. What is already registered stays in the database.
- **Change one that is already registered:** editing the YAML files changes nothing in the database, because the script skips labels that already exist. Change or delete the registered computer or code with `verdi` (see `verdi computer --help` and `verdi code --help`), then run the script again.

!!! warning
    A code is identified by `label@computer`. Creating the same code with `verdi code create` by hand registers a second, distinct node: use the script, or check `verdi code list | grep <computer>` first.

!!! note "If a run stops half way"
    Just run the script again. If it stopped after `verdi computer setup` but before `verdi computer configure`, the computer exists but is not configured: the script detects it (a configured computer is listed by `verdi computer list`, an unconfigured one only by `verdi computer list -a`), configures it, and then registers the codes that are missing.

## Set up by hand

!!! example "Without the script: the `verdi` commands, one by one"
    The script only runs these commands for you (and skips what already exists). From the folder of your copy:

    ```bash
    cd work/aiida_configurations/corvina
    ```

    1. Register the computer, then its connection settings. Use the `transport` written in the setup file (`core.ssh_async` here):

        ```bash
        verdi computer setup --config corvina-direct-setup.yaml
        verdi computer configure core.ssh_async corvina-direct --config corvina-direct-config.yaml
        ```

        The computer label (`corvina-direct`) is required: `verdi computer configure` does not read it from the YAML file.

    2. Register the codes, one command per file in `codes/`:

        ```bash
        verdi code create core.code.installed --config "codes/qe-7.5-gcc-spack@corvina-direct.yaml"
        verdi code create core.code.installed --config "codes/yambo-5.3.0-gcc@corvina-direct.yaml"
        ```

    3. Check the result:

        ```bash
        verdi computer list
        verdi computer test corvina-direct
        verdi code list
        ```

    If AiiDA asks for an optional value (for example the default memory per node), type `!` to skip it, or add `--non-interactive` to the commands to never be asked. Do each step **once**: by hand, nothing stops you from registering the same code twice (see the warning above).

## Quantum ESPRESSO from your `PATH`

For executables installed on this machine:

```bash
aiida-quantumespresso setup codes localhost pw.x projwfc.x dos.x wannier90.x
```

and check them with `verdi code list`.

## Remote computers: SSH configuration

The `core.ssh_async` transport reads your `~/.ssh/config`. Each remote host must be declared there with the same name as the `host` in the `*-config.yaml` file:

```text
Host login02-ext.leonardo.cineca.it
    User mbonacci
    IdentityFile none
    ForwardAgent yes
```

When it is about to set up or configure a computer with an ssh transport (`core.ssh` or `core.ssh_async`), the script checks that the `host` of the `*-config.yaml` file (or, if there is none, the `hostname` of the setup file) has a `Host` entry in `~/.ssh/config`, and prints a warning if not:

```text
WARNING: no 'Host corvina.fisica.unimo.it' entry in /home/you/.ssh/config. The core.ssh_async transport uses your ssh configuration
         (user name, key, jump hosts): add an entry for corvina.fisica.unimo.it before using the computer.
```

It is only a warning, and the check is simple: an entry such as `Host *.unimo.it` counts, a catch-all `Host *` does not, and files pulled in with `Include` are not followed (the warning says so when your file has an `Include` line).

## The `gw2wannier90` code on a remote machine

The `gw2wannier90` code is a Python script that must exist on the remote computer, in its own virtual environment:

- create a venv;
- clone the `aiida-yambo-wannier90` package;
- install the requirements (`numpy`, `scipy`).

For example on `aries`:

```bash
module load python/3.14.0-gcc-8.5.0-ddmg2af
python -m venv gw2wannier90-venv
source gw2wannier90-venv/bin/activate
pip install numpy scipy
git clone https://github.com/aiidaplugins/aiida-yambo-wannier90.git

# test:
python aiida-yambo-wannier90/utils/gw2wannier90.py
```

Expected output:

```text
usage: gw2wannier90.py [-h] [-o OUTPUT_SEEDNAME] [-e EXTENSIONS] [--no_sort] seedname
gw2wannier90.py: error: the following arguments are required: seedname
```
