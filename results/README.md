# Results

Generated outputs: figures, tables, fitted models, reports, logs of analysis runs. Like
`data/`, everything here except this README is **ignored by git**, because every result
must be reproducible from code and data.

Suggested structure:

```text
results/
├── figures/     plots (prefer vector formats such as .svg or .pdf for publication)
├── tables/      summary tables (.csv, .parquet, .tex)
└── runs/        one folder per run, named by date or config, e.g. 2026-12-16_baseline/
```

To keep a specific figure or table (for a paper or report), copy it to wherever that document
lives, or remove its ignore rule deliberately. Don't commit large outputs by default.
