"""UTF-8 report CSV v1. The HTTP adapter supplies the encoding (no BOM)."""

import csv
from unicodedata import category

from .reporting import STATES

HEADER = (
    "row_type", "report_type", "generated_at_utc", "program_id", "framework_id",
    "framework_version", "student_filter_id", "offering_id", "cohort_offering_id",
    "student_id", "student_number", "student_name", "outcome_id", "outcome_code",
    "source_enrollment_ids", "unmapped_enrollment_ids", "state", "score_pct", "coverage_pct",
    "error_code", "measured_count", "excluded_count", *(f"{state}_count" for state in STATES),
)


def spreadsheet_text(value):
    """Preserve spelling, prefixing risky cells before RFC-style CSV quoting."""
    for char in value:
        if char in "\t\r\n" or char in "=+-@＝＋－＠":
            return "'" + value
        if not (char.isspace() or category(char) in ("Cc", "Cf")):
            break
    return value


def _number(value):
    return "" if value is None else format(value, "f")


def write_report_csv(report, stream) -> None:
    writer = csv.DictWriter(stream, fieldnames=HEADER)
    writer.writeheader()
    metadata = dict(report_type=report.report_type,
                    generated_at_utc=report.generated_at_utc.isoformat().replace("+00:00", "Z"),
                    program_id=report.program_id, framework_id=report.framework_id,
                    framework_version=report.framework_version, student_filter_id=report.filters.student_id,
                    offering_id=report.filters.offering_id, cohort_offering_id=report.filters.cohort_offering_id)
    writer.writerow(dict(metadata, row_type="report"))
    for row in report.details:
        writer.writerow(dict(metadata, row_type="detail", student_id=row.student_id,
                             student_number=spreadsheet_text(row.student_number),
                             student_name=spreadsheet_text(row.student_name), outcome_id=row.outcome_id,
                             outcome_code=spreadsheet_text(row.outcome_code),
                             source_enrollment_ids="|".join(map(str, row.source_enrollment_ids)),
                             unmapped_enrollment_ids="|".join(map(str, row.unmapped_enrollment_ids)),
                             state=row.state, score_pct=_number(row.score_pct),
                             coverage_pct=_number(row.coverage_pct), error_code=row.error_code))
    for row in report.summaries:
        counts = {f"{state}_count": row.state_counts[state] for state in STATES}
        writer.writerow(dict(metadata, row_type="summary", outcome_id=row.outcome_id,
                             outcome_code=spreadsheet_text(row.outcome_code), score_pct=_number(row.average_pct),
                             measured_count=row.measured_count, excluded_count=row.excluded_count, **counts))
