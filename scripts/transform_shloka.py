
#!/usr/bin/env python3

"""
Transform existing Sarga-level JSON files into individual
Shloka-level Markdown documents with AWS Managed KB metadata.

Input:
    data/sargas/<kanda>/*.json

Output:
    data/processed/shloka_v1/<kanda>/*.md
    data/processed/shloka_v1/<kanda>/*.md.metadata.json

One Markdown document is generated per Shloka.
"""

import argparse
import json
import shutil
from pathlib import Path


KANDA_NUMBERS = {
    "Bala Kanda": 1,
    "Ayodhya Kanda": 2,
    "Aranya Kanda": 3,
    "Kishkindha Kanda": 4,
    "Sundara Kanda": 5,
    "Yuddha Kanda": 6,
    "Uttara Kanda": 7,
}

CONTENT_FIELDS = [
    ("shloka_text", "Sanskrit"),
    ("transliteration", "Transliteration"),
    ("translation", "Translation"),
    ("explanation", "Explanation"),
    ("comments", "Comments"),
]


def get_text(value):
    """Convert a source field into readable Markdown text."""

    if value is None:
        return ""

    if isinstance(value, str):
        return value.strip()

    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, indent=2)

    return str(value)


def get_integer(value, field_name, source_file):
    """Validate numeric Sarga and Shloka identifiers."""

    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError(
            f"Invalid {field_name}={value!r} in {source_file}"
        )

    if number < 1:
        raise ValueError(
            f"{field_name} must be positive in {source_file}"
        )

    return number


def get_kanda(folder_name, records, source_file):
    """Resolve Kanda name and number."""

    folder_parts = folder_name.split("_", 1)

    if len(folder_parts) != 2 or not folder_parts[0].isdigit():
        raise ValueError(f"Unexpected Kanda folder: {folder_name}")

    folder_number = int(folder_parts[0])
    folder_kanda = folder_parts[1].replace("_", " ")

    matching_kandas = [
        name for name, number in KANDA_NUMBERS.items()
        if number == folder_number
    ]

    if not matching_kandas:
        raise ValueError(f"Unknown Kanda number: {folder_number}")

    expected_kanda = matching_kandas[0]

    if folder_kanda != expected_kanda:
        raise ValueError(
            f"Kanda folder mismatch: {folder_name}"
        )

    for record in records:
        record_kanda = record.get("kanda")

        if record_kanda and record_kanda != expected_kanda:
            raise ValueError(
                f"Kanda mismatch in {source_file}: "
                f"{record_kanda} != {expected_kanda}"
            )

    return expected_kanda, folder_number


def create_markdown(record, kanda, sarga, shloka, verse_id):
    """Create one Markdown document for a single Shloka."""

    lines = [
        f"# {kanda} — Sarga {sarga}",
        "",
        f"## Shloka {shloka}",
        "",
        f"**Verse ID:** {verse_id}",
        "",
    ]

    for field_name, section_title in CONTENT_FIELDS:
        content = get_text(record.get(field_name))

        if content:
            lines.extend([
                f"### {section_title}",
                "",
                content,
                "",
            ])

    return "\n".join(lines).rstrip() + "\n"


def create_metadata(kanda, sarga, shloka, verse_id, source_file):
    """Create AWS Managed Knowledge Base typed metadata."""

    return {
        "metadataAttributes": {
            "kanda": {
                "value": {
                    "type": "STRING",
                    "stringValue": kanda
                }
            },
            "sarga": {
                "value": {
                    "type": "NUMBER",
                    "numberValue": sarga
                }
            },
            "shloka": {
                "value": {
                    "type": "NUMBER",
                    "numberValue": shloka
                }
            },
            "verse_id": {
                "value": {
                    "type": "STRING",
                    "stringValue": verse_id
                }
            },
            "source_file": {
                "value": {
                    "type": "STRING",
                    "stringValue": source_file
                }
            }
        }
    }


