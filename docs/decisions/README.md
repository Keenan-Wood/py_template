# Decision records

Short notes that capture *why* a significant technical decision was made: which library,
which data format, which algorithm, which trade-off. Code shows what was chosen; these records
keep the reasoning and the rejected alternatives, so nobody has to reconstruct them later.

Write one when a decision is hard to reverse, affects several parts of the project, or a future
reader would ask "why didn't they just...?". Keep each one under a page.

## How to add one

Copy the template below into `NNNN-short-title.md`, using the next number, and fill it in.
Records are never deleted. If a decision changes, write a new record and set the old one's
status to *Superseded by NNNN*.

```markdown
# NNNN: Title in the imperative ("Store intermediate results as Parquet")

- Status: Proposed | Accepted | Superseded by NNNN
- Date: YYYY-MM-DD

## Context
What problem or constraint forces a decision? What matters most?

## Decision
What we will do.

## Alternatives considered
Each option, and why it lost.

## Consequences
What gets easier, what gets harder, and what we must now watch out for.
```

## Records

- [0001: Use uv, Ruff, Pyright and pytest as the project toolchain](0001-python-toolchain.md)
