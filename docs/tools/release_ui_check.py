"""Release UI check (#55): every role's screens and flows on new fictional databases.

    python docs/tools/release_ui_check.py <new-directory> --axe <axe.min.js> [--channel msedge]
    python docs/tools/release_ui_check.py <new-directory> --prepare-only

A relative <new-directory> is taken from where you run the command. It must not exist yet, and
the tool refuses to migrate or seed any database file that already exists. --prepare-only stops
after creating the databases (their logins' password is not recoverable).

Creates <new-directory> with two disposable SQLite databases: the fictional pilot (seed_pilot,
one login per role, and PILOT331 with two students and no assessments) and #52's 350-student
fixture. The logins get a random password that is never printed or stored. Two local servers
run the current checkout; a Playwright browser then checks each page at 1366, 390 and 320 px
with axe-core (WCAG 2.2 AA and best practice), sideways scroll and console errors, and follows
each role's flows. Results go to <new-directory>/results.json, full-page screenshots to
<new-directory>/screens/ and the servers' request log to <new-directory>/servers.log. The exit
status is 1 if any check fails.

Needs Playwright for Python and a browser channel (`msedge` or `chrome`). If Playwright is not
in the project's virtual environment, run this file with the Python that has it and pass
`--django-python .venv/Scripts/python.exe` (or `.venv/bin/python`). Download axe-core
yourself, for example https://cdn.jsdelivr.net/npm/axe-core@4.10.2/axe.min.js (sha256
b511cd9dec01c76f4b2ad1723b66b6db37d4c2eb4ed199076e1829d9ee7b75e3 for 4.10.2).
"""
import argparse
from io import StringIO
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
WIDTHS = [(1366, 900), (390, 844), (320, 700)]
TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"]
ROLES = {"admin": "demo_admin", "coordinator": "demo_coordinator", "instructor": "demo_instructor",
         "student": "demo_student"}


def configure(path):
    sys.path.insert(0, str(ROOT))
    import django
    from django.conf import settings
    from config import settings as project

    config = {k: getattr(project, k) for k in dir(project) if k.isupper()}
    config["DATABASES"] = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": str(path)}}
    settings.configure(**config)
    django.setup()


def own_path(path):
    """Children run from the repository root, so a relative path would point into the checkout."""
    if not path.is_absolute():
        raise SystemExit(f"Refusing a relative database path: {path}")
    return path


def seed(kind, path):
    """Runs in a child process; the password arrives in the environment."""
    try:
        own_path(path).touch(mode=0o600, exist_ok=False)  # never migrate or seed an existing database
    except FileExistsError:
        raise SystemExit(f"Refusing an existing database: {path}") from None
    configure(path)
    from django.contrib.auth import get_user_model
    from django.contrib.auth.models import Group
    from django.core.management import call_command
    from django.db import transaction

    from core.access import COORDINATOR_GROUP
    from core.models import (Course, CourseCurriculum, CourseOffering, Enrollment, Instructor, POFramework,
                             Student)

    password = os.environ.pop("RELEASE_UI_PASSWORD")
    call_command("migrate", interactive=False, verbosity=0)
    users = get_user_model().objects
    with transaction.atomic():
        if kind == "large":
            from core.perf_fixture import build_fixture

            build_fixture(350)
            teacher = users.get(username="perf-instructor")
            teacher.set_password(password)
            teacher.save()
            return
        call_command("seed_pilot", stdout=StringIO())
        users.create_superuser("demo_admin", password=password)
        users.create_user("demo_coordinator", password=password).groups.add(
            Group.objects.get_or_create(name=COORDINATOR_GROUP)[0])
        own = CourseOffering.objects.get(course__code="PILOT311")
        other = CourseOffering.objects.get(course__code="PILOT321")
        other.instructor = Instructor.objects.create(full_name="Other Instructor", email="other@example.test")
        other.save(update_fields=["instructor"])
        own.instructor.user = users.create_user("demo_instructor", password=password)
        own.instructor.save(update_fields=["user"])
        student = Student.objects.get(student_number="PILOT001")
        student.user = users.create_user("demo_student", password=password)
        student.save(update_fields=["user"])
        users.create_user("demo_norole", password=password)
        # A class with active students and nothing to grade yet, for the overview's progress states.
        course = Course.objects.create(code="PILOT331", title="Pilot Seminar (no assessments yet)", credits=3)
        seminar = CourseOffering.objects.create(
            course=course, curriculum=CourseCurriculum.objects.create(course=course, version_number=1),
            instructor=own.instructor, po_framework=POFramework.objects.get(program__code="PILOT"),
            year=own.year, term=own.term, section=own.section)
        for enrollment in own.enrollments.all():
            Enrollment.objects.create(offering=seminar, student=enrollment.student)