def transform(source_dir, output_dir):
    source_files = sorted(source_dir.glob("*/*.json"))

    if not source_files:
        raise ValueError(
            f"No Sarga JSON files found in {source_dir}"
        )

    # Avoid accidentally mixing results from previous runs.
    if output_dir.exists() and any(output_dir.rglob("*.md")):
        raise ValueError(
            f"Output directory already contains Markdown files: "
            f"{output_dir}\n"
            "Move or remove the previous output before rerunning."
        )

    generated_ids = set()
    generated_documents = 0

    for source_file in source_files:

        with source_file.open("r", encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list):
            raise ValueError(
                f"Expected a JSON array in {source_file}"
            )

        if not records:
            raise ValueError(f"Empty Sarga file: {source_file}")

        kanda, kanda_number = get_kanda(
            source_file.parent.name,
            records,
            source_file
        )

        for record in records:

            sarga = get_integer(
                record.get("sarga"), "sarga", source_file
            )

            shloka = get_integer(
                record.get("shloka"), "shloka", source_file
            )

            verse_id = f"{kanda_number}.{sarga}.{shloka}"

            if verse_id in generated_ids:
                raise ValueError(
                    f"Duplicate verse ID found: {verse_id}"
                )

            generated_ids.add(verse_id)

            relative_source = source_file.relative_to(source_dir)

            output_kanda_dir = output_dir / source_file.parent.name
            output_kanda_dir.mkdir(parents=True, exist_ok=True)

            filename = (
                f"sarga_{sarga:03d}_shloka_{shloka:03d}.md"
            )

            markdown_path = output_kanda_dir / filename
            metadata_path = Path(str(markdown_path) + ".metadata.json")

            markdown = create_markdown(
                record,
                kanda,
                sarga,
                shloka,
                verse_id
            )

            metadata = create_metadata(
                kanda,
                sarga,
                shloka,
                verse_id,
                relative_source.as_posix()
            )

            markdown_path.write_text(
                markdown,
                encoding="utf-8"
            )

            metadata_path.write_text(
                json.dumps(
                    metadata,
                    ensure_ascii=False,
                    indent=2
                ) + "\n",
                encoding="utf-8"
            )

            generated_documents += 1

    # Validate generated files and metadata.
    markdown_files = list(output_dir.rglob("*.md"))
    metadata_files = list(output_dir.rglob("*.md.metadata.json"))

    if len(markdown_files) != generated_documents:
        raise ValueError("Markdown document count validation failed.")

    if len(metadata_files) != generated_documents:
        raise ValueError("Metadata sidecar count validation failed.")

    for markdown_path in markdown_files:
        metadata_path = Path(str(markdown_path) + ".metadata.json")

        if not metadata_path.exists():
            raise ValueError(f"Missing metadata: {metadata_path}")

        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

        attributes = metadata["metadataAttributes"]

        verse_id = attributes["verse_id"]["value"]["stringValue"]

        if f"**Verse ID:** {verse_id}" not in markdown_path.read_text(
            encoding="utf-8"
        ):
            raise ValueError(
                f"Verse ID mismatch: {markdown_path}"
            )

    print("\nShloka-level transformation completed.")
    print("---------------------------------------")
    print(f"Source Sarga files:     {len(source_files)}")
    print(f"Generated Shlokas:      {generated_documents}")
    print(f"Markdown documents:     {len(markdown_files)}")
    print(f"Metadata sidecars:      {len(metadata_files)}")
    print(f"Unique verse IDs:       {len(generated_ids)}")
    print(f"Output directory:       {output_dir}")
    print("Validation:             PASS")


def main():
    parser = argparse.ArgumentParser(
        description="Transform Sarga JSON into Shloka-level Markdown"
    )

    parser.add_argument(
        "--source-dir",
        default="data/sargas",
        help="Directory containing existing Sarga JSON files"
    )

    parser.add_argument(
        "--output-dir",
        default="data/processed/shloka_v1",
        help="Output directory for Shloka documents"
    )

    parser.add_argument(
        "--clean",
        action="store_true",
        help="Delete the output directory before transformation"
    )

    args = parser.parse_args()

    source_dir = Path(args.source_dir)
    output_dir = Path(args.output_dir)

    if not source_dir.is_dir():
        raise ValueError(f"Source directory does not exist: {source_dir}")

    if args.clean and output_dir.exists():
        shutil.rmtree(output_dir)

    transform(source_dir, output_dir)


if __name__ == "__main__":
    main()
