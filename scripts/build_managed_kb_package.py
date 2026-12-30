import json
import shutil
from pathlib import Path

SOURCE = Path("data/processed/baseline")
OUTPUT = Path("data/ingestion/managed_kb_sarga_default_v1")


def convert_value(value):
    if isinstance(value, bool):
        return {"value": {"type": "BOOLEAN", "booleanValue": value}}
    if isinstance(value, str):
        return {"value": {"type": "STRING", "stringValue": value}}
    if isinstance(value, (int, float)):
        return {"value": {"type": "NUMBER", "numberValue": value}}
    raise TypeError(f"Unsupported metadata value: {value!r}")


def main():
    if not SOURCE.is_dir():
        raise FileNotFoundError(f"Source directory not found: {SOURCE}")

    if OUTPUT.exists() and any(OUTPUT.iterdir()):
        raise FileExistsError(
            f"Output directory is not empty: {OUTPUT}\n"
            "Please inspect or remove it before rebuilding."
        )

    markdown_files = sorted(SOURCE.rglob("*.md"))

    if not markdown_files:
        raise ValueError("No Markdown documents found.")

    OUTPUT.mkdir(parents=True, exist_ok=True)

    for md_file in markdown_files:
        relative_path = md_file.relative_to(SOURCE)
        target_md = OUTPUT / relative_path
        target_md.parent.mkdir(parents=True, exist_ok=True)

        shutil.copy2(md_file, target_md)

        source_metadata = md_file.with_name(
            md_file.name + ".metadata.json"
        )

        if not source_metadata.is_file():
            raise FileNotFoundError(f"Missing metadata: {source_metadata}")

        with source_metadata.open(encoding="utf-8") as f:
            metadata = json.load(f)

        attributes = metadata.get("metadataAttributes")
        if not isinstance(attributes, dict):
            raise ValueError(f"Invalid metadataAttributes: {source_metadata}")

        converted = {
            "metadataAttributes": {
                key: convert_value(value)
                for key, value in attributes.items()
            }
        }

        target_metadata = target_md.with_name(
            target_md.name + ".metadata.json"
        )

        with target_metadata.open("w", encoding="utf-8") as f:
            json.dump(converted, f, ensure_ascii=False, indent=2)
            f.write("\n")

        if target_metadata.stat().st_size > 10 * 1024:
            raise ValueError(f"Metadata sidecar exceeds 10 KB: {target_metadata}")

    output_markdown = list(OUTPUT.rglob("*.md"))
    output_metadata = list(OUTPUT.rglob("*.md.metadata.json"))

    if len(output_markdown) != len(markdown_files):
        raise ValueError("Markdown document count mismatch.")

    if len(output_metadata) != len(markdown_files):
        raise ValueError("Metadata sidecar count mismatch.")

    print("Managed KB package created successfully.")
    print(f"Markdown documents : {len(output_markdown)}")
    print(f"Metadata sidecars  : {len(output_metadata)}")
    print(f"Output directory   : {OUTPUT}")
    print(f"Logical size       : {sum(p.stat().st_size for p in OUTPUT.rglob('*') if p.is_file()) / (1024 * 1024):.2f} MB")


if __name__ == "__main__":
    main()
