# Grade book guide

The grade book shows one class as a table of students × assessments. The
assigned instructor, administrators and legacy staff with the `change_grade`
permission can use it. Open it from the class roster with **Grade book**.

## Pages

A class with more than 50 students opens in pages. The toolbar shows which
students are on screen ("Students 51–100 of 350"), and the pager under the table
moves between pages. Students are listed by name, then student number.

Each page must fit in one request. Django refuses a request with more than
1,000 fields (`DATA_UPLOAD_MAX_NUMBER_FIELDS`, unchanged). A page sends the
security token, plus one revision field and one score per assessment for each
student. A class with many assessments therefore gets fewer students per page:

| Assessments in the class | Students per page | Fields in a full page |
| --- | ---: | ---: |
| 1–18 | 50 | at most 951 |
| 19 | 49 | 981 |
| 20 | 47 | 988 |
| 40 | 24 | 985 |

In general a page holds 50 students, or ⌊999 ÷ (assessments + 1)⌋ when that is
smaller. Each student's row must fit on its own, so the grade book supports at
most 998 assessments per class.

## What a save covers

**Save this page** saves the changed rows on the page you see, in one
transaction. Every grade on the page saves, or none does. Other pages are never
sent and keep their grades. When the whole class fits on one page, the button
reads **Save grades**.

Each saved change writes one grade-history entry, as in the single-student grade
editor. A blank cell clears a grade, and `0` is a recorded zero.

After a save, the page reopens on the same page and search with the message
"Grades saved for 2 students on page 3." Save before moving to another page. If
a page has unsaved changes, the browser asks before you leave it. Entries shown
again after a failed save still count as unsaved, and the bar under the table
counts them.

## Finding a student

Type a name or student number in the toolbar search and press Enter. Names
follow the Turkish search rules: `ışıl` and `IŞIL` both find Işıl, but `isil`
does not. The search and the page stay in place after a save or an error.
**Clear search** shows the whole class again.

## Keyboard and small screens

Enter and the Up/Down arrow keys move along an assessment column on the current
page. Tab moves across a row. On a phone the table scrolls sideways, and the
pager wraps under it.

## When nothing is saved

| Message | What happened | What to do |
| --- | --- | --- |
| "Nothing was saved on this page. Fix the highlighted cells and save again." | A score is above the maximum, negative or not a number. | Correct the highlighted cells and save again. Your other entries on the page stay filled in. |
| "Grades or course settings changed since you opened this page…" on a row | Someone else saved a grade, or an assessment changed, after you opened the page. | Note your entries, then select **Reload grades** and enter them again over the current values. |
| "The submitted grade fields do not match this roster page…" above the table | The class list changed, for example a student was added or renamed, so the page now holds different students. If your search no longer finds anyone, the message appears above "No students match". | Select **Reload grades**, find the students again and enter the grades again. |
| "Another save is in progress…" | Another save to the database was running at the same moment. | Reload grades and try again. |
| Bad Request (400) | A request had more than 1,000 fields. The grade book's own pages never send that many, but an old browser tab from before the pages existed can. | Reload the grade book. Nothing was saved. |

## Checking it with a large class

Emir's shared fixture (#52) builds a fictional 350-student class with two
assessments. That class opens in 7 pages of 50, and a page posts 151 fields.
The automated checks are in `core/test_gradebook_pages.py`. The
[10 December measurements](data/gradebook_2026-12-10/README.md) compare
statement counts, times and HTTP statuses before and after the pages.
