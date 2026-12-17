# Scripts

Entry-point scripts: data downloads, preprocessing pipelines, batch runs, figure generation.
Scripts are thin. They parse arguments, call functions from the package, and handle I/O. The
reusable logic lives in `src/template_project/`, where it is typed and tested.

```sh
uv run scripts/make_figures.py --input data/processed/results.parquet
```

`uv run` executes the script in the project environment, with the package importable.

## Standalone scripts with their own dependencies

A one-off script that needs a library the project doesn't can declare it inline
([PEP 723](https://peps.python.org/pep-0723/)), and uv builds a throwaway environment for it:

```sh
uv add --script scripts/scrape_reference_data.py requests
uv run scripts/scrape_reference_data.py
```

Ruff lints scripts and Pyright type-checks them (standard mode), the same as the rest of the
project.
