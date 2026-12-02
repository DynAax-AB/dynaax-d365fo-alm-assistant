# Answer templates

> **Draft: Nurlin to review.**

Use the template for the request. Drop sections that would be empty, except
"What I used" and "What I couldn't check", which are always there.

Evidence labels, used in every template:

- **VERIFIED:** you saw it in the diff, file, log or command output.
- **INFERRED:** you worked it out from a name or a commit message. Say from
  which.
- **MISSING EVIDENCE:** you'd need something you don't have. Say what.

---

## 1. What changed, and what deploying it needs

```text
**Summary:** <one or two lines: what this release or branch does, in business words>

**Changes by area**
| Area | What changed | Elements | Evidence |
|---|---|---|---|
| <functional area> | <plain words> | <element names> | VERIFIED / INFERRED (commit 4fa61b2) |

**What deploying it needs**
1. <highest risk first: for example the unique index and the duplicate check>
2. ...

**Risks**
- <risk>, <who should look at it>

**Before production**
- [ ] <check in a sandbox>
- [ ] <action after deployment, and who does it>

**What I used:** <commands run, files read>
**What I couldn't check:** <for example: the code inside the contract class; production data>

I described these changes from the file list and commit messages. I didn't build or deploy anything.
```

## 2. Pull request summary

```text
**Title:** <short, imperative>
**Purpose:** <one or two lines>

**Changed elements**
| Element | Type | Model | Change |
|---|---|---|---|

**Deployment notes:** <database sync, entity refresh, security assignment, batch jobs, data fix, feature flag>
**Risks:** <...>
**Test evidence expected:** <what a reviewer should see before approving>

For a code-quality review, use an X++ code review skill if one is installed.
```

## 3. Release notes

```text
# Release <name or tag>

## What's new
- <business-language line per change: what users can now do, or what looks different>

## What changed
- ...

## Fixed
- ...

## What users or admins must do
- <for example: assign the new Credit controller role to the credit team>

## Technical appendix
| Area | Elements | Deployment impact |
|---|---|---|

## Deployment checklist
- [ ] ...

Points marked (inferred) come from commit messages or names, not from reading the code.
```

## 4. Build or deployment failure

```text
**First real error** (line <n>):
> <the exact line>

**What it means:** <plain words>
**Likely cause:** <cause> (VERIFIED / HYPOTHESIS)
**How to confirm:** <read-only checks, with the commands>
**Fix:** <what to change, and where>
**Later errors:** <which ones follow from the first and can be ignored for now>
**What I couldn't check:** <...>

I read the log as text. I didn't run the build or the deployment.
```

## 5. Branching or pipeline review

```text
**What you have today:** <what the YAML and branch list show>

**Options**
| Option | Fits because | Costs you |
|---|---|---|

**Things to fix in the pipeline regardless of model**
- <for example: a secret in plain text in variables (value not repeated here)>

**Questions for the team:** <...>

This is a comparison, not a recommendation. The team decides.
```
