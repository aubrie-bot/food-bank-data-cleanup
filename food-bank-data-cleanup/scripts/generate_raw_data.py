"""Generate a deliberately messy, fully synthetic client list for a fictional food bank.

All names, phone numbers and addresses are randomly generated. Any resemblance to
real people is coincidental. Run with a fixed seed so results are reproducible.
"""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEED = 42
AS_OF = date(2026, 12, 17)
OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "clients_raw.csv"

random.seed(SEED)

FIRST = ["Maria", "Jose", "Carlos", "Ana", "David", "Linda", "James", "Sofia", "Luis", "Grace",
         "Thu", "Minh", "Lan", "Hoa", "Wei", "Mei", "Jun", "Lin", "Ping", "Hao"]
LAST = ["Garcia", "Lopez", "Nguyen", "Tran", "Smith", "Johnson", "Martinez", "Pham", "Hernandez",
        "Lee", "Chen", "Wang", "Liu", "Huang", "Zhang", "Lam", "Wong"]
ZIPS = ["98104", "98104", "98118", "98118", "98178", "98108", "98144", "98105", "98122",
        "98133", "98125", "98101"]

LANG_VARIANTS = {
    "Mandarin": ["Mandarin", "mandarin", "Chinese", "Putonghua"],
    "Cantonese": ["Cantonese", "cantonese", "Yue"],
    "Spanish": ["Spanish", "espanol", "Spa"],
    "Vietnamese": ["Vietnamese", "Viet", "tieng Viet"],
    "English": ["English", "EN", "english"],
}
SERVICE_VARIANTS = {
    "Food box": ["Food box", "food pantry", "Pantry", "FOOD BOX"],
    "Home delivery": ["Home delivery", "Grocery Delivery", "delivery", "Deliv."],
    "Hot meal": ["Hot meal", "hot meals", "Hot Meals", "meal"],
}
NOTES = ["", "", "", "", "", "vegetarian", "no pork", "needs interpreter",
         "limited mobility", "moved? confirm"]
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven"]


def build_people(n=150):
    people, used, phones = [], set(), set()
    while len(people) < n:
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        if name in used:
            continue
        used.add(name)
        while True:
            phone = random.choice(["206", "425"]) + "555" + str(random.randint(1000, 9999))
            if phone not in phones:
                phones.add(phone)
                break
        people.append({
            "name": name, "phone": phone, "zip": random.choice(ZIPS),
            "hh": random.choice([1, 2, 2, 3, 3, 4, 4, 5, 6, 7]),
            "lang": random.choices(list(LANG_VARIANTS), [30, 17, 22, 17, 14])[0],
            "svc": random.choice(["Food box"] * 5 + ["Home delivery"] * 2 + ["Hot meal"] * 2),
        })
    return people


def fmt_name(n):
    f, l = n.split()
    return random.choice([n, n, n.upper(), n.lower(), f"{l}, {f}", f"{f}  {l}", " " + n + " "])


def fmt_phone(p):
    a, b, c = p[:3], p[3:6], p[6:]
    opts = [f"({a}) {b}-{c}", f"{a}-{b}-{c}", p, f"{a}.{b}.{c}", f"+1 {a} {b} {c}", f"{b}-{c}"]
    return "" if random.random() < 0.10 else random.choice(opts)


def fmt_zip(z):
    return random.choice([z] * 6 + [z + "-1234", "98 " + z[2:], z[:4], ""])


def fmt_hh(h):
    if random.random() < 0.15:
        return random.choice(["0", "25", "N/A", ""])
    return random.choice([str(h)] * 5 + [f"{h} ppl", WORDS[h] if h < 8 else str(h), f"{h} people"])


def fmt_date(d):
    return d.strftime(random.choice(["%Y-%m-%d", "%m/%d/%Y", "%b %d, %Y", "%Y.%m.%d", "%m/%d/%y"]))


def make_row(p):
    joined = date(2022, 1, 1) + timedelta(days=random.randint(0, 1790))
    span = (date(2026, 12, 10) - joined).days
    last = joined + timedelta(days=int(span * random.random() ** 0.6))
    last_s = "" if random.random() < 0.08 else fmt_date(last)
    if random.random() < 0.02:
        last_s = "2027-03-05"  # impossible: in the future
    return {
        "name": fmt_name(p["name"]), "phone": fmt_phone(p["phone"]),
        "join_date": fmt_date(joined), "zip": fmt_zip(p["zip"]), "household_size": fmt_hh(p["hh"]),
        "primary_language": "" if random.random() < 0.07 else random.choice(LANG_VARIANTS[p["lang"]]),
        "service_type": random.choice(SERVICE_VARIANTS[p["svc"]]),
        "last_pickup": last_s, "notes": random.choice(NOTES),
    }


def main():
    people = build_people()
    rows = [make_row(p) for p in people]
    rows += [make_row(p) for p in random.sample(people, 14)]  # duplicate registrations
    blank = dict.fromkeys(rows[0], "")
    rows += [
        {**blank, "name": "TEST", "phone": "2065550000", "join_date": "2026-01-01", "zip": "98104",
         "household_size": "1", "primary_language": "English", "service_type": "Food box",
         "notes": "testing"},
        {**blank, "name": "Test Account", "join_date": "2026-02-01", "notes": "test"},
        {**blank, "name": "Maria"},  # an empty shell row
    ]
    random.shuffle(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(OUT, index=False)
    print(f"Wrote {len(rows)} raw rows to {OUT}")


if __name__ == "__main__":
    main()
