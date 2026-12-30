"""The four prepare-ticket templates, the checker for what the skill writes, and the handoff to implement-ticket."""

import json
import re
import sys
import unittest

from support import ROOT

sys.path.insert(0, str(ROOT / "evals" / "prepare-ticket-templates"))
import check  # noqa: E402

PREPARE = (check.SKILLS / "prepare-ticket" / "SKILL.md").read_text(encoding="utf-8")
IMPLEMENT = (check.SKILLS / "implement-ticket" / "SKILL.md").read_text(encoding="utf-8")
HANDOFF = (check.SKILLS / "prepare-ticket" / "references" / "handoff.md").read_text(encoding="utf-8")
OPENING = {
    "feature": "As a team lead, I want to export my reports, so that I need not ask finance. Only finance can today.\n\n"
               "Export a report as a team lead to check it.",
    "bug": "Exports stop at row 1,000 and nobody is told. Every row should be there.\n\n"
           "Export 1,001 rows: the last one is missing now, and is there once this is fixed.",
    "change": "The batch size is fixed, and the new database refuses it. Afterwards ops can set it. Files stay the same.\n\n"
              "Export a report with both sizes to check it.",
    "question": "Two reports use the old library: invoices and statements.\n\nThere is nothing to build here.",
}
REST = """

## Decisions to check

- Finance chose complete files over fast ones.

## Out of scope

- Old exports are not redone.

## Manual steps

- After the merge, ops sets the size to 200.

## What changes

1. An export has every row.
   - A report of 1,001 rows gives 1,001 rows.

---

## Implementation notes

Reading the next page in `src/export.py` until none is left would do it. Checked against commit `4f1c2ab`.

- The file layout stays the same.

## Definition of done

- Tests show a large export.
"""
OPEN = "\n\n## Still open, do not build yet\n\n1. Who may export? Finance decides."


def ticket(kind, rest=REST):
    return OPENING[kind] + ("" if kind == "question" else rest)


class TemplateFile(unittest.TestCase):
    def test_there_are_four_different_openings(self):
        found = check.openings()
        self.assertEqual(sorted(found), sorted(check.KINDS))
        self.assertEqual(len(set(found.values())), 4)

    def test_each_opening_asks_for_what_its_kind_needs(self):
        found = check.openings()
        self.assertRegex(found["feature"], r"As a <.+I want <.+so that <")
        self.assertRegex(found["bug"], r"(?s)What happens today.+What should happen instead.+see the bug now.+fixed")
        self.assertRegex(found["change"], r"(?s)outdated today.+after this change.+stays the same.+check that it works")
        self.assertRegex(found["question"], r"(?s)^<The answer first.+nothing to build")

    def test_openings_have_no_headings_or_labels(self):
        for kind, text in check.openings().items():
            self.assertNotRegex(text, r"(?m)^#|\*\*|^\w[\w ]*:", kind)

    def test_the_reader_part_comes_before_the_requirements_and_the_builder_part_below_the_rule(self):
        self.assertEqual(check.headings(), [
            "Still open, do not build yet", "Decisions to check", "Out of scope", "Manual steps", "What changes",
            "Implementation notes", "Definition of done", "References"])
        above, below = check.body_template().split("\n---\n")
        self.assertIn("## What changes", above)
        self.assertIn("## Implementation notes", below)

    def test_every_heading_has_a_dutch_version(self):
        self.assertEqual(len(check.headings("nl")), len(check.headings()))
        self.assertEqual(check.headings("nl")[0], "Nog open, nog niet bouwen")

    def test_the_limits_in_the_template_are_the_ones_checked(self):
        self.assertIn(f"At most {check.MAX_WORDS} words before What changes", check.template_text())
        self.assertIn("At most five entries under Decisions to check", check.template_text())

    def test_the_worked_example_follows_the_bug_template(self):
        example = check.template_text().split("## Example: a Bug", 1)[1]
        text = re.search(r"```markdown\n(.*?)\n```", example, re.S).group(1)
        self.assertEqual(check.check(text, "bug", code_names=["PayoutCalculator"]), [])