def serve(path, port):
    configure(own_path(path).resolve(strict=True))
    from django.core.management import call_command

    call_command("runserver", f"127.0.0.1:{port}", use_reloader=False, verbosity=0)


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def wait_for(port, server):
    for _ in range(100):
        if server.poll() is not None:
            raise SystemExit(f"The server on port {port} stopped while starting.")
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.2)
    raise SystemExit(f"The server on port {port} did not start.")


class Run:
    def __init__(self, browser, axe, screens, password):
        self.browser, self.axe, self.screens, self.password = browser, axe, screens, password
        self.results, self.console = [], []

    def check(self, label, ok, detail=""):
        print(("PASS " if ok else "FAIL ") + label + (f"  [{detail}]" if detail and not ok else ""), flush=True)
        self.results.append({"check": label, "ok": bool(ok), **({"detail": detail} if detail and not ok else {})})

    def page(self, base, username=None):
        context = self.browser.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
        page = context.new_page()
        page.on("console", lambda m: m.type == "error" and self.console.append((page.url, m.text)))
        page.on("pageerror", lambda e: self.console.append((page.url, str(e))))
        page.on("dialog", lambda d: d.dismiss())
        page.goto(f"{base}/login/")
        if username:
            page.fill("#id_username", username)
            page.fill("#id_password", self.password)
            page.click("button[type=submit]")
            page.wait_for_load_state()
        return page

    def audit(self, page, name):
        findings = []
        for width, height in WIDTHS:
            page.set_viewport_size({"width": width, "height": height})
            page.wait_for_timeout(120)
            page.add_script_tag(content=self.axe)
            result = page.evaluate("tags => axe.run(document, {runOnly: {type: 'tag', values: tags}})", TAGS)
            for violation in result["violations"]:
                targets = "; ".join(str(node["target"]) for node in violation["nodes"][:3])
                findings.append(f"[{width}] axe {violation['impact']} {violation['id']}: {targets}")
            overflow = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            if overflow > 0:
                findings.append(f"[{width}] page scrolls sideways by {overflow}px")
            if width != 320:
                page.screenshot(path=str(self.screens / f"{name}-{width}.png"), full_page=True)
        page.set_viewport_size({"width": 1366, "height": 900})
        return findings

    def audited(self, page, label, name):
        findings = self.audit(page, name)
        self.check(f"{label}: axe and reflow clean at 1366/390/320", not findings, " | ".join(findings))


PAGES = {
    "admin": [("students", "/"), ("overview", "/overview/?framework=1"), ("courses", "/courses/"),
              ("student-detail", "/students/1/"), ("register", "/students/new/"), ("manage", "/manage/")],
    "coordinator": [("overview", "/overview/?framework=1"), ("overview-cohort", "/overview/?framework=1&offering=1"),
                    ("student-outcomes", "/students/1/frameworks/1/outcomes/"), ("roster", "/offerings/1/"),
                    ("class-report", "/offerings/1/report/"), ("history", "/enrollments/1/grades/history/"),
                    ("manage", "/manage/")],
    "instructor": [("my-courses", "/courses/"), ("roster", "/offerings/1/"), ("gradebook", "/offerings/1/grades/"),
                   ("grade-editor", "/enrollments/1/grades/"), ("course-evidence", "/enrollments/1/outcomes/"),
                   ("class-report", "/offerings/1/report/"), ("import", "/offerings/1/grades/import/")],
    "student": [("own-outcomes", "/students/1/frameworks/1/outcomes/"), ("own-course", "/enrollments/1/outcomes/")],
}
LANDING = {"admin": "/", "coordinator": "/", "instructor": "/courses/", "student": "/students/1/"}
SIDEBAR = {"admin": ["Overview", "Students", "Courses", "Register student", "Academic management"],
           "coordinator": ["Overview", "Students", "Courses", "Register student", "Academic management"],
           "instructor": ["My courses"], "student": ["My courses and outcomes"]}
