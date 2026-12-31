"""Validate P10 independent-assessment register structure and claim controls.

This validator does not assess controls, verify evidence truth, appoint an
assessor, or issue certification.
"""

from __future__ import annotations

import argparse
import re
from datetime import date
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


def _placeholder(value: str) -> bool:
    return value.strip().upper() in PLACEHOLDERS


def validate_register(markdown: str) -> list[str]:
    errors: list[str] = []
    lines = markdown.splitlines()
    header_index = next(
        (i for i, line in enumerate(lines) if line.startswith("| Control ID |")),
        None,
    )
    if header_index is None:
        return ["control table header is missing"]

    header = [value.strip() for value in lines[header_index].strip("|").split("|")]
    if tuple(header) != REQUIRED_COLUMNS:
        return ["control table columns do not match the P10 schema"]

    controls = 0
    seen_ids: set[str] = set()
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
        control_id = record["Control ID"]
        if control_id in seen_ids:
            errors.append(f"line {line_number}: duplicate control ID {control_id!r}")
        seen_ids.add(control_id)
        if not record["Criterion"] or not record["Owner"]:
            errors.append(f"line {line_number}: criterion and owner are required")

        result = record["Result"]
        if result not in VALID_RESULTS:
            errors.append(f"line {line_number}: invalid result {result!r}")
            continue

        evidence = record["Evidence reference / digest"]
        assessor = record["Assessor"]
        reassessment = record["Reassessment date"]
        if result == "DEMONSTRATED":
            missing = [
                key
                for key, value in (
                    ("Evidence reference / digest", evidence),
                    ("Assessor", assessor),
                    ("Reassessment date", reassessment),
                )
                if _placeholder(value)
            ]
            if missing:
                errors.append(
                    f"line {line_number}: DEMONSTRATED requires non-placeholder "
                    f"{', '.join(missing)}"
                )

        if result == "NOT_APPLICABLE" and _placeholder(record["Risk / finding"]):
            errors.append(
                f"line {line_number}: NOT_APPLICABLE requires a documented rationale"
            )

        if not _placeholder(reassessment):
            try:
                date.fromisoformat(reassessment)
            except ValueError:
                errors.append(
                    f"line {line_number}: reassessment date must use ISO YYYY-MM-DD"
                )

        digest_match = re.search(
            r"(?:^|\\s)sha256:([0-9a-fA-F]+)(?:$|\\s)", evidence
        )
        if digest_match and len(digest_match.group(1)) != 64:
            errors.append(
                f"line {line_number}: sha256 evidence digest must contain "
                "64 hex characters"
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