class Handoff(unittest.TestCase):
    """Both skills follow one set of rules, kept in one file."""

    def test_both_skills_read_the_handoff_before_they_need_it(self):
        self.assertIn("Read the handoff first", PREPARE)
        self.assertIn("(../prepare-ticket/references/handoff.md). Read it before stage 2", IMPLEMENT)

    def test_the_blocked_heading_in_the_handoff_is_the_one_the_template_writes(self):
        for language in ("en", "nl"):
            self.assertIn(f'"{check.headings(language)[0]}"', HANDOFF)

    def test_what_binds_the_builder_names_every_section_the_template_has_for_them(self):
        binds = HANDOFF.split("## What Binds the Builder", 1)[1].split("\n---\n", 1)[0]
        for name in check.headings()[1:7]:
            self.assertIn(name, binds)

    def test_the_shared_rules_are_not_repeated_in_either_skill(self):
        for rule in ("A decision** nobody has made", "Who may decide", "A small choice is not an open point"):
            self.assertEqual(HANDOFF.count(rule), 1, rule)
            self.assertNotIn(rule, PREPARE)
            self.assertNotIn(rule, IMPLEMENT)

    def test_implement_stops_on_an_open_point_before_it_isolates(self):
        stops = IMPLEMENT.split("**Stop early in exactly five cases**", 1)[1].split("\nAnything else", 1)[0]
        self.assertEqual(len(re.findall(r"^- ", stops, re.M)), 5)
        self.assertRegex(stops, r"- The ticket has an open point")
        stage = IMPLEMENT.split("## Stage 2", 1)[1].split("## Stage 3", 1)[0]
        self.assertRegex(stage, r"\| An open point[^|]*\| \[Send it back\]")
        self.assertIn("Build nothing", stage)
        self.assertNotIn("worktree add", IMPLEMENT.split("## Stage 4", 1)[0])