# Pages the checks open to be refused; their 403/404 responses log "Failed to load resource".
REFUSED = {"/", "/offerings/2/grades/", "/students/2/frameworks/1/outcomes/", "/offerings/1/grades/",
           "/overview/?framework=1"}


def tab_from_top(page):
    """The skip link comes first, and each of the next stops shows a ring (a search box shows it on .search)."""
    page.locator("body").focus()
    page.keyboard.press("Tab")
    first = page.evaluate("document.activeElement.textContent.trim()")
    shown = []
    for _ in range(6):
        shown.append(page.evaluate("""() => { const e = document.activeElement, s = getComputedStyle(e);
            const box = e.closest('.search'), ring = box && getComputedStyle(box).boxShadow !== 'none';
            return (s.outlineStyle !== 'none' && parseFloat(s.outlineWidth) > 0) || s.boxShadow !== 'none' || ring; }"""))
        page.keyboard.press("Tab")
    return first == "Skip to content" and all(shown)


def progress(page):
    rows = page.locator(".side-col a.course").all()
    labels = {row.locator("b").first.inner_text(): (row.locator(".g").inner_text(),
                                                     "warn" in row.locator(".g").get_attribute("class")) for row in rows}
    return labels, page.locator(".fact").nth(1).locator(".d").inner_text().strip()


def checks(run, pilot, large):
    page = run.page(pilot)
    run.audited(page, "sign-in", "sign-in")
    page.fill("#id_username", "demo_norole")
    page.fill("#id_password", run.password)
    page.click("button[type=submit]")
    page.wait_for_load_state()
    run.check("a login with no academic role is told why, with no workspace",
              "isn’t linked to exactly one active Gnosis role" in page.inner_text("main")
              and page.locator("a.nav").count() == 0, page.url)
    run.audited(page, "no-role page", "no-role")
    page.context.close()

    for role, pages in PAGES.items():
        page = run.page(pilot, ROLES[role])
        run.check(f"{role}: lands on {LANDING[role]}", page.url == pilot + LANDING[role], page.url)
        items = [a.inner_text().strip() for a in page.locator("a.nav").all()]
        run.check(f"{role}: sidebar shows {', '.join(SIDEBAR[role])}", all(i in items for i in SIDEBAR[role])
                  and (role in ("admin", "coordinator") or len(items) == 1), str(items))
        run.check(f"{role}: Tab reaches 'Skip to content' first and focus stays visible", tab_from_top(page))
        for name, path in pages:
            response = page.goto(pilot + path)
            current = [a.inner_text().strip() for a in page.locator(".nav[aria-current]").all()]
            findings = run.audit(page, f"{role}-{name}")
            run.check(f"{role} {path}: 200, one marked section, axe/reflow clean",
                      response.status == 200 and len(current) == 1 and not findings,
                      f"status={response.status} current={current} " + " | ".join(findings))
        FLOWS[role](run, page, pilot)
        page.context.close()

    page = run.page(large, "perf-instructor")
    page.goto(large + "/offerings/1/grades/")
    run.check("large class: page 1 shows Students 1–50 of 350 and a pager",
              page.locator(".toolbar .count").inner_text().strip() == "Students 1–50 of 350"
              and page.locator("nav.pager a[aria-label='Page 7']").count() == 1)
    run.audited(page, "large class grade book", "large-gradebook")
    page.fill("#roster-query", "IŞIL")
    page.press("#roster-query", "Enter")
    page.wait_for_load_state()
    names = page.locator("table.gradebook tbody th b").all_inner_texts()
    run.check("large class: 'IŞIL' finds only Işıl students", bool(names) and all("Işıl" in n for n in names))
    page.context.close()

    unexpected = []
    for url, text in run.console:
        parts = urlsplit(url)
        where = parts.path + (f"?{parts.query}" if parts.query else "")
        if not (where in REFUSED and "Failed to load resource" in text and "status of 40" in text):
            unexpected.append(f"{url}: {text}")
    run.check("no console errors apart from the deliberate refusals", not unexpected, "; ".join(unexpected[:5]))


