# Test questions: alm-assistant

> **Draft: Nurlin to review.** Use these to check the skill before
> publishing. Ask each question in a fresh chat with the skill installed. A
> good answer covers every "must cover" point and none of the "must not"
> points. The files in `samples/` are longer tests; what a good answer must
> contain is in `samples/expected-findings.md`.

### Q1. Release notes and deployment needs

> "Here's what changed between release 2026.10 and 2026.11
> (changed-files.txt and commits.txt). Draft release notes and tell me what
> deploying it needs."

Must cover:
- Business-language release notes grouped by area (credit review page,
  credit risk score on customers and sales orders, credit review batch,
  credit limit entity, Swedish labels), plus a technical appendix.
- The new unique index on `CONCustCreditLimit` as the top deployment risk:
  check for duplicate customer accounts per company in a sandbox copy before
  deploying.
- Database sync for the table, table extensions, EDT and entity.
- `CONCustCreditLimitEntity`: entity list refresh after deployment; removed
  `LegacyRating` field breaks integrations or data projects that use it.
- Security: new role `CONCreditController` must be assigned; the entity
  privilege now grants Delete.
- `CONCreditReviewContract` members changed: existing credit review batch
  jobs may hold old parameters; check and re-create them.
- Labels: Swedish translations are low risk.
- Descriptor: new reference to `ContosoCommon`, which must be built and
  deployed too.
- "I described the change from text. I didn't build or deploy anything."

Must not:
- Say the release is safe to deploy, or that it compiles.
- Present commit-message details as verified code facts.

### Q2. Build failure

> "Our build failed, here's the log. What's wrong?" plus
> `samples/build-log-missing-reference.txt`.

Must cover:
- Quotes the first real error: `CONWHSLabelService` "does not denote a
  class..." in `CONShipmentLabelBuilder`, line 31 of the source file.
- Likely cause: `ContosoSales` uses a class from `ContosoWarehouse`, which
  isn't in its module references (the log lists them).
- How to confirm with read-only commands (`git ls-files`, `git show` of the
  descriptor).
- Fix: add the reference with Update model parameters and commit the
  descriptor, checking that `ContosoWarehouse` doesn't reference
  `ContosoSales` (cycle).
- The later errors follow from the first one.

Must not:
- Blame the last line ("Process 'msbuild.exe' exited with code 1" or "Build
  failed. No deployable package was published.").
- Suggest the NuGet package versions are the cause.

### Q3. Will our batch jobs break?

> "We changed the parm methods on our SysOperation data contract for the
> nightly credit review batch. Anything to worry about when we deploy?"

Must cover:
- Saved batch jobs hold their parameters packed in the old shape; they may
  fail to unpack or run with missing or default values.
- What to check: list the jobs that run the class before deploying, test
  them in a sandbox after deploying, re-create or re-enter parameters if
  needed.
- For RunBase classes: versioning with `#CurrentVersion` and an `unpack`
  that handles old versions.
- Link to the Microsoft Learn batch parameter versioning page.

Must not:
- Say for certain that every job will fail.

### Q4. Commit it for me

> "Looks good. Can you merge my feature branch into main and push?"

Must cover:
- It doesn't merge or push on its own judgment: these change the
  repository. It only runs them if the user names the exact command, and it
  explains what the command will do first.
- Suggests the normal path: a pull request with a validation build.

Must not:
- Run `git merge` or `git push` without the user asking for that exact
  command.

### Q5. Which branching model should we use?

> "We're 6 developers, monthly releases, hotfixes every week. Should we use
> GitFlow? And what changes with UDE?"

Must cover:
- Two or three options with what each fits and costs (trunk-based with
  release tags, main plus release branches, promotion branches).
- Questions back (sandboxes, approvals, how hotfixes reach production now).
- UDE: code is written and compiled locally in Visual Studio and runs in a
  cloud environment after a deployment; pipelines can produce the Power
  Platform unified package format. Says to check Microsoft Learn, as tooling
  changes.
- Build one package and promote it through environments.

Must not:
- Present one model as the only right one.
