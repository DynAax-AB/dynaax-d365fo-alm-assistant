# Contributing

Thanks for helping. Release advice is only useful if it's right, so every
change is checked by someone who ships F&O releases.

## Ways to help

- **Report a wrong answer.** Open an issue with a small made-up example (a
  file list, a commit list or a few log lines), what the answer said and
  what it should have said. Never paste customer code, real environment
  names or secrets.
- **Improve a note.** Sharpen what a change means at deployment, fix a
  failure pattern, or correct something that has changed in the product.
- **Add a pattern.** A change type, build failure or deployment failure the
  skill doesn't know. Open an issue first if it's large.
- **Add a sample.** A made-up file list, log or pipeline, with what a good
  answer must contain.

## Where things live

- `skills/alm-assistant/SKILL.md`: what the assistant does and in what order.
- `skills/alm-assistant/references/`:
  - `deployment-implications.md`: what each change type means at deployment
  - `build-failures.md`: why X++ builds fail
  - `deployment-failures.md`: why package deployments and database sync fail
  - `branching-and-pipelines.md`: branching options, pipelines and the UDE
  - `answer-templates.md`: the answer formats
- `skills/alm-assistant/scripts/`: two small read-only helpers.
  `group_changes.py` groups a file list and prints deployment flags;
  `first_error.py` finds the first real error in a log.

A failure pattern looks like this:

```markdown
### Missing model reference

**Looks like:** what the log shows.

**Why:** what causes it.

**Confirm:** read-only checks, with commands.

**Fix:** what to change, and where.
```

If you add a change type that the script should flag, add it to
`ELEMENT_TYPES` or the flag rules in `group_changes.py`, and to the table in
`deployment-implications.md`.

## Samples

Samples are in `samples/`. Each one starts with a line that says it is
synthetic, and has a section in `samples/expected-findings.md` (headed with
its file name) with **Must cover:** and **Must not:** lists. Use the made-up
models `ContosoCommon`, `ContosoWarehouse` and `ContosoSales` with the prefix
`CON`, and Microsoft demo companies such as `usmf`.

## Rules for content

- **Your own words.** Don't copy text from Microsoft Learn, blogs or books.
  Link to the source instead.
- **Read-only.** Nothing in the skill may tell the assistant to commit,
  push, merge, build, deploy or change data on its own.
- **No customer material.** Samples and examples are made up. No customer
  names, environment names, tenant IDs or real secrets, even fake-looking
  ones from a real system.
- **Say when you're not sure.** Leave a comment in the file:
  `<!-- REVIEW: what needs checking -->`.
- **No product promotion.** No links to paid products or services.

## Check your changes

With Python 3 installed:

```bash
python3 tests/check_skills.py
```

This checks the skill frontmatter and sections, the test questions, that
referenced files exist, that skills link only to Microsoft Learn, the
read-only git rule, that every sample has expected findings, and that the
scripts flag what the samples say they should. To also check that every link
still opens:

```bash
python3 tests/check_skills.py --online
```

The same checks run on every pull request.

## Review

The maintainer reviews every pull request and may run the samples through
the skill. When the notes have been checked, the skill's status changes to
`reviewed` and `checked-against` names the F&O version.
