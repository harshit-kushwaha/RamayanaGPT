
#!/usr/bin/env python3

"""
Convert RamayanaGPT development evaluation dataset
into Amazon Bedrock RAG evaluation JSONL format.

Input:
    development_v1.jsonl

Output:
    development_v1_bedrock.jsonl
"""

import argparse
import json
from pathlib import Path


def convert_dataset(input_path: Path, output_path: Path) -> None:
    converted_records = []
    seen_ids = set()

    with input_path.open("r", encoding="utf-8") as source:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON at line {line_number}: {exc}"
                ) from exc

            question_id = record.get("id")
            question = record.get("question")

            if not question_id:
                raise ValueError(
                    f"Missing 'id' at line {line_number}"
                )

            if question_id in seen_ids:
                raise ValueError(
                    f"Duplicate question ID: {question_id}"
                )

            if not isinstance(question, str) or not question.strip():
                raise ValueError(
                    f"Missing or empty question at line {line_number}"
                )

            seen_ids.add(question_id)

            bedrock_record = {
                "conversationTurns": [
                    {
                        "prompt": {
                            "content": [
                                {
                                    "text": question.strip()
                                }
                            ]
                        }
                    }
                ]
            }

            converted_records.append(bedrock_record)

    if not converted_records:
        raise ValueError("No valid evaluation records found.")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as destination:
        for record in converted_records:
            destination.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    # Validate generated JSONL
    with output_path.open("r", encoding="utf-8") as generated:
        output_records = [
            json.loads(line)
            for line in generated
            if line.strip()
        ]

    if len(output_records) != len(converted_records):
        raise ValueError("Output record count validation failed.")

    print("Bedrock evaluation dataset conversion successful.")
    print(f"Input file:       {input_path}")
    print(f"Output file:      {output_path}")
    print(f"Records converted: {len(converted_records)}")
    print(f"Unique IDs:        {len(seen_ids)}")
    print("Output validation: PASS")


def main():
    parser = argparse.ArgumentParser(
        description="Convert development_v1.jsonl to Bedrock RAG format"
    )

    parser.add_argument(
        "--input",
        required=True,
        help="Path to development_v1.jsonl"
    )

    parser.add_argument(
        "--output",
        required=True,
        help="Path for generated Bedrock JSONL"
    )

    args = parser.parse_args()

    convert_dataset(
        Path(args.input),
        Path(args.output)
    )


if __name__ == "__main__":
    main()
