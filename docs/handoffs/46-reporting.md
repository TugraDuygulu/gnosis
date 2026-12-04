# Sprint 3 reporting backend

Tuğra owns the backend in #46. Omar integrates the controls and print layout
in #47. Emir owns independent verification in #48. The
[shared interface](https://github.com/TugraDuygulu/gnosis/issues/46#issuecomment-7278109634)
contains the URL signatures, CSV column order and worked examples.

## Render and download

The student outcome page, offering report and program overview expose
`report` and `report_csv_url`. Check the latter before rendering a download
link. For an overview with no frameworks both values are absent (None).
The existing student and overview context fields still support drilldowns.
Omar owns the minimal `core/offering_report.html` scaffold upon handoff
and its presentation in the offering workspace.

The authorized builder supplies one detail per student and framework outcome.
A cohort selector restricts program membership. Its scores still include all
active contributing courses in that framework. Only the offering report
restricts the calculation itself to a single offering.

Render zero as a score. Render an absent score according to the detail's
`state`. An error also has unknown coverage. Aggregate summaries supply
`measured_count`, `excluded_count` and all five state counts. Provisional
scores count once alongside complete scores. The progress sidebar for a
cohort shows the selected offering's grading progress.

The ordinary offering workspace exposes `offering_report_url` and
`offering_report_mixed` after its normal role and offering-assignment checks.
If an active enrollee belongs to another program, the workspace explains the
whole-offering restriction and omits the link. The direct offering report and
its CSV return 404 for otherwise eligible readers. A withdrawn outsider does
not block the report. Legacy staff retain their original workspace and receive
neither the report action nor its diagnostic.

## Cohort selectors and size-limit recovery

On the program overview, use `cohort_offerings` for the selector. It contains
every offering in the reader's scope with the exact selected framework and
a curriculum belonging to its course, including offerings with an empty roster.
`selected_cohort_offering_id` holds the current selection or None. `classes`
contains grading progress for the current selection. Omit the `offering`
parameter when clearing the cohort or switching frameworks.

Both query IDs accept leading ASCII zeros. For example, `framework=007`
selects framework PK 7 when authorized. Input is still limited to one value
per allowed parameter, 1–19 ASCII digits, and a positive signed 64-bit
integer. Effective filters and report links use the normalized integer.
Student numbers in exported data retain their original spelling.

If an authorized selection exceeds a published limit, HTML returns HTTP 400
using the small `core/report_limit.html` fallback. Its context includes
`report_limit_message`, the resolved `framework`, and null `report` and
`report_csv_url`. The program fallback supplies the same selector fields and
`frameworks`. Student recovery offers frameworks in that student's program.
Offering recovery supplies `offering_options` within the actor's offering scope.
Every new selection goes through normal authorization and size checks.
Malformed or incompatible selections keep their existing error responses.
Oversized downloads return HTTP 400 before serialization.

Omar owns the regular report controls and print layout. The standalone
fallback ships with #46 and works before #47 integrates. See the
[template boundary on #47](https://github.com/TugraDuygulu/gnosis/issues/47#issuecomment-7341765101).

## Opening the CSV

The v1 download uses UTF-8 without a byte-order mark. In Excel use **Data →
Get Data → From Text/CSV**, select UTF-8 and import student identifiers as
**Text** to retain leading zeros. The grade-import template includes a BOM
for direct spreadsheet opening. Keep the reporting format stable for v1.
[Microsoft's UTF-8 CSV guidance](https://support.microsoft.com/en-us/excel/opening-csv-utf-8-files-correctly-in-excel)

The writer quotes commas, quotes and newlines. Before quoting, it prefixes
formula-like text with an apostrophe, including full-width operators and
operators behind whitespace or control characters. Grades and identifiers
in the database retain their original values.
