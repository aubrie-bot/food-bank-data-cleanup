# Findings summary

Evergreen Community Food Bank (fictional), data as of 2026-12-17. All data is synthetic.

## Headline

After cleaning, there are **150 clients** representing roughly **547 household members**
(estimate: unknown household sizes are filled with the median of 3-4 for this total only).

Only **36 clients (24%)** picked up in the last 90 days. **94 (63%)** have not picked up in over 180
days or have no pickup on record. The list cannot distinguish "stopped coming" from "stale record",
so this needs outreach before it is treated as attrition.

## Who the clients are

| Dimension | Breakdown |
|---|---|
| Service type | Food box 77, Hot meal 40, Home delivery 33 |
| Active in last 90 days | Food box 23, Hot meal 10, Home delivery 3 |
| Primary language | Mandarin 45, Spanish 38, Cantonese 23, English 19, Vietnamese 18, not recorded 7 |
| Top ZIP codes | 98118 (26), 98105 (19), 98104 (14); 30 not recorded |

Two things stand out. Home delivery has the weakest recent activity (3 of 33), so it is the first place
to check for stale records. And four of five clients speak a language other than English, which matters
for outreach materials.

## Data quality

| Field | Missing | Share |
|---|---|---|
| Phone | 39 | 26% |
| ZIP | 30 | 20% |
| Household size | 22 | 15% |
| Language | 7 | 5% |
| Any of the above flagged | 73 | 49% |

Clients with no usable phone cannot be contacted by the current process, which is the main constraint
on any re-engagement effort.

## Cleaning log

| Step | Rows |
|---|---|
| Raw rows | 167 |
| Test rows removed | 2 |
| Empty rows removed | 1 |
| Duplicate registrations merged | 14 |
| **Clean rows** | **150** |
| Future pickup dates blanked (field-level) | 6 |