class Checker(unittest.TestCase):
    def assertProblem(self, text, kind, part, **options):
        problems = check.check(text, kind, **options)
        self.assertTrue(any(part in p for p in problems), f"{part!r} not in {problems}")

    def test_a_good_ticket_of_each_kind_passes(self):
        for kind in check.KINDS:
            self.assertEqual(check.check(ticket(kind), kind), [], kind)

    def test_a_dutch_ticket_needs_dutch_headings_and_dutch_text(self):
        renamed = ticket("bug")
        for english, dutch in zip(check.headings(), check.headings("nl")):
            renamed = renamed.replace(f"## {english}\n", f"## {dutch}\n")
        self.assertProblem(renamed, "bug", "language of the ticket", language="nl")
        padded = renamed + "- Het is niet zo dat de export van het rapport een deel van de regels mist, en dat het " \
                           "niet te zien is, van het begin van de maand tot het einde van de maand.\n"
        self.assertEqual(check.check(padded, "bug", language="nl"), [])
        self.assertProblem(ticket("bug"), "bug", "not in the template", language="nl")

    def test_a_claim_nobody_made_and_an_empty_open_list_are_reported(self):
        self.assertProblem(ticket("bug"), "bug", "nobody decided", never=["Finance chose"])
        empty = "\n\n## Still open, do not build yet\n" + REST
        self.assertProblem(ticket("bug", empty), "bug", "lists nothing", blocked=True)

    def test_a_question_may_open_with_a_list(self):
        self.assertEqual(check.check("We show four settings:\n\n- the name\n\nThere is nothing to build.", "question"), [])

    def test_the_last_call_in_the_reply_counts(self):
        self.assertEqual(check.check_call("Was Blocked on x. **Ready to build**", "ready"), [])
        self.assertTrue(check.check_call("**Blocked on** everything", "ready"))
        self.assertEqual(check.check_call("**Klaar om te bouwen**", "ready"), [])
        self.assertTrue(check.check_call("Done.", "ready"))

    def test_the_title_is_short_and_has_no_code_names(self):
        good = "**Old title:** Refactor ExportService\n**New title:** Give finance every row in an export"
        self.assertEqual(check.check_title(good, ["ExportService"]), [])
        self.assertEqual(check.check_title("**Titel:** Zet alle regels in elke export (was: \"" + "x" * 80 + "\")"), [])
        self.assertTrue(check.check_title("**Title:** Fix ExportService", ["ExportService"]))
        self.assertTrue(check.check_title("**Title:** " + "x" * 81))
        self.assertTrue(check.check_title("Done."))

    def test_the_real_open_point_must_be_listed_and_not_settled(self):
        self.assertEqual(check.check(ticket("bug", OPEN + REST), "bug", blocked=True, open_about="who may"), [])
        self.assertProblem(ticket("bug", OPEN + REST), "bug", "does not name what is open", blocked=True, open_about="colour")
        settled = OPEN + REST.replace("An export has every row", "Who may export: everyone")
        self.assertProblem(ticket("bug", settled), "bug", "settles what is still open", blocked=True, open_about="who may")

    def test_only_a_feature_opens_with_a_user_story(self):
        self.assertProblem(ticket("bug"), "feature", "user story")
        self.assertProblem(ticket("feature"), "bug", "user story")
        self.assertProblem(ticket("feature"), "change", "user story")

    def test_a_question_is_not_dressed_up_as_work(self):
        self.assertProblem(OPENING["question"] + REST, "question", "no sections")

    def test_the_old_layout_fails(self):
        old = "## Why\n\nMoney is lost.\n\n## Goal\n\nNo loss.\n\n**How to check:** look.\n\n## What changes\n\n" \
              "### 1. Fix\n\n- [ ] Given a, when b, then c.\n\n## Definition of done\n\n- [ ] Tests\n"
        for part in ("no opening", "not in the template", "checkboxes", "Implementation notes"):
            self.assertProblem(old, "bug", part)

    def test_open_points_belong_only_on_a_blocked_ticket_and_come_first(self):
        blocked = ticket("bug", OPEN + REST)
        self.assertEqual(check.check(blocked, "bug", blocked=True), [])
        self.assertProblem(blocked, "bug", "must not have open points")
        self.assertProblem(ticket("bug"), "bug", "must list its open points", blocked=True)
        late = ticket("bug", REST.replace("\n## What changes", OPEN + "\n\n## What changes"))
        self.assertProblem(late, "bug", "out of order", blocked=True)

    def test_length_limits(self):
        self.assertProblem("word " * 251 + REST, "bug", "words before")
        many = REST.replace("- Finance chose", "- One.\n- Two.\n- Three.\n- Four.\n- Five.\n- Finance chose")
        self.assertProblem(ticket("bug", many), "bug", "6 decisions")

    def test_code_names_stay_below_the_rule(self):
        self.assertEqual(check.check(ticket("bug"), "bug", code_names=["src/export.py"]), [])
        self.assertProblem(ticket("bug").replace("An export has", "ExportService has"), "bug", "code names",
                           code_names=["ExportService"])
        self.assertProblem(ticket("bug").replace("An export has", "src/export.py has"), "bug", "code names")

    def test_lost_facts_and_misplaced_manual_steps_are_reported(self):
        self.assertProblem(ticket("bug"), "bug", "lost from the ticket", keep=["10 seconds"])
        self.assertProblem(ticket("bug", REST.replace("ops sets the size to 200", "x")), "bug", "not under",
                           manual=["200"])

    def test_the_builder_gets_a_direction_and_the_requirements_have_criteria(self):
        bare = REST.replace("Reading the next page in `src/export.py` until none is left would do it. Checked against commit `4f1c2ab`.\n\n", "")
        self.assertProblem(ticket("bug", bare), "bug", "no paragraph")
        unnamed = REST.replace(" Checked against commit `4f1c2ab`.", "")
        self.assertProblem(ticket("bug", unnamed), "bug", "does not name the commit")
        self.assertProblem(ticket("bug"), "bug", "does not name the commit", commit="abc1234")
        flat = REST.replace("   - A report of 1,001 rows gives 1,001 rows.\n", "")
        self.assertProblem(ticket("bug", flat), "bug", "no criteria")
        two = REST.replace("\n---\n", "2. Nobody notices.\n\n---\n")
        self.assertProblem(ticket("bug", two), "bug", "requirement 2 has no criteria")
        only = REST.replace("Reading the next page in `src/export.py` until none is left would do it. ", "")
        self.assertProblem(ticket("bug", only), "bug", "no paragraph")
        self.assertProblem(ticket("bug", REST.replace("- Tests show a large export.\n", "")), "bug", "is empty")


class LiveCases(unittest.TestCase):
    def test_the_live_cases_cover_every_kind_dutch_and_a_blocked_ticket(self):
        cases = json.loads((ROOT / "evals/prepare-ticket-templates/cases.json").read_text(encoding="utf-8"))["cases"]
        self.assertEqual({c["kind"] for c in cases}, set(check.KINDS))
        self.assertIn("nl", {c["language"] for c in cases})
        self.assertIn(True, {c["blocked"] for c in cases})
        self.assertEqual(len({c["id"] for c in cases}), len(cases))


if __name__ == "__main__":
    unittest.main()
