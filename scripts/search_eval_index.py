
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
INDEX_FILE = PROJECT_ROOT / "data/evaluation/source_index.csv"


def main():
    if len(sys.argv) < 2:
        print('Usage: python -m scripts.search_eval_index "keyword"')
        return

    query = " ".join(sys.argv[1:]).lower()

    with INDEX_FILE.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        records = csv.DictReader(file)

        matches = []
        for record in records:
            searchable = " ".join([
                record.get("shloka_text", ""),
                record.get("transliteration", ""),
                record.get("translation", ""),
                record.get("explanation", ""),
                record.get("comments", ""),
            ]).lower()

            if query in searchable:
                matches.append(record)

    print(f"Found {len(matches)} matching Shlokas.\n")

    for record in matches[:10]:
        print("=" * 70)
        print("Verse ID:", record["verse_id"])
        print(
            f"Kanda: {record['kanda']} | "
            f"Sarga: {record['sarga']} | "
            f"Shloka: {record['shloka']}"
        )
        print("Translation:", record["translation"][:500])
        print("Explanation:", record["explanation"][:500])


if __name__ == "__main__":
    main()
