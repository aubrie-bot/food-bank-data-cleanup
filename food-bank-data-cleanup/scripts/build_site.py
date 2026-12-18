"""Build docs/index.html: an interactive walkthrough of the cleaning process and results.

Reuses the exact normalization functions from clean_data.py so the page cannot drift from the pipeline.
Row-level before/after data is embedded in the page; the CSVs are copied to docs/data/ for download.
"""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import clean_data as cd  # noqa: E402

ROOT = cd.ROOT
FIELDS = ["name", "phone", "zip", "household_size", "primary_language", "service_type",
          "join_date", "last_pickup", "notes"]
LABELS = ["Name", "Phone", "ZIP", "Household", "Language", "Service", "Joined", "Last pickup", "Notes"]
iso = lambda d: "" if d is None or pd.isna(d) else d.isoformat()


def trace():
    raw = pd.read_csv(cd.RAW, dtype=str, keep_default_na=False)
    n = pd.DataFrame({
        "name": raw.name.map(cd.norm_name), "phone": raw.phone.map(cd.norm_phone),
        "zip": raw.zip.map(cd.norm_zip), "household_size": raw.household_size.map(cd.norm_hh),
        "primary_language": raw.primary_language.map(cd.norm_lang),
        "service_type": raw.service_type.map(cd.norm_service),
        "join_date": raw.join_date.map(cd.parse_date), "last_pickup": raw.last_pickup.map(cd.parse_date),
        "notes": raw.notes,
    })
    n["_future"] = n.last_pickup.map(lambda d: d is not None and d > cd.AS_OF)
    n.loc[n._future, "last_pickup"] = None

    status, into = {}, {}
    test = n.name.str.contains(r"\btest\b", case=False)
    for i in n.index[test]:
        status[i] = "removed_test"
    rest = n[~test]
    empty = (rest.phone == "") & (rest.zip == "") & (rest.service_type == "") & rest.join_date.isna()
    for i in rest.index[empty]:
        status[i] = "removed_empty"
    rest = rest[~empty].copy()

    def losers(group_iter):
        for _, g in group_iter:
            if len(g) > 1:
                g = g.sort_values("last_pickup", ascending=False, na_position="last")
                for i in g.index[1:]:
                    yield i, g.index[0]
    for i, w in losers(rest[rest.phone != ""].groupby("phone")):
        status[i], into[i] = "merged", w
    rest = rest[~rest.index.isin(into)]
    rest = rest.assign(_k=rest.name.str.lower().str.replace(" ", ""))
    for i, w in losers(rest.groupby("_k")):
        status[i], into[i] = "merged", w

    rows = []
    for i in range(len(raw)):
        r_raw = [raw.at[i, f] for f in FIELDS]
        r_cln = [iso(n.at[i, f]) if f in ("join_date", "last_pickup") else n.at[i, f] for f in FIELDS]
        chg, why = [], []
        for f, a, b in zip(FIELDS, r_raw, r_cln):
            changed = a.strip() != b and f != "notes"
            reason = ""
            if changed and b == "":
                if f == "last_pickup" and n.at[i, "_future"]:
                    reason = "pickup date is in the future"
                elif f == "household_size":
                    reason = "not a number between 1 and 12"
                elif f == "phone":
                    reason = "not a full 10-digit number"
                elif f == "zip":
                    reason = "fewer than 5 digits"
                else:
                    reason = "unrecognized value"
            chg.append(bool(changed)); why.append(reason)
        st = status.get(i, "fixed" if any(chg) else "kept")
        rows.append({"id": i + 1, "status": st, "into": int(into[i]) + 1 if i in into else None,
                     "raw": r_raw, "clean": r_cln, "chg": chg, "why": why})
    return rows


def examples(rows, field, k=4):
    j = FIELDS.index(field)
    out, seen = [], set()
    for r in rows:
        if r["status"] in ("removed_test", "removed_empty") or not r["chg"][j]:
            continue
        key = (r["raw"][j].strip() or "(blank)")
        if key in seen:
            continue
        seen.add(key)
        out.append([r["raw"][j] or "(blank)", r["clean"][j] or "(blank)", r["why"][j]])
        if len(out) == k:
            break
    return out


