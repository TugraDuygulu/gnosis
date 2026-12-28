# Grade book guide

Open **My courses** (or **Courses**) and select the course code. From
the roster choose **Open grade book** for a class or **Edit course grades**
for one enrollment. The assigned instructor, administrators and legacy staff
with `core.change_grade` can use both editors. Check enrollment status before
editing. Withdrawn students can still appear here, although reports count
active enrollments.

## Entering a score

Enter points from zero through the assessment maximum, with up to two
decimal places. Both `42.5` and `42,5` work in the editors. An unfinished
number such as `7e` is an error. Emptying a scored field **clears the grade**.
Entering `0` records a zero. In the separate [instructor CSV import](grade_csv_import_guide.md),
use a dot and leave a score blank to **keep** its value.

Submit every assessment field, including any blanks. In the individual
editor, **Save grades** applies changes together and opens the recalculated
course evidence. **Cancel** leaves the grades unchanged. If a form expires
or a newer edit invalidates it, use **Reload grades** and recheck the values.

For example, on a fresh `seed_pilot` database, an administrator can open
**Students → Pilot Student A → PILOT321**. Midterm is 0/100 and Lab is
ungraded. Select **Edit course grades** and save Lab as 35 out of 50. LO2
and course PO5 show 70% with full coverage. Clearing Lab restores the
missing score and retains the change history. Rerunning the seed preserves edits.

## Pages

A page holds at most 50 students. The toolbar shows which students are
on screen ("Students 51–100 of 350"), and the pager under the table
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
smaller. A single row still needs to fit. Above 998 assessments, even a
one-student submission exceeds the default limit.

## What a save covers

**Save this page** saves the changed rows in one transaction. Other pages
are never sent and keep their grades. When the class or filtered results fit
on one page, the button reads **Save grades**.

A successful save returns to the same search and page. Look for a message
such as "Grades saved for 2 students on page 3. Scores are updated." Save
before moving to another page. With JavaScript enabled, the bar counts
edited fields and the browser may warn before leaving.
The counter compares text, so reformatting a number alone can look like
an edit even when the score will stay the same.

## Finding a student

Type a name or student number in the toolbar search and press Enter. Names
follow the Turkish search rules: `ışıl` and `IŞIL` both find Işıl, but `isil`
does not. The search and the page stay in place after a save or an error.
**Clear search** shows the whole class again.

## Keyboard and small screens

With JavaScript enabled, Enter and Down move to the next student for the
same assessment, and Up moves to the previous one. Tab follows the fields
across a row. At 680 px or less the table becomes a card per student.
On some classes a [scroll hint](https://github.com/TugraDuygulu/gnosis/pull/97#pullrequestreview-6498121458)
can still appear even when the cards fit.

## When nothing is saved

Changed rows have a signed revision check with a two-hour limit. If a form
expires or the roster shifts, note any intended edits before using **Reload grades**.
Recheck names and values on the fresh page. Newly visible rows on a rejected
page can look blank or unsaved.

| Message | What happened | What to do |
| --- | --- | --- |
| "Nothing was saved on this page. Fix the highlighted cells and save again." | A score is above the maximum, negative or not a number. | Correct the highlighted cells and save again. Your other entries on the page stay filled in. |
| "Grades or course settings changed since you opened this page…" on a row | Someone else saved a grade, or an assessment changed, after you opened the page. | Note your entries, then select **Reload grades** and enter them again over the current values. |
| "The submitted grade fields do not match this roster page…" above the table | The class list changed, for example a student was added or renamed, so the page now holds different students. If your search no longer finds anyone, the message appears above "No students match". | Select **Reload grades**, find the students again and enter the grades again. |
| "Another save is in progress…" | Another save to the database was running at the same moment. | Reload grades and try again. |
| Bad Request (400) | A request had more than 1,000 fields. Check the number of assessments and whether the form is current. | Reload the grade book. Nothing was saved. |

## Grade-change history and Django Admin

Open **Grade-change history** from course evidence or the individual editor.
Administrators, coordinators, assigned instructors and legacy staff with
`core.view_grade` can inspect one enrollment at a time, newest first, 50
entries per page. Each entry shows the actor's current username, UTC time,
assessment, maximum at the time, old and new values, action and source.
The numeric formatting can vary. A recorded zero remains distinct from
**Ungraded**.

Native saves, confirmed CSV changes and Django Admin grade additions,
corrections and deletions (single or bulk) log each change in the same
transaction. A history failure rolls back the grade. Unchanged scores and
rejected writes add no entries. Django’s `admin.LogEntry` records have no
backfill. Database administrators can alter logs. Seeds, scripts and direct
SQL can bypass them.
[Deactivate former graders](academic_roles.md) to retain their entries.

In full Django Admin, a correction can change only the score. Clear a
misplaced score and enter it on the correct record. A stale correction
reopens the form with a warning. Review the current score before trying
again. Admin also rechecks the selected learner and assessment when adding
a grade and the selected records when confirming a deletion.

## Checking it with a large class

Emir's shared fixture (#52) builds a fictional 350-student class with two
assessments. That class opens in 7 pages of 50, and a page posts 151 fields.
The automated checks are in `core/test_gradebook_pages.py`. The
[10 December measurements](data/gradebook_2026-12-10/README.md) compare
statement counts, times and HTTP statuses before and after the pages.
