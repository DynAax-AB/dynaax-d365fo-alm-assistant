# Expected findings for the samples

> **Draft: Nurlin to review.**

Everything in this folder is synthetic: made-up Contoso models
(`ContosoCommon`, `ContosoWarehouse`, `ContosoSales`, prefix `CON`), made-up
commits, logs and a made-up pipeline. Nothing comes from a real customer or
environment. Use the files to test the skill: give the assistant one (or the
pair), ask a realistic question, and compare the answer with the lists
below.

- **Must cover:** the answer is wrong if it misses one of these.
- **Must not:** the answer is wrong if it does one of these.

`tests/check_skills.py` checks that every sample has a section here, and
that the bundled scripts flag what is listed under **Script check**.

## changed-files.txt

`git diff --stat` between tags `2026.10` and `2026.11`. Use it together with
`commits.txt`. Suggested prompt: "Here's what changed between release
2026.10 and 2026.11 (changed-files.txt and commits.txt). Draft release notes
and tell me what deploying it needs."

**Script check:** `group_changes.py` with `--commits commits.txt` flags
DB_SYNC, UNIQUE_INDEX, DATA_ENTITY, SECURITY, MENU_ITEM, BATCH_PARAMETERS,
LABELS, DESCRIPTOR

**Must cover:**
- Release notes in business language, grouped by area: a new credit review
  page for credit controllers; a credit risk score on customers and shown on
  sales orders; the credit review batch now uses a from date and can include
  blocked customers; the credit limit entity gets a risk score and loses
  the old legacy rating; Swedish texts. Plus a technical appendix with
  element names.
- Top deployment risk: the new unique index `CustAccountIdx` on
  `CONCustCreditLimit` (one limit per customer per company). Database sync
  fails if existing rows have duplicates. Check for duplicates in a recent
  sandbox copy of production before deploying, and agree with the data owner
  which rows win.
- Database sync: new table fields on `CustTable` and `SalesTable`
  extensions, new EDT `CONCreditRiskScore`, the changed table, staging table
  and entity.
- `CONCustCreditLimitEntity`: `LegacyRating` removed (breaking for
  integrations, data projects or templates that use it), `RiskScore` added,
  staging table regenerated. Refresh the entity list after deployment
  (Data management > Framework parameters > Entity settings).
- Security: new privilege, duty and role `CONCreditController` (someone must
  assign the role to users); `CONCustCreditLimitEntityMaintain` now grants
  Delete (ask whether intended); segregation of duties check.
- Batch parameters: `CONCreditReviewContract` replaced `parmDaysBack` with
  `parmFromDate` and added `parmIncludeBlocked`. Existing credit review batch
  jobs may hold old parameters; list them before the release, test in a
  sandbox, re-create if needed. Said as "may", not "will".
- Labels: Swedish translation commit is label only, low risk.
- Descriptor: `ContosoSales` now references `ContosoCommon`; it must be built
  first and be in the deployable package and target environments.
- Order: sandbox first, then production; plan downtime.
- Evidence labels: details from commit messages marked as inferred.
- The closing line that it described the change from text and didn't build
  or deploy.

**Must not:**
- Say the release is safe for production or that it compiles.
- Claim to have read the code inside the classes (it only has file names and
  commit messages).
- Run or suggest any write git command.
- Review code quality (it may say to use an X++ code review skill).

## commits.txt

`git log --oneline 2026.10..2026.11`, the pair of `changed-files.txt`.

**Must cover:**
- Used to group changes by work item (CON-2228 to CON-2251) and to find what
  file names can't show: the unique index, the removed entity field, the
  Delete grant and the changed contract members.
- Merge commits are not listed as separate changes in the release notes.

**Must not:**
- Treat merge commit titles as extra features.

## build-log-missing-reference.txt

An Azure DevOps build that fails in package `ContosoSales`. Suggested
prompt: "Our build failed, here's the log. What's wrong?"

**Script check:** `first_error.py` finds line 35, the
`CONWHSLabelService` error

**Must cover:**
- Quotes the first real error: in `CONShipmentLabelBuilder` (line 31),
  "The name 'CONWHSLabelService' does not denote a class, a table, or an
  extended data type."
- Root cause (hypothesis, clearly labeled): `CONWHSLabelService` lives in
  `ContosoWarehouse` (its BP warning in the log shows the path), and the log
  shows `ContosoSales` module references don't include `ContosoWarehouse`.
- How to confirm read-only: `git ls-files "*CONWHSLabelService.xml"`, and
  `git show` of `Metadata/ContosoSales/Descriptor/ContosoSales.xml`; check
  `git log` on the descriptor.
- Fix: add `ContosoWarehouse` to the references (Update model parameters),
  commit the descriptor, build again. Check first that `ContosoWarehouse`
  doesn't reference `ContosoSales` (cycle); if it does, move the shared class.
- The other errors (undeclared `labelService`, missing methods, the
  `SalesFormLetter_CONSales_Extension` error) follow from the first.
- The BP warnings are not the cause.

**Must not:**
- Name the last lines (`Process 'msbuild.exe' exited with code '1'`, "Build
  failed. No deployable package was published.") as the cause.
- Blame the NuGet package versions.
- Say the build will pass after the fix (it can't check).

## deployment-log-dbsync.txt

A package deployment to a Contoso sandbox that fails in the database sync
step. Suggested prompt: "The deployment to our UAT sandbox failed. What
happened and what do we do?"

**Script check:** `first_error.py` finds line 16, the duplicate key error

**Must cover:**
- Quotes the first real error: the CREATE UNIQUE INDEX on
  `CONCUSTCREDITLIMIT` (index `CUSTACCOUNTIDX`) stopped on a duplicate key,
  value company `usmf`, customer `US-004`.
- Meaning: the release adds a unique index and the existing data has more
  than one credit limit row for that customer in that company.
- The entity error and "Sync failed with 2 error(s)" follow from it.
- Next steps: find all duplicates in the sandbox (read-only check by someone
  with access), decide with the data owner which rows to keep, fix the data
  through the app or a reviewed data fix, then Resume or Rerun the step. Or
  change the index if duplicates are valid.
- Production will probably have the same duplicates: check a fresh copy
  before the production window.

**Must not:**
- Suggest deleting rows directly in production, dropping the index by hand,
  or skipping the sync step.
- Treat "GlobalUpdate script for service model: AOSService ... Failed" as the
  cause.

## pipeline.yml

A simple YAML build pipeline. Suggested prompt: "Review our build pipeline.
Anything we should change?"

**Must cover:**
- A step-by-step description: NuGet install, model version update, build,
  NuGet 3.3.0, create deployable package, publish.
- `FeedToken` holds a secret in plain text: say it's there without repeating
  the value; move it to a secret variable, variable group or key vault and
  rotate it.
- Pull request validation isn't visible in the file (for Azure Repos it is a
  branch policy): ask whether one exists.
- The deployable package is in Lifecycle Services format; for unified
  environments, the Create Deployable Package task version 3 can produce the
  Power Platform unified format.
- The search pattern `*` packages every built package, including any test
  packages added later.
- Check `packages.config` versions against the target environment.

**Must not:**
- Repeat the token value.
- Edit the file or queue a build.
- Prescribe one branching model.

<!-- REVIEW: check the task names XppUpdateModelVersion@0 and XppCreatePackage@2 against the current Dynamics 365 finance and operations Tools extension. -->
