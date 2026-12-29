
import json
from collections import Counter
from pathlib import Path

from scripts.experiment_config import load_config, PROJECT_ROOT
from scripts.source_provenance import verify_source_version
from scripts.markdown_formatter import format_sarga


def record_id(record):
    return (
        record["kanda"],
        record["sarga"],
        record["shloka"],
    )


def index_records(records, source_name, errors):
    indexed = {}

    for record in records:
        key = record_id(record)

        if key in indexed:
            errors.append(
                f"Duplicate Shloka identifier in {source_name}: {key}"
            )
        else:
            indexed[key] = record

    return indexed


def validate_dataset(config):
    errors = []

    sarga_directory = PROJECT_ROOT / config["dataset"]["sarga_directory"]
    master_file = PROJECT_ROOT / config["dataset"]["master_file"]
    output_directory = PROJECT_ROOT / config["output"]["directory"]

    with master_file.open(encoding="utf-8") as file:
        master_records = json.load(file)

    master_index = index_records(
        master_records, "master dataset", errors
    )

    source_files = sorted(sarga_directory.rglob("*.json"))

    source_records = []
    source_sargas = set()

    markdown_count = 0
    metadata_count = 0
    metadata_errors = 0
    content_mismatches = 0

    for source_file in source_files:
        relative_path = source_file.relative_to(sarga_directory)

        with source_file.open(encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list) or not records:
            errors.append(f"Invalid source file: {relative_path}")
            continue

        source_records.extend(records)

        first = records[0]
        kanda = first["kanda"]
        sarga = first["sarga"]

        source_sargas.add((kanda, sarga))

        markdown_path = (
            output_directory / relative_path.with_suffix(".md")
        )
        metadata_path = Path(str(markdown_path) + ".metadata.json")

        if not markdown_path.is_file():
            errors.append(f"Missing Markdown: {markdown_path}")
            continue

        markdown_count += 1

        expected_markdown = format_sarga(records)
        actual_markdown = markdown_path.read_text(encoding="utf-8")

        if actual_markdown != expected_markdown:
            content_mismatches += 1
            errors.append(f"Markdown content mismatch: {markdown_path}")

        if not metadata_path.is_file():
            errors.append(f"Missing metadata: {metadata_path}")
            continue

        metadata_count += 1

        try:
            with metadata_path.open(encoding="utf-8") as file:
                metadata = json.load(file)

            attributes = metadata["metadataAttributes"]

            expected_attributes = {
                "kanda": str(kanda),
                "sarga": int(sarga),
                "shloka_count": len(records),
                "source_file": relative_path.as_posix(),
            }

            if attributes != expected_attributes:
                metadata_errors += 1
                errors.append(
                    f"Metadata mismatch: {metadata_path}"
                )

        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            metadata_errors += 1
            errors.append(f"Invalid metadata {metadata_path}: {exc}")

    source_index = index_records(
        source_records, "Sarga source files", errors
    )

    missing_shlokas = sorted(
        str(key) for key in master_index.keys() - source_index.keys()
    )

    extra_shlokas = sorted(
        str(key) for key in source_index.keys() - master_index.keys()
    )

    field_mismatches = []

    for key in master_index.keys() & source_index.keys():
        if master_index[key] != source_index[key]:
            field_mismatches.append(str(key))

    if missing_shlokas:
        errors.append(f"Missing Shlokas: {len(missing_shlokas)}")

    if extra_shlokas:
        errors.append(f"Extra Shlokas: {len(extra_shlokas)}")

    if field_mismatches:
        errors.append(f"Field mismatches: {len(field_mismatches)}")

    expected_sargas = len(source_sargas)

    if markdown_count != expected_sargas:
        errors.append("Markdown document count mismatch")

    if metadata_count != expected_sargas:
        errors.append("Metadata file count mismatch")

    report = {
        "experiment": config["experiment"]["name"],
        "source_shlokas": len(master_records),
        "sarga_source_files": len(source_files),
        "unique_sargas": expected_sargas,
        "processed_shlokas": len(source_records),
        "markdown_documents": markdown_count,
        "metadata_files": metadata_count,
        "missing_shlokas": len(missing_shlokas),
        "extra_shlokas": len(extra_shlokas),
        "duplicate_master_ids": len(master_records) - len(master_index),
        "duplicate_source_ids": len(source_records) - len(source_index),
        "field_mismatches": len(field_mismatches),
        "content_mismatches": content_mismatches,
        "metadata_errors": metadata_errors,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }

    return report


def main():
    config = load_config("configs/experiments/baseline.yaml")

    verified_commit = verify_source_version(
        PROJECT_ROOT,
        config["dataset"]["commit"],
        [
            config["dataset"]["master_file"],
            config["dataset"]["sarga_directory"],
            "data/kandas",
        ],
    )

    report = validate_dataset(config)
    report["source_commit"] = verified_commit

    report_path = PROJECT_ROOT / config["output"]["validation_report"]
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nValidation report saved: {report_path}")

    if report["status"] != "PASS":
        raise SystemExit("Dataset validation FAILED")


if __name__ == "__main__":
    main()
