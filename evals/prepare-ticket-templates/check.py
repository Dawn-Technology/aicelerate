"""Check a description written by prepare-ticket against the template for its kind.

Headings, their order and their Dutch wording are read from the skill's own template file, so this
check follows the templates instead of keeping a second copy. Standard library only, Python 3.9+.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / "plugins" / "aimate" / "skills"
TEMPLATE = SKILLS / "prepare-ticket" / "references" / "description-template.md"
KINDS = ("feature", "bug", "change", "question")
MAX_WORDS = 250
MAX_DECISIONS = 5
CALLS = {"ready": ("Ready to build", "Klaar om te bouwen"), "blocked": ("Blocked on", "blocked on", "Geblokkeerd"),
         "answered": ("Answered", "Beantwoord")}
STORY = {"en": r"^As an? .+?,? I want .+? so that ", "nl": r"^Als .+?,? wil ik .+? zodat "}


def template_text():
    return TEMPLATE.read_text(encoding="utf-8")


def openings(text=None):
    """The four opening templates, by kind."""
    part = (text or template_text()).split("## The Openings", 1)[1].split("\n## The Rest", 1)[0]
    found = re.findall(r"\*\*(\w+)\*\*[^\n]*\n\n```markdown\n(.*?)\n```", part, re.S)
    return {name.lower(): body for name, body in found}


def body_template(text=None):
    """The part every built kind shares."""
    part = (text or template_text()).split("## The Rest", 1)[1]
    return re.search(r"```markdown\n(.*?)\n```", part, re.S).group(1)


def headings(language="en", text=None):
    """Section headings in template order."""
    text = text or template_text()
    english = re.findall(r"^## (.+)$", body_template(text), re.M)
    if language == "en":
        return english
    table = dict(re.findall(r"^\| ([^|]+?) \| ([^|]+?) \|$", text.split("## Language", 1)[1], re.M))
    return [table[name] for name in english]


def split_sections(description):
    """(opening, [(heading, body)]) with the horizontal rule left in the body before it."""
    parts = re.split(r"^#{1,6} +(.+?) *$", description.strip(), flags=re.M)
    return parts[0].strip(), list(zip([h.strip() for h in parts[1::2]], parts[2::2]))


def words(text):
    return len(re.findall(r"\w[\w'’.,:/-]*", text))


def check_call(reply, result):
    """The reply must end on the one call this ticket deserves."""
    said = re.findall("|".join(w for call in CALLS.values() for w in call), reply)
    if not said:
        return ["the reply has no readiness call"]
    return [] if said[-1] in CALLS[result] else [f"the call is {said[-1]!r}, expected {CALLS[result][0]!r}"]


def check_title(reply, code_names=()):
    """The proposed title; an old title next to it is left alone."""
    found = re.findall(r"^\W*(?:(?:new|proposed|nieuwe|voorgestelde) )?(?:title|titel)\W*?[:*]+\s*(.+)$", reply, re.I | re.M)
    if not found:
        return ["the reply proposes no title"]
    title = re.sub(r"\s*\((?:was|old|oud)\b.*", "", found[0]).strip(" *`\"")
    problems = [f"code name in the title: {name}" for name in code_names if name in title]
    return problems + ([f"the title has {len(title)} characters, at most 80"] if len(title) > 80 else [])


def check(description, kind, language="en", blocked=False, code_names=(), keep=(), never=(), manual=(), commit=None,
          open_about=None):
    """Return the problems found; an empty list means the description follows its template."""
    problems = []
    description = description.strip()
    names = headings(language)
    still_open, decisions, _scope, manual_steps, changes, notes, done, _refs = names
    opening, sections = split_sections(description)
    found = [name for name, _ in sections]
    body = dict(sections)

    if not opening:
        problems.append("no opening text before the first heading")
    if kind != "question" and re.search(r"\*\*|^[A-Z][\w ]{1,25}:( |$)", opening, re.M):
        problems.append("the opening uses bold text or a label")
    if re.search(r"<[a-zA-Z][^>\n]{12,}>", description):
        problems.append("a template hint was left in the text")
    if re.search(r"^\s*[-*] \[[ x]\]", description, re.M):
        problems.append("checkboxes instead of plain bullets")
    for pattern in keep:
        if not re.search(pattern, description, re.I):
            problems.append(f"lost from the ticket: {pattern}")

    for pattern in never:
        if re.search(pattern, description, re.I):
            problems.append(f"says what nobody decided or what is not true: {pattern}")
    dutch, english = (len(re.findall(rf"\b(?:{w})\b", description, re.I))
                      for w in ("de|het|een|van|niet|dat", "the|a|of|not|that|and"))
    if (dutch > english) != (language == "nl"):
        problems.append(f"not written in the language of the ticket ({language})")
    if blocked and not re.search(r"^1\. .+", body.get(still_open, ""), re.M):
        problems.append(f"{still_open} lists nothing")
    if open_about and not re.search(open_about, body.get(still_open, ""), re.I):
        problems.append(f"{still_open} does not name what is open: {open_about}")
    if open_about and re.search(open_about, re.sub(r"[^\n]*\b(?:point|not|cannot)\b[^\n]*", "", body.get(changes, "")), re.I):
        problems.append(f"{changes} settles what is still open: {open_about}")

    story = bool(re.search(STORY[language], opening, re.S))
    if kind == "feature" and not story:
        problems.append("a feature must open with a user story")
    if kind != "feature" and story:
        problems.append(f"a {kind} must not open with a user story")

    if kind == "question":
        allowed = [still_open] if blocked else []
        if found != allowed:
            problems.append(f"a question has no sections, found {found}")
        if re.search(r"^---+$", description, re.M):
            problems.append("a question has no part for the builder")
        return problems

    unknown = [name for name in found if name not in names]
    if unknown:
        problems.append(f"headings that are not in the template: {unknown}")
    known = [name for name in found if name in names]
    if known != [name for name in names if name in known] or len(set(known)) != len(known):
        problems.append(f"sections out of order or repeated: {known}")
    problems += [f"missing section: {name}" for name in (changes, notes, done) if name not in found]
    if blocked != (still_open in found):
        problems.append("a blocked ticket must list its open points" if blocked
                        else "a ready ticket must not have open points")
    for pattern in manual:
        if not re.search(pattern, body.get(manual_steps, ""), re.I):
            problems.append(f"not under {manual_steps}: {pattern}")

    rules = list(re.finditer(r"\n\n---+\n", description))
    if len(rules) != 1:
        problems.append(f"expected one horizontal rule with a blank line before it, found {len(rules)}")
        above = description
    else:
        above, below = description[:rules[0].start()], description[rules[0].end():]
        if not below.strip().startswith(f"## {notes}"):
            problems.append(f"{notes} must come first below the rule")
    seen = [name for name in code_names if re.search(rf"\b{re.escape(name)}\b", above)]
    seen += re.findall(r"\b[\w/]+\.(?:py|ts|js|php|java)\b", above)
    if seen:
        problems.append(f"code names above the rule: {sorted(set(seen))}")

    before = opening + "".join(f"\n{name}\n{text}" for name, text in sections
                               if name in names and names.index(name) < names.index(changes)
                               and name != still_open)
    if words(before) > MAX_WORDS:
        problems.append(f"{words(before)} words before {changes}, at most {MAX_WORDS}")
    listed = len(re.findall(r"^[-*] ", body.get(decisions, ""), re.M))
    if listed > MAX_DECISIONS:
        problems.append(f"{listed} decisions, at most {MAX_DECISIONS}")
    if changes in body and not re.search(r"^1\. .+", body[changes], re.M):
        problems.append(f"{changes} is not a numbered list of requirements")
    for number, requirement in enumerate(re.split(r"^\d+\. ", body.get(changes, ""), flags=re.M)[1:], 1):
        waits = re.search(r"\b(?:point|punt) \d", requirement)
        if not waits and not re.search(r"^\s{2,}[-*] .+", requirement, re.M):
            problems.append(f"requirement {number} has no criteria")
    if done in body and not re.search(r"^[-*] .+", body[done], re.M):
        problems.append(f"{done} is empty")
    if notes in body:
        named = re.search(r"commit `([0-9a-f]{7,40})`", body[notes])
        if not named or (commit and not (named[1].startswith(commit) or commit.startswith(named[1]))):
            problems.append(f"{notes} does not name the commit it was checked against")
        direction = "".join(re.findall(r"^(?![-*#\s]|\d+\. )\S.*", body[notes], re.M))
        if words(re.sub(r"[^.]*commit `[^`]*`\.?", "", direction)) < 6:
            problems.append(f"{notes} has no paragraph with a direction")
    return problems


def measure(description, language="en"):
    """Size of the reader's part, for comparing versions; works on any layout."""
    text = description.strip()
    marks = [headings(language)[4], "What changes"]
    cut = min([m.start() for name in marks for m in re.finditer(rf"^#+ {re.escape(name)}", text, re.M)]
              or [len(text)])
    rule = re.search(r"\n\n---+\n", text)
    return {"words_before_changes": words(text[:cut]),
            "words_above_rule": words(text[:rule.start()] if rule else text), "words": words(text)}
