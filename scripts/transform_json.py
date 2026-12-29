
import json
from pathlib import Path

from scripts.experiment_config import load_config, PROJECT_ROOT
from scripts.source_provenance import verify_source_version
from scripts.markdown_formatter import format_sarga


def load_source_data(master_file: Path) -> list[dict]:
    with master_file.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list) or not records:
        raise ValueError("Master dataset must be a non-empty JSON array")

    return records


def load_sarga_files(sarga_directory: Path) -> list[tuple[Path, list[dict]]]:
    files = sorted(sarga_directory.rglob("*.json"))

    if not files:
        raise ValueError(f"No Sarga JSON files found in {sarga_directory}")

    results = []
    seen_sargas = set()

    for source_file in files:
        with source_file.open("r", encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list) or not records:
            raise ValueError(f"Invalid or empty Sarga file: {source_file}")

        kanda = records[0]["kanda"]
        sarga = records[0]["sarga"]
        key = (kanda, sarga)

        if key in seen_sargas:
            raise ValueError(f"Duplicate Sarga found: {key}")

        seen_sargas.add(key)

        for record in records:
            if record["kanda"] != kanda or record["sarga"] != sarga:
                raise ValueError(
                    f"Mixed Kanda/Sarga records in {source_file}"
                )

        results.append((source_file, records))

    return results


def write_sarga_document(
    source_file: Path,
    records: list[dict],
    sarga_directory: Path,
    output_directory: Path,
) -> None:

    relative_path = source_file.relative_to(sarga_directory)
    output_path = output_directory / relative_path.with_suffix(".md")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    markdown = format_sarga(records)
    output_path.write_text(markdown, encoding="utf-8")

    first_record = records[0]

    metadata = {
        "metadataAttributes": {
            "kanda": str(first_record["kanda"]),
            "sarga": int(first_record["sarga"]),
            "shloka_count": len(records),
            "source_file": relative_path.as_posix(),
        }
    }

    metadata_path = Path(str(output_path) + ".metadata.json")

    metadata_path.write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def main():
    config = load_config("configs/experiments/baseline.yaml")

    verified_commit = verify_source_version(
        project_root=PROJECT_ROOT,
        expected_commit=config["dataset"]["commit"],
        source_paths=[
            config["dataset"]["master_file"],
            config["dataset"]["sarga_directory"],
            "data/kandas",
        ],
    )

    sarga_directory = PROJECT_ROOT / config["dataset"]["sarga_directory"]
    master_file = PROJECT_ROOT / config["dataset"]["master_file"]
    output_directory = PROJECT_ROOT / config["output"]["directory"]

    master_records = load_source_data(master_file)
    sarga_files = load_sarga_files(sarga_directory)

    total_shlokas = sum(len(records) for _, records in sarga_files)

    if total_shlokas != len(master_records):
        raise ValueError(
            f"Record count mismatch: master={len(master_records)}, "
            f"Sarga files={total_shlokas}"
        )

    if output_directory.exists() and any(output_directory.iterdir()):
        raise FileExistsError(
            f"Output directory is not empty: {output_directory}. "
            "Choose a fresh experiment output directory."
        )

    for source_file, records in sarga_files:
        write_sarga_document(
            source_file,
            records,
            sarga_directory,
            output_directory,
        )

    print("Experiment:", config["experiment"]["name"])
    print("Verified commit:", verified_commit)
    print("Source Shlokas:", len(master_records))
    print("Sarga JSON files:", len(sarga_files))
    print("Generated Markdown documents:", len(sarga_files))
    print("Generated metadata files:", len(sarga_files))
    print("Processed Shlokas:", total_shlokas)
    print("Transformation: PASS")


if __name__ == "__main__":
    main()