def main():
    rows = trace()
    S = json.loads(cd.SUMMARY.read_text())
    cnt = lambda s: sum(r["status"] == s for r in rows)
    changed = lambda f: sum(r["chg"][FIELDS.index(f)] for r in rows if not r["status"].startswith("removed"))
    clean = pd.read_csv(cd.CLEAN, dtype=str, keep_default_na=False)
    steps = [
        {"id": "name", "title": "Standardize names", "field": "name",
         "rule": "Trim spaces, convert 'Last, First' to 'First Last', and use Title Case.",
         "stat": f"{changed('name')} names changed", "ex": examples(rows, "name")},
        {"id": "phone", "title": "Standardize phone numbers", "field": "phone",
         "rule": "Keep digits, drop a leading country code, and format as (206) 555-0142. Anything that is not 10 digits is blanked, not guessed.",
         "stat": f"{changed('phone')} phones changed", "ex": examples(rows, "phone")},
        {"id": "zip", "title": "Fix ZIP codes", "field": "zip",
         "rule": "Take the first 5 digits (handles '98104-1234' and '98 104'). Fewer than 5 digits is blanked.",
         "stat": f"{changed('zip')} ZIPs changed", "ex": examples(rows, "zip")},
        {"id": "hh", "title": "Fix household size", "field": "household_size",
         "rule": "Read '4 ppl' and 'four' as 4. Values outside 1 to 12 (like 0 or 25) are treated as typos and blanked.",
         "stat": f"{changed('household_size')} sizes changed", "ex": examples(rows, "household_size")},
        {"id": "lang", "title": "Unify languages", "field": "primary_language",
         "rule": "Map spelling variants to five labels: Mandarin, Cantonese, Spanish, Vietnamese, English.",
         "stat": f"{changed('primary_language')} values changed", "ex": examples(rows, "primary_language")},
        {"id": "svc", "title": "Unify service types", "field": "service_type",
         "rule": "Map variants to three labels: Food box, Home delivery, Hot meal.",
         "stat": f"{changed('service_type')} values changed", "ex": examples(rows, "service_type")},
        {"id": "date", "title": "Parse dates", "field": "last_pickup",
         "rule": "Read five formats into ISO dates (slash dates are US month/day/year). Pickup dates after today are blanked.",
         "stat": f"{changed('join_date') + changed('last_pickup')} dates changed",
         "ex": examples(rows, "join_date", 2) + examples(rows, "last_pickup", 2)},
        {"id": "remove", "title": "Remove test and empty rows", "field": None,
         "rule": "Drop rows whose name contains 'test', and rows with no phone, ZIP, service or join date.",
         "stat": f"{cnt('removed_test')} test + {cnt('removed_empty')} empty removed", "ex": []},
        {"id": "dedupe", "title": "Merge duplicate registrations", "field": None,
         "rule": "Match on phone first, then on name when there is no phone. Keep the record with the latest pickup and fill its blanks from the others.",
         "stat": f"{cnt('merged')} duplicates merged", "ex": []},
        {"id": "flag", "title": "Flag rows for follow-up", "field": None,
         "rule": "Add a needs_review column for missing phone, ZIP, household size, service type, or a 'moved?' note, so volunteers know what to fix.",
         "stat": f"{S['missing']['any_flag']} of {S['total_clients']} rows flagged", "ex": []},
    ]
    assert cnt("merged") == S["log"]["duplicates_merged"], "trace disagrees with pipeline"
    assert len(rows) - cnt("merged") - cnt("removed_test") - cnt("removed_empty") == S["total_clients"]
    funnel = [["Raw export", S["log"]["raw_rows"]], ["After removing test rows", S["log"]["raw_rows"] - cnt("removed_test")],
              ["After removing empty rows", S["log"]["raw_rows"] - cnt("removed_test") - cnt("removed_empty")],
              ["After merging duplicates", S["total_clients"]]]
    data = {"summary": S, "labels": LABELS, "rows": rows, "steps": steps, "funnel": funnel,
            "clean": {"cols": list(clean.columns), "rows": clean.values.tolist()}}
    html = (ROOT / "scripts" / "site_template.html").read_text().replace("/*__DATA__*/null", json.dumps(data))
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(html)
    (ROOT / "docs" / "data").mkdir(exist_ok=True)
    for p in (cd.RAW, cd.CLEAN):
        shutil.copy(p, ROOT / "docs" / "data" / p.name)
    print(f"Wrote docs/index.html ({len(rows)} traced rows)")


if __name__ == "__main__":
    main()
