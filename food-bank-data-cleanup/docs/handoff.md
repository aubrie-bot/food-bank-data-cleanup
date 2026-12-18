# Handoff: client list cleanup

Updated 2026-12-17. Read this first if you are taking over the list.

## Files

| File | Purpose |
|---|---|
| `data/raw/clients_raw.csv` | Original export. Never edit. |
| `data/clean/clients_clean.csv` | Current working list. |
| `data/clean/summary.json` | Numbers behind the dashboard. |
| `docs/index.html` | Interactive walkthrough and results, rebuilt by script. |
| `scripts/` | Everything needed to reproduce the above. |

## How to refresh

```bash
pip install -r requirements.txt
python scripts/clean_data.py       # raw -> clean + summary.json
python scripts/build_site.py       # raw + clean -> docs/index.html and docs/data/
```

## Rules the cleaning applies

- Phone: keep 10 digits, otherwise blank. 7-digit numbers are not usable.
- Dates: slash dates are read as US month/day/year.
- Household size: values outside 1 to 12 are treated as errors and blanked.
- Duplicates: matched on phone first, then on name when there is no phone. The record with the latest
  pickup wins and its blanks are filled from the others.
- Future dates are blanked. Test and empty rows are removed.

## Open items

1. 73 rows are flagged in `needs_review`. Start with the 39 that have no phone.
2. Rows noted "moved? confirm" have not been resolved.
3. 94 clients have had no pickup in over 180 days. Someone has to decide whether they are lapsed or stale.

## Known risks

- Two registrations of the same person with different name spellings and no phone will not be merged.
- If any slash dates were entered day/month/year, they will be misread.
- The 547 people-served figure is an estimate.

## Do not

- Do not edit the clean file by hand and then re-run the scripts. The edits will be overwritten.
  Fix the source or the rule instead.
- Do not treat "inactive" as "left the program" until someone has tried to contact the client.

## Longer term

Replace the free-text spreadsheet with a form that validates phone, ZIP and household size at entry.
That removes most of the cleaning work.
