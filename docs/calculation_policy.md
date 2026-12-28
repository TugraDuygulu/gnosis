# Implemented calculation policy

This documents the current implementation, not a claim of full-team or
institutional approval of every missing-evidence or enrollment policy.

## Assessment to learning outcome

Normalize each recorded score as `(score / max_score) * 100`. Combine scores
using the assessment-to-LO relative mapping weights for the selected offering.
Weights are normalized per target LO and need not sum to 100.

A missing Grade record and `score=None` both mean ungraded. A recorded zero
is graded evidence and is included in the average. The provisional score
uses graded weight only. Coverage is graded weight divided by all configured
weight. No mappings or no graded weight yields `score=None`, coverage 0 and
`no_data`; all configured weight graded yields `complete`, otherwise
`provisional`. Completeness describes evidence, not passing or mastery.

The [LO calculator](../core/services/lo_calculator.py) uses Python Decimal
arithmetic at the configured precision. Later layers use those results directly,
before rounding for display.

## Instructor-example regression evidence

For Midterm=90 and Project=80 (both out of 100):

| Target | Relative weights (Midterm, Project) | Exact LO result | Display to 1 decimal |
| --- | --- | --- | --- |
| LO1 | 60, 40 | 86 | 86.0 |
| LO2 | 40, 100 | 580/7 = 82.857142… | 82.9 |

Both have 100% evidence coverage and complete status. These examples are
protected by `LOCalculatorTests.test_instructor_example_lo1_is_86` and
`test_instructor_example_lo2_preserves_precision` in `core/tests.py`.

Source: instructor Team Project Guidelines, worked example, page 6;
Team Project Brief, assessment-to-LO diagram. The Brief's early rounded
82 is illustrative rather than the exact arithmetic result.

## Subsequent layers and boundaries

A [course PO](../core/services/po_calculator.py) uses only mapped LOs from
the offering's curriculum and requires the exact PO framework. Each LO's
effective weight is its strength (1–5) times its graded fraction. A
[student PO](../core/services/student_po_calculator.py) uses the separate
`CoursePOContribution` weight (1–5) times each course PO's graded fraction.
Neither calculation uses course credits or assessment course-grade weights.

At both levels, average scores using effective weights. Coverage is the
percentage of configured weight that is effective. If no weight is effective,
there is no score. Completeness requires all contributing results to be
complete, even when rounded coverage displays 100%.

Student aggregation requires a framework in the student's program. It uses
active enrollments in that exact framework and excludes unmapped enrollments
from the denominator. It reports those enrollments separately. Repeated mapped
courses require an explicit retake policy before they can be aggregated.
See the [boundary tests](../core/test_calculation_boundaries.py)
and [worked pilot example](database_design.md#reproducible-fictional-trace).

## Reading the reports

[HTML and CSV reports](../core/reporting.py) use the same calculators.
A class report uses that offering alone. A class filter on a program report
selects students while retaining their other eligible courses in the framework.

| Report state | Meaning |
| --- | --- |
| `full` | All contributing evidence is graded. |
| `some` | Some grades are missing, but there is a provisional score. |
| `none` | A source exists but has no graded evidence for this PO. |
| `unmeasured` | No LO maps to this PO in the class, or no eligible course contributes to it in a cumulative report. |
| `error` | A repeated mapped course prevents a cumulative calculation. |

Class and program averages count each scored student once, including provisional
scores and zeros. They exclude the other three states and report the counts.