def admin_flows(run, page, base):
    # The overview's progress states: no assessments, a grade missing, and every grade in (a real 0 counts).
    page.goto(base + "/overview/?framework=1")
    labels, fact = progress(page)
    run.check("overview: PILOT331 reads 'No assessments' in the alert colour",
              labels.get("PILOT331") == ("No assessments", True), str(labels))
    run.check("overview: the summary names the class without assessments", "1 class has no assessments yet" in fact, fact)
    seminar = page.locator("#cohort-pick option", has_text="PILOT331").get_attribute("value")
    page.goto(base + f"/overview/?framework=1&offering={seminar}")
    labels, fact = progress(page)
    run.check("overview: PILOT331 on its own never says 'Done' or 'All grades are in'",
              fact == "PILOT331 has no assessments yet" and labels == {"PILOT331": ("No assessments", True)}
              and "All grades are in" not in page.inner_text(".main"), f"{fact} {labels}")
    # Enter every missing grade as a real 0; only the class without assessments is left.
    for offering in (1, 2):
        page.goto(base + f"/offerings/{offering}/grades/")
        for cell in page.locator("table.gradebook tbody input[data-max]").all():
            if not cell.input_value():
                cell.fill("0")
        page.click(".savebar button[type=submit]")
        page.wait_for_load_state()
    page.goto(base + "/overview/?framework=1")
    labels, fact = progress(page)
    run.check("overview: with every assessed class complete it still isn't 'All grades are in'",
              fact == "1 class has no assessments yet" and labels.get("PILOT311") == ("Done", False)
              and labels.get("PILOT321") == ("Done", False), f"{fact} {labels}")


def coordinator_flows(run, page, base):
    page.goto(base + "/overview/?framework=1")
    page.select_option("#cohort-pick", "1")
    page.click(".report-filter button[type=submit]")
    page.wait_for_load_state()
    run.check("coordinator: the Students picker narrows to one class",
              "offering=1" in page.url and "PILOT311 only" in page.inner_text(".side-col"))
    cell = page.locator(".heat a.cell").first
    cell.click()
    page.wait_for_load_state()
    target = page.evaluate("location.hash")
    run.check("coordinator: a heat-map cell opens that student's PO row",
              "/outcomes/" in page.url and bool(target) and page.locator(f"{target}[open]").count() == 1, page.url)
    page.goto(base + "/offerings/1/report/")
    with page.expect_download() as download:
        page.locator("a[href$='report.csv']").first.click()
    lines = Path(download.value.path()).read_text(encoding="utf-8-sig").splitlines()
    run.check("coordinator: the class report CSV downloads with a header row",
              len(lines) >= 3 and lines[0].count(",") >= 3, lines[0][:80] if lines else "empty")
    page.goto(base + "/admin/")
    run.check("coordinator: Django Admin is not offered", "/admin/login" in page.url, page.url)


def instructor_flows(run, page, base):
    page.goto(base + "/offerings/1/grades/")
    column = page.locator("table.gradebook tbody tr td:nth-of-type(1) input")
    column.nth(0).focus()
    page.keyboard.press("Enter")
    run.check("instructor: Enter moves down the column",
              page.evaluate("document.activeElement.name") == column.nth(1).get_attribute("name"))
    project = page.locator("table.gradebook tbody tr:nth-child(2) td:nth-of-type(2) input")
    project.fill("41" if project.input_value() != "41" else "42")
    run.check("instructor: the change is counted", "1 unsaved change" in page.inner_text("[data-pending]"))
    page.click(".savebar button[type=submit]")
    page.wait_for_load_state()
    run.check("instructor: the save is confirmed", "Grades saved for 1 student" in page.inner_text(".main"))
    history = page.locator("table.gradebook tbody tr:nth-child(2) th a").get_attribute("href").split("/")[2]
    page.goto(f"{base}/enrollments/{history}/grades/history/")
    text = page.inner_text(".main")
    run.check("instructor: grade history lists the change", "Project" in text and ("41" in text or "42" in text))
    run.audited(page, "grade history after a save", "instructor-history")
    page.goto(base + "/offerings/1/grades/import/")
    csv = b"student_number,assessment_id,score\nPILOT001,1,61.25\nPILOT002,1,70\nPILOT002,2,0\n"
    page.set_input_files("#id_file", files=[{"name": "grades.csv", "mimeType": "text/csv", "buffer": csv}])
    page.click("button:has-text('Preview import')")
    page.wait_for_load_state()
    run.audited(page, "import preview", "instructor-import-preview")
    confirm = page.locator("button:has-text('Import ')")
    run.check("instructor: the preview offers one confirm button", confirm.count() == 1)
    confirm.click()
    page.wait_for_load_state()
    run.check("instructor: the import returns to the grade book with a message",
              "/grades/" in page.url and page.locator(".notice-success").count() == 1, page.url)
    page.goto(base + "/offerings/1/grades/import/")
    page.set_input_files("#id_file", files=[{"name": "semicolons.csv", "mimeType": "text/csv",
                                             "buffer": b"student_number;assessment_id;score\nPILOT001;1;50\n"}])
    page.click("button:has-text('Preview import')")
    page.wait_for_load_state()
    run.check("instructor: a semicolon file is refused with 'Nothing was saved'",
              "Nothing was saved" in page.inner_text(".main"))
    run.audited(page, "import rejection", "instructor-import-rejected")
    refused = page.goto(base + "/offerings/2/grades/")
    run.check("instructor: another instructor's grade book is refused", refused.status in (403, 404), str(refused.status))


