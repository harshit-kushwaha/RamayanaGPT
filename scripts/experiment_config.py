from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_config(config_path: str) -> dict:
    path = PROJECT_ROOT / config_path

    if not path.is_file():
        raise FileNotFoundError(f"Config not found: {path}")

    with path.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    if not isinstance(config, dict):
        raise ValueError("Configuration must be a YAML mapping")

    required_fields = {
        "experiment": ["name"],
        "dataset": ["master_file", "sarga_directory", "commit"],
        "preprocessing": [
            "grouping",
            "format",
            "include_metadata",
            "include_comments",
        ],
        "output": ["directory", "validation_report"],
    }

    for section, fields in required_fields.items():
        if not isinstance(config.get(section), dict):
            raise ValueError(f"Missing or invalid section: {section}")

        for field in fields:
            if field not in config[section]:
                raise ValueError(f"Missing field: {section}.{field}")

    master_file = PROJECT_ROOT / config["dataset"]["master_file"]
    sarga_directory = PROJECT_ROOT / config["dataset"]["sarga_directory"]

    if not master_file.is_file():
        raise FileNotFoundError(f"Master file not found: {master_file}")

    if not sarga_directory.is_dir():
        raise FileNotFoundError(
            f"Sarga directory not found: {sarga_directory}"
        )

    return config