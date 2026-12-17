# Food Bank Client List Cleanup

A small end-to-end data project for a fictional nonprofit: take a messy client list and turn it into
something a program director can act on.

**Live dashboard:** enable GitHub Pages (Settings > Pages > `main` branch, `/docs` folder) and it is served from `docs/index.html`.

> All data is synthetic and randomly generated. No real people or organizations are represented.

## The scenario

Evergreen Community Food Bank (fictional) has a client list that volunteers have kept by hand for years.
The export has 167 rows with the usual problems:

- Names in mixed case, with `Last, First` ordering and stray spaces
- Phone numbers in six formats, some missing or incomplete
- Dates in five formats, some in the future
- Household sizes like `four`, `4 ppl`, `0` and `25`
- Service types and languages spelled three or four different ways
- Duplicate registrations, test accounts and empty rows

## What this repo does

| Step | Output |
|---|---|
| 1. Generate messy data | [`data/raw/clients_raw.csv`](data/raw/clients_raw.csv) |
| 2. Clean it, with an audit log | [`data/clean/clients_clean.csv`](data/clean/clients_clean.csv) |
| 3. Summarize findings | [`docs/summary.md`](docs/summary.md) |
| 4. Write the note to the director | [`docs/cover_letter.md`](docs/cover_letter.md) |
| 5. Build a dashboard | [`docs/index.html`](docs/index.html) |
| 6. Write the handoff | [`docs/handoff.md`](docs/handoff.md) |

## Key results

- 167 raw rows became **150 clients** (14 duplicates merged, 3 test or empty rows removed).
- Only **24%** of clients picked up in the last 90 days; **63%** have been inactive for 180+ days or have no record.
- **26%** have no usable phone number, so the current process cannot reach them.
- 49% of rows carry at least one flag for manual follow-up.

## Design principles

1. **Never invent data.** If a value cannot be parsed with confidence it is blanked and flagged.
2. **Every change is logged**, so the cleaning can be audited and the rules argued with.
3. **The raw file is never modified.** The pipeline is reproducible from it.
4. **Write for the reader.** The summary and cover note lead with the decision the director has to make.

## Run it

```bash
pip install -r requirements.txt
python scripts/generate_raw_data.py   # optional: regenerate the synthetic input (seeded)
python scripts/clean_data.py
python scripts/build_dashboard.py
```

Or `make all`.

## Repo layout

```
data/raw/        original synthetic export (never edited)
data/clean/      cleaned list and summary.json
scripts/         generator, cleaner, dashboard builder + template
docs/            summary, cover note, handoff, dashboard (index.html)
```

## Limitations

- Slash-formatted dates are assumed to be US month/day/year.
- Duplicate detection uses phone, then exact normalized name. Fuzzy name matching is not implemented.
- The people-served total uses a median fill for unknown household sizes and is an estimate.

## License

MIT. See [LICENSE](LICENSE).
