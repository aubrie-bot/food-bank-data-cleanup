"""Clean the raw client list and produce summary statistics.

Principles
- Never invent data. If a value cannot be parsed confidently, leave it blank and flag it.
- Keep a log of every change so the cleaning is auditable.
- The raw file is never modified.
"""
import json
import re
from datetime import date, datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "clients_raw.csv"
CLEAN = ROOT / "data" / "clean" / "clients_clean.csv"
SUMMARY = ROOT / "data" / "clean" / "summary.json"
AS_OF = date(2026, 12, 17)
HH_MIN, HH_MAX = 1, 12  # household sizes outside this range are treated as data-entry errors

WORD_NUM = {w: str(i) for i, w in enumerate("zero one two three four five six seven".split())}
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%b %d, %Y", "%Y.%m.%d", "%m/%d/%y"]  # slashes = US month/day


def norm_name(s):
    s = re.sub(r"\s+", " ", s.strip())
    if "," in s:
        last, first = [x.strip() for x in s.split(",", 1)]
        s = f"{first} {last}"
    return s.title()


def norm_phone(s):
    d = re.sub(r"\D", "", s)
    if len(d) == 11 and d.startswith("1"):
        d = d[1:]
    return f"({d[:3]}) {d[3:6]}-{d[6:]}" if len(d) == 10 else ""  # 7-digit numbers are unusable


def norm_zip(s):
    d = re.sub(r"\D", "", s)
    return d[:5] if len(d) >= 5 else ""


def norm_hh(s):
    s = s.strip().lower()
    if s in WORD_NUM:
        return WORD_NUM[s]
    m = re.search(r"\d+", s)
    if not m:
        return ""
    v = int(m.group())
    return str(v) if HH_MIN <= v <= HH_MAX else ""


def norm_lang(s):
    t = s.lower()
    rules = [("Cantonese", ["canton", "yue"]), ("Mandarin", ["mandarin", "chinese", "putonghua"]),
             ("Spanish", ["spa", "espa"]), ("Vietnamese", ["viet"]), ("English", ["english", "en"])]
    for label, keys in rules:
        if any(k in t for k in keys):
            return label
    return ""


def norm_service(s):
    t = s.lower()
    if "hot" in t or t.strip() == "meal":
        return "Hot meal"
    if "deliv" in t:
        return "Home delivery"
    if "pantry" in t or "food box" in t:
        return "Food box"
    return ""


def parse_date(s):
    s = s.strip()
    for f in DATE_FORMATS:
        try:
            return datetime.strptime(s, f).date()
        except ValueError:
            pass
    return None


def merge_group(g):
    """Keep the record with the latest pickup; fill its blanks from the others."""
    g = g.sort_values("last_pickup", ascending=False, na_position="last")
    best = g.iloc[0].copy()
    for col in g.columns:
        if best[col] in ("", None) or (not isinstance(best[col], str) and pd.isna(best[col])):
            vals = [v for v in g[col] if v not in ("", None) and not pd.isna(v)]
            if vals:
                best[col] = vals[0]
    return best


def review_flags(r):
    flags = [("missing/incomplete phone", r.phone == ""), ("missing zip", r.zip == ""),
             ("missing/invalid household size", r.household_size == ""),
             ("missing service type", r.service_type == ""),
             ("note says moved - confirm", "moved" in str(r.notes).lower())]
    return "; ".join(label for label, hit in flags if hit)


def main():
    raw = pd.read_csv(RAW, dtype=str, keep_default_na=False)
    log = {"raw_rows": len(raw)}

    df = pd.DataFrame({
        "name": raw.name.map(norm_name), "phone": raw.phone.map(norm_phone),
        "zip": raw.zip.map(norm_zip), "household_size": raw.household_size.map(norm_hh),
        "primary_language": raw.primary_language.map(norm_lang),
        "service_type": raw.service_type.map(norm_service),
        "join_date": raw.join_date.map(parse_date), "last_pickup": raw.last_pickup.map(parse_date),
        "notes": raw.notes,
    })

    future = df.last_pickup.map(lambda d: d is not None and d > AS_OF)
    log["future_pickup_dates_blanked"] = int(future.sum())
    df.loc[future, "last_pickup"] = None
    log["household_size_blanked"] = int((df.household_size == "").sum())

    test = df.name.str.contains(r"\btest\b", case=False)
    log["test_rows_removed"] = int(test.sum())
    df = df[~test]

    empty = (df.phone == "") & (df.zip == "") & (df.service_type == "") & df.join_date.isna()
    log["empty_rows_removed"] = int(empty.sum())
    df = df[~empty]

    before = len(df)
    df = df.assign(_k=df.name.str.lower().str.replace(" ", ""))
    with_phone = df[df.phone != ""].groupby("phone", group_keys=False).apply(merge_group, include_groups=False)
    with_phone = with_phone.reset_index()
    df = pd.concat([with_phone, df[df.phone == ""]], ignore_index=True)
    df = df.groupby("_k", group_keys=False).apply(merge_group, include_groups=False).reset_index(drop=True)
    log["duplicates_merged"] = before - len(df)
    log["clean_rows"] = len(df)

    df["needs_review"] = df.apply(review_flags, axis=1)
    df["active_last_90d"] = df.last_pickup.map(
        lambda d: d is not None and not pd.isna(d) and (AS_OF - d).days <= 90)
    df = df.sort_values("name").reset_index(drop=True)

    cols = ["name", "phone", "zip", "household_size", "primary_language", "service_type",
            "join_date", "last_pickup", "active_last_90d", "needs_review", "notes"]
    CLEAN.parent.mkdir(parents=True, exist_ok=True)
    df[cols].to_csv(CLEAN, index=False)

    hh = pd.to_numeric(df.household_size, errors="coerce")
    lapsed = df.last_pickup.map(lambda d: d is None or pd.isna(d) or (AS_OF - d).days > 180)
    fill = lambda s: s.replace("", "Not recorded")
    summary = {
        "as_of": str(AS_OF), "log": log, "total_clients": len(df),
        "active_90d": int(df.active_last_90d.sum()), "lapsed_180d": int(lapsed.sum()),
        "est_people_served": int(hh.fillna(hh.median()).sum()), "avg_household": round(float(hh.mean()), 1),
        "household_known": int(hh.notna().sum()),
        "missing": {"phone": int((df.phone == "").sum()), "zip": int((df.zip == "").sum()),
                    "household_size": int(hh.isna().sum()),
                    "language": int((df.primary_language == "").sum()),
                    "any_flag": int((df.needs_review != "").sum())},
        "service": fill(df.service_type).value_counts().to_dict(),
        "service_active": fill(df[df.active_last_90d].service_type).value_counts().to_dict(),
        "language": fill(df.primary_language).value_counts().to_dict(),
        "zip": fill(df.zip).value_counts().head(8).to_dict(),
        "household_dist": {int(k): int(v) for k, v in hh.dropna().astype(int).value_counts().sort_index().items()},
    }
    SUMMARY.write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
