# Notebooks

Exploration, quick plots, and narrative analysis. Notebooks are where ideas start; code that
proves useful moves into `src/template_project/`, where it is typed, tested and reusable.

## Conventions

- **Name with an order number and a topic:** `01-initial-exploration.ipynb`,
  `02-fit-stiffness-model.ipynb`. Add your initials (`02-kw-...`) if several people contribute.
- **Import, don't copy.** `from template_project.example import moving_average`. Keep
  `%load_ext autoreload` / `%autoreload 2` at the top so edits in `src/` apply without a kernel
  restart.
- **Read from `data/`, write to `results/`.** Never save outputs next to the notebook.
- **Outputs are stripped on commit** by the `nbstripout` hook, so commits contain only code and
  Markdown. Re-run a notebook to reproduce its outputs.
- Ruff lints and formats notebooks along with the rest of the code.

## Running

- **VS Code:** open the notebook and select the `.venv` kernel (`ipykernel` is installed by
  `uv sync`).
- **JupyterLab:** `just lab`, which installs it on demand without adding it to the project.