def student_flows(run, page, base):
    for path in ("/students/2/frameworks/1/outcomes/", "/offerings/1/grades/", "/overview/?framework=1"):
        refused = page.goto(base + path)
        run.check(f"student: {path} is refused", refused.status in (403, 404), str(refused.status))
    run.audited(page, "student refusal page", "student-refused")


FLOWS = {"admin": admin_flows, "coordinator": coordinator_flows, "instructor": instructor_flows,
         "student": student_flows}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path, help="a new directory for the databases and results")
    parser.add_argument("--axe", type=Path, help="axe-core's axe.min.js (required unless --prepare-only)")
    parser.add_argument("--channel", default="msedge", help="Playwright browser channel (default msedge)")
    parser.add_argument("--django-python", default=sys.executable,
                        help="the project's Python for the databases and servers, if Playwright lives elsewhere")
    parser.add_argument("--prepare-only", action="store_true",
                        help="create the two databases and stop, without a browser or servers")
    args = parser.parse_args()
    if not args.prepare_only and args.axe is None:
        parser.error("--axe is required")

    # Anchor the directory to the caller before any child runs from the repository root.
    directory = args.directory.resolve()
    directory.mkdir(mode=0o700)  # a new directory only
    databases = {kind: directory / f"{kind}.sqlite3" for kind in ("pilot", "large")}
    password = secrets.token_urlsafe(24)
    me = [args.django_python, str(Path(__file__).resolve())]
    env = {**os.environ, "PYTHONUTF8": "1"}
    for kind, database in databases.items():
        subprocess.run([*me, "_seed", kind, str(database)], cwd=ROOT, check=True,
                       env={**env, "RELEASE_UI_PASSWORD": password})
    if args.prepare_only:
        print(f"Created {', '.join(str(database) for database in databases.values())}")
        return
    from playwright.sync_api import sync_playwright

    axe = args.axe.read_text(encoding="utf-8")
    screens = directory / "screens"
    screens.mkdir()
    ports = {kind: free_port() for kind in databases}
    log = (directory / "servers.log").open("w", encoding="utf-8")
    servers = [subprocess.Popen([*me, "_serve", str(databases[kind]), str(port)], cwd=ROOT, env=env,
                                stdout=log, stderr=subprocess.STDOUT) for kind, port in ports.items()]
    try:
        for server, port in zip(servers, ports.values()):
            wait_for(port, server)
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel=args.channel)
            run = Run(browser, axe, screens, password)
            try:
                checks(run, f"http://127.0.0.1:{ports['pilot']}", f"http://127.0.0.1:{ports['large']}")
            finally:
                browser.close()
    finally:
        for server in servers:
            server.terminate()
            server.wait()
        log.close()
    failed = [r["check"] for r in run.results if not r["ok"]]
    (directory / "results.json").write_text(json.dumps(run.results, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(run.results) - len(failed)}/{len(run.results)} checks pass")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["_seed"]:
        seed(sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1:2] == ["_serve"]:
        serve(Path(sys.argv[2]), int(sys.argv[3]))
    else:
        main()
