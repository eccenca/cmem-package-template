#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Validate both skill maps, .claude/skill-map.json and .claude/skill-map.custom.json.

The skill check hook (.claude/hooks/skill-check.py) reminds a session of the skill that
covers a file when the file is edited. A project adds rules for its own files and skills
in .claude/skill-map.custom.json. The hook skips a rule it cannot use and says so only in
the session that hits it, so a typo here would quietly take that rule's reminders away.
This names every problem before the package goes anywhere.

The template's own map is checked too. A `copier update` can leave a conflict inside
.claude/skill-map.json, and the hook then drops *every* rule the template ships - saying so
only as one line of session context, while the checks still pass. One difference: a rule of
the template's may name a skill the package does not have, which is what keeps one shared map
valid for a vocabulary package, so only the project's own map is held to that.

    check_skill_map.py <project-root>

Silent when the map is fine or absent; on a problem it prints each one and exits 1.
Checked: the file is JSON with a "rules" list; each rule names a skill, and "paths",
"content" and "exclude" are lists of strings; each content pattern is a regular
expression; each named skill exists in .claude/skills/ (a rule for a skill the project
does not have reminds of nothing); and the optional top-level "exclude", which takes a
file out of every rule including the template's, is a list of globs.
"""

import json
import re
import sys
from pathlib import Path

TEMPLATE_MAP = Path(".claude") / "skill-map.json"
CUSTOM_MAP = Path(".claude") / "skill-map.custom.json"
SKILLS = Path(".claude") / "skills"


def problems(root: Path, relative: Path = CUSTOM_MAP, require_skill: bool = True) -> list[str]:
    path = root / relative
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"{relative} does not parse: {error}"]
    rules = data.get("rules") if isinstance(data, dict) else None
    if not isinstance(rules, list):
        return [f'{relative} must be an object with a "rules" list']
    found = []
    excluded = data.get("exclude", [])
    if not isinstance(excluded, list) or not all(isinstance(g, str) for g in excluded):
        found.append(f'{relative}: the top-level "exclude" must be a list of glob strings')
    for number, rule in enumerate(rules, 1):
        where = f"{relative} rule {number}"
        if not isinstance(rule, dict) or not isinstance(rule.get("skill"), str) or not rule["skill"]:
            found.append(f'{where}: a rule is an object with a "skill" name')
            continue
        for key in ("paths", "content", "exclude"):
            value = rule.get(key, [])
            if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                found.append(f'{where} ({rule["skill"]}): "{key}" must be a list of strings')
        for pattern in rule.get("content", []) if isinstance(rule.get("content"), list) else []:
            try:
                re.compile(pattern)
            except (re.error, TypeError) as error:
                found.append(f"{where} ({rule['skill']}): content pattern {pattern!r} is not a regular expression ({error})")
        if require_skill and not (root / SKILLS / rule["skill"] / "SKILL.md").is_file():
            found.append(f"{where}: skill {rule['skill']!r} has no {SKILLS}/{rule['skill']}/SKILL.md")
        if not rule.get("paths") and not rule.get("content"):
            found.append(f"{where} ({rule['skill']}): no \"paths\" and no \"content\", so it never applies")
    return found


def main() -> int:
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit(__doc__)
    root = Path(sys.argv[1])
    # The template's map may name a skill this package type does not ship - that rule is simply
    # skipped by the hook - so only the project's own map is held to the skill-exists rule.
    found = problems(root, TEMPLATE_MAP, require_skill=False) + problems(root, CUSTOM_MAP)
    for problem in found:
        print(f"FAIL: {problem}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
