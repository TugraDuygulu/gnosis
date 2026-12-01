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
and the link from the existing offering workspace.

The authorized builder supplies one detail per student and framework outcome.
A cohort selector restricts program membership. Its scores still include all
active contributing courses in that framework. Only the offering report
restricts the calculation itself to a single offering.

Render zero as a score. Render an absent score according to the detail's
`state`. An error also has unknown coverage. Aggregate summaries supply
`measured_count`, `excluded_count` and all five state counts. Provisional
scores count once alongside complete scores. The progress sidebar for a
cohort shows the selected offering's grading progress.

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
