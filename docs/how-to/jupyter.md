# Use Jupyter notebooks

Jupyter is part of `requirements.txt`, so it lives in `.venv`. Any notebook whose kernel is the Python of `.venv` finds the profile automatically, however it is started: from a terminal, from the browser, or from the notebook editor of VS Code.

```bash
source scripts/init_hook.sh
cd work
jupyter notebook
```

In the notebook, the default profile is found by `load_profile()`:

```python
from aiida import load_profile
load_profile()
```

The services must be running (`devbox services up -b`).

## How the notebook finds the profile

AiiDA looks for its configuration in the folder given by the `AIIDA_PATH` environment variable, and **silently falls back to `~/.aiida`** when it is not set. A kernel only has `AIIDA_PATH` if the process that started it had it, and that is not always the case. In particular, when you open an `.ipynb` file in the notebook editor of VS Code, the kernel is started by VS Code itself, with the environment VS Code had when it was launched. The `AIIDA_PATH` of an integrated terminal is not passed on, and selecting the `.venv` kernel only chooses the Python.

To make this independent of how a kernel is started, the init hook creates one small file in the virtual environment, the first time it runs:

```text
.venv/lib/python3.12/site-packages/aiida_devbox_path.pth
```

Python runs its single line at every start of the `.venv` interpreter. It sets `AIIDA_PATH` to the `aiida/` folder of this repository, **only if `AIIDA_PATH` is not already set**: a value you export yourself always wins. Only this virtual environment is affected; your other Python environments keep using `~/.aiida`.

Nothing to do for a fresh clone: the file is created by the first `devbox` command (or by `source scripts/init_hook.sh`), and created again if you rebuild `.venv`. A kernel that was already running when the file was created needs one **Restart Kernel**, because Python reads it at startup.

To check what a kernel sees:

```python
import os
print(os.environ.get("AIIDA_PATH"))
```

## Use the kernel from another Jupyter

If you start Jupyter from somewhere else (JupyterLab installed elsewhere), install the kernel of `.venv`:

```bash
python -m ipykernel install --user --name venv --display-name "venv"
```

and select it in the notebook. This kernel runs the Python of `.venv`, so it also gets `AIIDA_PATH` from the file above. A notebook that uses another environment can set it in its first cell, before loading the profile:

```python
import os
os.environ["AIIDA_PATH"] = "YOUR-AIIDA-PATH"  # find it with `echo $AIIDA_PATH` in your shell

from aiida import load_profile
load_profile()
```

!!! tip
    `work/` is not versioned. Keep your notebooks and scripts there.
