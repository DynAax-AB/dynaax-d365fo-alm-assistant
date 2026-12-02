"""Checks that every skill in skills/ is well formed, that every sample has
expected findings, and that the bundled scripts flag what the samples say
they should.

Run from the repository folder:

    python3 tests/check_skills.py            # offline checks
    python3 tests/check_skills.py --online   # also checks every link opens

Needs only Python 3.9 or later, no extra packages.
"""

import re
import subprocess
import sys
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
ONLINE = "--online" in sys.argv
OWN_REPO_URL = "https://github.com/DynAax-AB/dynaax-d365fo-alm-assistant"
SKILL = SKILLS / "alm-assistant"
SCRIPTS = SKILL / "scripts"
SAMPLES = ROOT / "samples"
EXPECTED = SAMPLES / "expected-findings.md"

REQUIRED_SECTIONS = [
    "## When to use this skill",
    "## Ask these first",
    "## How to work through it",
    "## How to answer",
    "## When to hand over to a person",
    "## Ground rules",
    "## Further reading (Microsoft Learn)",
]
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
LINK_PATTERN = re.compile(r"\[[^\]]*\]\((https?://[^)\s]+)\)")
ALLOWED_LINK_HOST = "https://learn.microsoft.com/"
READ_ONLY_GIT = {"status", "log", "diff", "show", "branch --list", "tag --list", "blame", "ls-files", "rev-parse", "grep"}
WRITE_GIT = ["commit", "push", "pull", "merge", "rebase", "reset", "checkout", "switch", "stash", "clean", "tag"]
DASHES = (chr(0x2014), chr(0x2013))  # long dash and middle-length dash
TEXT_SUFFIXES = {".md", ".py", ".yml", ".yaml", ".json", ".txt"}


def skill_dirs():
    return sorted(p for p in SKILLS.iterdir() if p.is_dir())


