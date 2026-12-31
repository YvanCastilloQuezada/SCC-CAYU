"""Validate P10 independent-assessment register integrity.

This tool checks completeness and claim-control invariants. It does not assess
controls, verify evidence truth, appoint an assessor, or issue certification.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

REQUIRED_COLUMNS = (
    "Control ID",
    "Criterion",
    "Framework reference",
    "Owner",
    "Evidence reference / digest",
    "Assessor",
    "Result",
    "Risk / finding",
    "Remediation",
    "Reassessment date",
)
VALID_RESULTS = {"DEMONSTRATED", "PARTIAL", "NOT_DEMONSTRATED", "NOT_APPLICABLE"}
PLACEHOLDERS = {"PENDING", "NOT_ASSIGNED", "NOT_SET", "TBD", ""}


def validate_register(markdown: str) -> list[str]:
    errors: list[str] = []
    lines = markdown.splitlines()
    header_index = next(
        (
            index
            for index, line in enumerate(lines)
            if line.startswith("| Control ID |")
        ),
        None,
    )
    if header_index is None:
        return ["control table header is missing"]
    header = [
        value.strip() for value in lines[header_index].strip("|").split("|")
    ]
    if tuple(header) != REQUIRED_COLUMNS:
        errors.append("control table columns do not match the P10 schema")
        return errors

    controls = 0
    for line_number, line in enumerate(
        lines[header_index + 2 :], header_index + 3
    ):
        if not line.startswith("| P10-"):
            continue
        cells = [value.strip() for value in line.strip("|").split("|")]
        if len(cells) != len(REQUIRED_COLUMNS):
            errors.append(
                f"line {line_number}: expected {len(REQUIRED_COLUMNS)} cells"
            )
            continue
        controls += 1
        record = dict(zip(REQUIRED_COLUMNS, cells, strict=True))
        result = record["Result"]
        if result not in VALID_RESULTS:
            errors.append(f"line {line_number}: invalid result {result!r}")
            continue
        if result == "DEMONSTRATED":
            missing = [
                key
                for key in (
                    "Evidence reference / digest",
                    "Assessor",
                    "Reassessment date",
                )
                if record[key].upper() in PLACEHOLDERS
            ]
            if missing:
                errors.append(
                    f"line {line_number}: DEMONSTRATED requires non-placeholder "
                    f"{', '.join(missing)}"
                )
        if (
            result == "NOT_APPLICABLE"
            and record["Risk / finding"].upper() in PLACEHOLDERS
        ):
            errors.append(
                f"line {line_number}: NOT_APPLICABLE requires a documented rationale"
            )
    if controls == 0:
        errors.append("no P10 control rows were found")
    if "NOT ASSESSED" not in markdown:
        errors.append(
            "register must state NOT ASSESSED until independent review is complete"
        )
    if (
        re.search(r"certified|compliant", markdown, re.IGNORECASE)
        and "No maturity or certification claim" not in markdown
    ):
        errors.append("unsupported certification/compliance language detected")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "register",
        nargs="?",
        default="docs/P10_INDEPENDENT_MATURITY_ASSESSMENT_REGISTER.md",
    )
    args = parser.parse_args()
    path = Path(args.register)
    errors = validate_register(path.read_text(encoding="utf-8"))
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"P10 register structure valid: {path}")
    print("This is a structural check only; independent assessment is NOT performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
