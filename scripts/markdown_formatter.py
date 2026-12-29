def format_sarga(records: list[dict]) -> str:
    if not records:
        raise ValueError("Cannot format an empty Sarga")

    kanda = records[0]["kanda"]
    sarga = records[0]["sarga"]

    lines = [f"# {kanda} — Sarga {sarga}", ""]

    fields = [
        ("shloka_text", "Sanskrit"),
        ("transliteration", "Transliteration"),
        ("translation", "Translation"),
        ("explanation", "Explanation"),
    ("comments", "Comments"),
    ]

    for record in records:
        if record["kanda"] != kanda or record["sarga"] != sarga:
            raise ValueError("Records belong to different Sargas")

        lines.extend([
            f"## Shloka {record['shloka']}",
            "",
        ])

        for field, label in fields:
            value = record.get(field)

            if value:
                lines.extend([
                    f"### {label}",
                    "",
                    str(value),
                    "",
                ])

    return "\n".join(lines)