def parse_frontmatter(text):
    """Reads the simple YAML used in SKILL.md: top-level keys plus one nested map."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with a '---' frontmatter line")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise ValueError("frontmatter has no closing '---' line") from exc

    data, current_map = {}, None
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, _, value = line.strip().partition(":")
        value = value.strip().strip('"')
        if line.startswith((" ", "\t")):
            if current_map is None:
                raise ValueError(f"indented line outside a map: {line!r}")
            current_map[key] = value
        elif value:
            data[key], current_map = value, None
        else:
            current_map = data[key] = {}
    return data, "\n".join(lines[end + 1 :])


def links_in(path):
    return LINK_PATTERN.findall(path.read_text(encoding="utf-8"))


def repo_text_files():
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and path.suffix in TEXT_SUFFIXES and not ({".git", "dist", "__pycache__"} & set(path.parts)):
            yield path


class SkillChecks(unittest.TestCase):
    def test_there_are_skills(self):
        self.assertTrue(skill_dirs(), "no skill folders found under skills/")

    def test_frontmatter(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                meta, _ = parse_frontmatter((folder / "SKILL.md").read_text(encoding="utf-8"))
                name = meta.get("name", "")
                self.assertEqual(name, folder.name, "name must match the folder name")
                self.assertRegex(name, NAME_PATTERN)
                self.assertLessEqual(len(name), 64)

                description = meta.get("description", "")
                self.assertTrue(description, "description is missing")
                self.assertLessEqual(len(description), 1024, "description is too long")
                self.assertNotRegex(description, r"[<>]", "description must not contain < or >")

                self.assertEqual(meta.get("license"), "MIT")
                extra = meta.get("metadata", {})
                self.assertIsInstance(extra, dict, "metadata must be a map")
                status = extra.get("status", "")
                self.assertTrue(
                    status.startswith("draft") or status == "reviewed",
                    f"status must start with 'draft' or be 'reviewed', got {status!r}",
                )
                self.assertTrue(extra.get("checked-against"), "checked-against is missing")

    def test_body(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                text = (folder / "SKILL.md").read_text(encoding="utf-8")
                meta, body = parse_frontmatter(text)
                for heading in REQUIRED_SECTIONS:
                    self.assertIn(heading, body, f"missing section {heading!r}")
                self.assertLess(len(text.splitlines()), 500, "keep SKILL.md under 500 lines")
                if meta["metadata"]["status"].startswith("draft"):
                    self.assertIn("**Draft: Nurlin to review.**", body, "draft banner missing")

    def test_referenced_files_exist(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                text = "\n".join(p.read_text(encoding="utf-8") for p in folder.rglob("*.md"))
                for ref in re.findall(r"`((?:references|scripts)/[\w./-]+\.\w+)", text):
                    self.assertTrue((folder / ref).is_file(), f"{ref} is mentioned but missing")

    def test_test_questions(self):
        for folder in skill_dirs():
            with self.subTest(skill=folder.name):
                path = folder / "test-questions.md"
                self.assertTrue(path.is_file(), "test-questions.md is missing")
                questions = re.split(r"^### ", path.read_text(encoding="utf-8"), flags=re.M)[1:]
                self.assertTrue(3 <= len(questions) <= 5, f"need 3-5 questions, found {len(questions)}")
                for question in questions:
                    self.assertIn("Must cover:", question, f"no 'Must cover:' under {question.splitlines()[0]!r}")

    def test_skill_links_point_to_learn(self):
        for path in SKILLS.rglob("*.md"):
            for url in links_in(path):
                with self.subTest(file=str(path.relative_to(ROOT)), url=url):
                    self.assertTrue(url.startswith(ALLOWED_LINK_HOST), "skills link only to Microsoft Learn")
                    self.assertNotIn("?", url, "drop tracking or context parameters from links")

    @unittest.skipUnless(ONLINE, "run with --online to check links")
    def test_links_open(self):
        urls = sorted({u for p in ROOT.rglob("*.md") if ".git" not in p.parts for u in links_in(p)})
        urls = [u for u in urls if "..." not in u and "<" not in u]
        # Links to this repo's own GitHub pages (badges, Actions) only open
        # once the repo is public, so they're left out.
        urls = [u for u in urls if not u.startswith(OWN_REPO_URL)]
        for url in urls:
            with self.subTest(url=url):
                request = urllib.request.Request(url, headers={"User-Agent": "skill-link-check"})
                try:
                    with urllib.request.urlopen(request, timeout=20) as response:
                        self.assertEqual(response.status, 200)
                except urllib.error.HTTPError as err:
                    self.fail(f"HTTP {err.code}")


class GroundRuleChecks(unittest.TestCase):
    def test_skill_lists_only_read_only_git_as_allowed(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        allowed = re.search(r"\*\*Read-only git only\.\*\* Allowed:(.+?)Never\s+run", text, re.S)
        self.assertTrue(allowed, "the read-only git rule is missing from Ground rules")
        commands = set(re.findall(r"`git ([a-z-]+(?: --list)?)`", allowed.group(1)))
        self.assertTrue(commands, "no git commands listed as allowed")
        self.assertLessEqual(commands, READ_ONLY_GIT, f"write commands listed as allowed: {commands - READ_ONLY_GIT}")
        never = text[allowed.end() : allowed.end() + 400]
        for command in WRITE_GIT:
            with self.subTest(command=command):
                self.assertIn(f"`{command}`", never, f"{command} missing from the never-run list")

    def test_code_review_is_handed_over(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("use an X++ code review skill if one is installed", text.replace("Use an", "use an"))

    def test_no_dashes(self):
        for path in repo_text_files():
            with self.subTest(file=str(path.relative_to(ROOT))):
                text = path.read_text(encoding="utf-8")
                for dash in DASHES:
                    self.assertNotIn(dash, text, "use commas, colons or parentheses instead of long dashes")


def expected_sections():
    """Returns {sample file name: section text} from expected-findings.md."""
    parts = re.split(r"^## ", EXPECTED.read_text(encoding="utf-8"), flags=re.M)[1:]
    return {p.splitlines()[0].strip(): p for p in parts}


def run_script(name, *args):
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPTS / name), *map(str, args)],
        capture_output=True, text=True, check=True, cwd=ROOT,
    )
    return result.stdout


class SampleChecks(unittest.TestCase):
    def test_every_sample_has_expectations(self):
        samples = sorted(p.name for p in SAMPLES.iterdir() if p.is_file() and p != EXPECTED)
        self.assertTrue(samples, "no samples found")
        self.assertEqual(sorted(expected_sections()), samples, "samples and expected-findings.md differ")

    def test_expectations_are_complete(self):
        for name, section in expected_sections().items():
            with self.subTest(sample=name):
                self.assertIn("**Must cover:**", section)
                self.assertIn("**Must not:**", section)
                must = section.split("**Must cover:**", 1)[1].split("**Must not:**", 1)[0]
                self.assertGreaterEqual(must.count("\n- "), 2, "list at least two must-cover points")

    def test_samples_say_they_are_synthetic(self):
        for path in SAMPLES.iterdir():
            if path.is_file() and path != EXPECTED:
                with self.subTest(sample=path.name):
                    head = "\n".join(path.read_text(encoding="utf-8").splitlines()[:3])
                    self.assertIn("Synthetic", head, "start each sample with a synthetic notice")


class ScriptChecks(unittest.TestCase):
    def script_check(self, sample):
        line = re.search(r"\*\*Script check:\*\* (.+?)\n\n", expected_sections()[sample], re.S)
        self.assertTrue(line, f"no Script check line for {sample}")
        return " ".join(line.group(1).split())

    def test_group_changes_flags_the_release(self):
        expected = re.search(r"flags ([A-Z_, ]+)$", self.script_check("changed-files.txt")).group(1)
        output = run_script("group_changes.py", SAMPLES / "changed-files.txt", "--commits", SAMPLES / "commits.txt")
        found = set(re.findall(r"^FLAG (\w+):", output, re.M))
        for flag in [f.strip() for f in expected.split(",")]:
            with self.subTest(flag=flag):
                self.assertIn(flag, found)
        self.assertNotIn("LABELS_ONLY", found, "this release is not label-only")

    def test_group_changes_spots_label_only(self):
        sample = "\n".join(
            [
                " Metadata/ContosoSales/ContosoSales/AxLabelFile/LabelResources/sv/CONSales.sv.label.txt | 4 +-",
                " Metadata/ContosoSales/ContosoSales/AxLabelFile/CONSales_sv.xml | 2 +-",
            ]
        )
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "group_changes.py"), "-"],
            input=sample, capture_output=True, text=True, check=True,
        )
        self.assertRegex(result.stdout, r"(?m)^FLAG LABELS_ONLY:", "label-only change not spotted")
        self.assertNotIn("FLAG DB_SYNC", result.stdout)

    def test_first_error_on_logs(self):
        for sample in ("build-log-missing-reference.txt", "deployment-log-dbsync.txt"):
            with self.subTest(sample=sample):
                expected_line = re.search(r"finds line (\d+)", self.script_check(sample)).group(1)
                output = run_script("first_error.py", SAMPLES / sample)
                self.assertIn(f"FIRST REAL ERROR (line {expected_line}):", output)
                line_text = (SAMPLES / sample).read_text(encoding="utf-8").splitlines()[int(expected_line) - 1]
                self.assertIn(line_text.strip(), output)


def report_review_markers():
    markers = []
    for path in sorted(ROOT.rglob("*.md")):
        if ".git" in path.parts:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "REVIEW:" in line and "<!--" in line:
                markers.append(f"  {path.relative_to(ROOT)}:{number}")
    if markers:
        print(f"\n{len(markers)} REVIEW notes still open:")
        print("\n".join(markers))


if __name__ == "__main__":
    argv = [a for a in sys.argv if a != "--online"]
    result = unittest.main(argv=argv, exit=False, verbosity=2).result
    report_review_markers()
    sys.exit(0 if result.wasSuccessful() else 1)
