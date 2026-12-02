# D365 F&O ALM assistant

[![Check skills](https://github.com/DynAax-AB/dynaax-d365fo-alm-assistant/actions/workflows/check.yml/badge.svg)](https://github.com/DynAax-AB/dynaax-d365fo-alm-assistant/actions/workflows/check.yml)
![Status: draft for review](https://img.shields.io/badge/status-draft%20for%20review-orange)
![Read-only git](https://img.shields.io/badge/git-read--only-0d9488)
[![Works with Claude and Copilot Studio](https://img.shields.io/badge/works%20with-Claude%20%C2%B7%20Copilot%20Studio-8A2BE2)](docs/install.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**What's in this release, and what will deploying it break?**

A free AI skill for Dynamics 365 Finance and Supply Chain Management (F&O)
developers, leads and release managers. Give it two tags, two branches or a
pull request, and it tells you what changed, in business words and in
technical ones, and what deploying it needs. Paste a failed build or
deployment log, and it finds the first real error and explains it.

> **Status: draft.** The notes are waiting for review by an experienced F&O
> release manager before the first release. Use the answers as a first
> draft for a person to check, not a sign-off.

## What problem this solves

Release day in an F&O project often goes like this: someone reads 40 commit
messages, guesses what they mean for users, and finds out during the
deployment that a new unique index doesn't fit the data, that a removed
entity field broke an integration, or that last month's batch jobs can't read
their saved parameters any more.

And when a build fails, the log ends with "Build FAILED" and "exited with
code 1", while the real cause is 30 lines higher, under a pile of follow-on
errors.

This skill teaches an AI assistant what each kind of F&O change means at
deployment, how to read X++ build and deployment logs, and how to write
release notes that business users understand.

It only reads. It uses read-only git commands, never commits, pushes or
merges on its own, never builds or deploys, and never prints tokens it finds.

## How it works

```mermaid
flowchart LR
    lead["🧑‍💻 <b>Developer, lead or<br/>release manager</b><br/>has a release to ship"]
    evidence["📄 <b>The evidence</b><br/>git log and diff,<br/>a build or deployment log,<br/>a pipeline file"]
    ai["🤖 <b>AI assistant</b><br/>Claude, Claude Code<br/>or Copilot Studio"]
    skill["🧩 <b>alm-assistant</b><br/>deployment implications,<br/>build and deployment failures,<br/>branching trade-offs"]
    answer["📝 <b>Answer</b><br/>release notes, deployment<br/>checklist, first real error<br/>and the fix"]
    owner["🧑‍💼 <b>Release owner</b><br/>decides and deploys"]

    lead --> evidence --> ai
    skill -- "loaded for<br/>ALM questions" --> ai
    ai --> answer
    answer --> owner

    classDef people fill:#fce7f3,stroke:#db2777,stroke-width:2px,color:#0f172a
    classDef input fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#0f172a
    classDef ai fill:#dbeafe,stroke:#2563eb,stroke-width:2px,color:#0f172a
    classDef skill fill:#ede9fe,stroke:#7c3aed,stroke-width:2px,color:#0f172a
    classDef output fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#0f172a
    class lead,owner people
    class evidence input
    class ai ai
    class skill skill
    class answer output
```

The skill is instructions, reference notes and two small read-only Python
scripts. It never connects to F&O, Lifecycle Services or Azure DevOps by
itself. In Claude Code, the assistant reads your local clone with read-only
git commands.

## What it does

| Ask | You get |
|---|---|
| "What changed between 2026.10 and 2026.11?" | Changes grouped by area and element type, with the deployment impact of each |
| "Draft release notes" | Business-language notes, a technical appendix and a deployment checklist |
| "Summarize this pull request" | Title, purpose, changed elements, deployment notes, risks, test evidence to expect |
| "Why did the build fail?" | The first real error quoted, the likely cause, how to confirm it, the fix |
| "Why did the deployment fail?" | The same, for package deployments and database sync |
| "Review our branching or pipeline" | Options with trade-offs, and pipeline problems worth fixing |

What it flags at deployment:

| Change | What it means |
|---|---|
| Tables, table extensions, EDTs, views, entities | Database synchronization |
| A new unique index on a table with data | Sync fails on duplicates: check data first |
| Data entities and staging tables | Entity list refresh; integrations may need remapping; removed fields break them |
| Roles, duties, privileges, menu items | Role assignment and segregation of duties review |
| Data contracts, `pack`/`unpack`, `#CurrentVersion` | Saved batch jobs may hold stale parameters |
| Label files only | Low risk |
| Model descriptors and new packages | Build order and packaging |

The full notes are in [skills/alm-assistant/references/](skills/alm-assistant/references/).

For a review of the X++ code itself, use the free companion skill
[dynaax-d365fo-xpp-review](https://github.com/DynAax-AB/dynaax-d365fo-xpp-review).

## Example

A real answer from Claude following the draft skill, for the
release in [samples/changed-files.txt](samples/changed-files.txt) and
[samples/commits.txt](samples/commits.txt):

![Claude drafting release notes and a deployment checklist for an F&O release](docs/images/example-release-impact.png)

## Try it on the samples

[samples/](samples/) has a made-up release (a file list and its commits), a
failed build log, a failed database sync log and a pipeline file.
[expected-findings.md](samples/expected-findings.md) lists what a good answer
must contain for each, and what it must not do. Everything in it is
synthetic.

## Install

**Claude (web or desktop app):** download `alm-assistant.zip` from Releases,
then Customize > Skills > + > Create skill > Upload a skill.

**Claude Code:**

```text
/plugin marketplace add DynAax-AB/dynaax-d365fo-alm-assistant
/plugin install d365fo-alm-assistant@d365fo-alm-assistant
```

Then, in your F&O repository: *"What changed between tags 2026.10 and
2026.11, and what does deploying it need?"*

**Copilot Studio:** upload the skill to your agent under Build > Skills > Add
skill > Upload a skill. The install guide shows how to package it.

Full steps: [docs/install.md](docs/install.md).

## Accuracy

- The notes are written from scratch and link to
  [Microsoft Learn](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/)
  for the official documentation. Points still to be confirmed are marked
  `REVIEW` in the files.
- Build and deployment tooling, and the Unified Developer Experience in
  particular, change between releases. The skill tells the assistant to say
  so and to point to Microsoft Learn.
- The skill tells the assistant to label what it verified and what it only
  inferred from names or commit messages, and never to claim a change
  compiles or is safe to deploy.
- An answer doesn't replace the build, a sandbox deployment, tests or your
  release owner's approval.
- This is a community project. It isn't affiliated with or endorsed by
  Microsoft.

Missed a deployment step, or blamed the wrong error? Please
[open an issue](CONTRIBUTING.md#ways-to-help).

## Contributing

New change types, failure patterns and fixes are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md) for the format and the checks to run.

## Licence

[MIT](LICENSE). Free to use, change and share.
