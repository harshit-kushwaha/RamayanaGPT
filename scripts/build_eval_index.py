
import csv
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

SOURCE_FILE = (
    PROJECT_ROOT / "data" / "Valmiki_Ramayan_Shlokas.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "evaluation" / "source_index.csv"
)


def main():
    with SOURCE_FILE.open("r", encoding="utf-8") as file:
        records = json.load(file)

    fields = [
        "verse_id",
        "kanda",
        "sarga",
        "shloka",
        "shloka_text",
        "transliteration",
        "translation",
        "explanation",
        "comments",
    ]

    with OUTPUT_FILE.open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for record in records:
            row = {
                "verse_id": (
                    f"{record['kanda']}|"
                    f"{record['sarga']}|"
                    f"{record['shloka']}"
                ),
                **{
                    field: record.get(field, "")
                    for field in fields[1:]
                },
            }
            writer.writerow(row)

    print("Evaluation source index created.")
    print("Records:", len(records))
    print("Output:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
