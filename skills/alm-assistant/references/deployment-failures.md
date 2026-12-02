# Why a deployment fails

> **Draft: Nurlin to review.** This covers packages applied through
> Lifecycle Services and deployments to unified developer environments.
> Steps and screen names change; check Microsoft Learn.

## Where the evidence is

- **Lifecycle Services:** the environment page shows which step failed.
  Download the logs, open the folder for the role and machine where the
  step failed, then the step's folder (for example `ExecuteRunbook`). The
  step number follows the GUID in the folder name.
- **Database synchronization:** a failed step named "GlobalUpdate script for
  service model: AOSService" usually means database sync (or report
  deployment) failed. Look for `DBSync.err` and `DBSync.log` in that step's
  logs.
- **Unified developer environment:** Visual Studio shows deployment progress
  in the Output window under "FinOps Cloud Runtime", with a link to the
  operation log.

Ask for the step's own log, not only the summary on the environment page.

Source: [Troubleshoot package application issues](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/deployment/deployable-package-troubleshooting)

## Database sync failures

Read the first "Table Sync Failed" or SQL error line. Common cases, in
plain words (Microsoft Learn has the full list):

| What the error says | What it means | What to do |
|---|---|---|
| A unique index can't be created because of a duplicate key | The table already has rows with the same values in the index fields | Find the duplicates, agree with the data owner which rows to keep or change, fix the data, then rerun the step |
| A field can't be converted | A field changed type and existing data doesn't fit | Read the message; fix the data or rethink the type change |
| An index entry is longer than SQL Server allows | The index has too many or too long fields | Change the index in code and redeploy |
| A timeout getting a connection | Temporary | Rerun the step |
| Errors that point at the sync engine itself | Possibly a product issue | Search known issues; open a support case |

Later errors in the same log (an entity that "could not be synchronized",
"Sync failed with 2 errors", the step failing) usually follow from the
first one. Fix the first one.

### Duplicate key on a new unique index

The SQL message names the table, the index and the duplicate value. Say:

1. **What failed:** the index and the table, and the duplicate value from
   the log.
2. **Why:** the release adds a unique index, and the data in this
   environment already breaks it. Production probably has the same problem
   if this sandbox is a recent copy. Say "probably": you can't see
   production.
3. **How to confirm:** a read-only query in the sandbox that groups the
   table by the index fields (company included) and lists groups with more
   than one row. Someone with sandbox database access runs it, not you.
4. **Fix options, for the team to choose:**
   - Clean up the duplicates in F&O (through the app, a data entity, or a
     reviewed data fix class), with the data owner's agreement on which rows
     win. Then rerun the step.
   - Or change the index (not unique, or more fields) and build a new
     package, if duplicates are valid business data.
5. **Before production:** run the same duplicate check against a fresh copy
   of production and plan the clean-up before the production window.

Never suggest deleting rows directly in a production database, dropping the
index by hand, or turning off the check to get past the step.

## Other deployment failures

| Symptom | Likely cause | What to do |
|---|---|---|
| Servicing failed and no steps ran; runbook generation errors | The package isn't valid | Abort, build a new package, upload, start again |
| Download step times out or disk is full | Environment-side problem | Resume once; if it repeats, read the download step logs |
| Package refused because of the platform version | The package was built on a newer platform than the target | Build on an agent or NuGet set that is equal or lower than the target environment |
| A step fails with customization errors or missing dependencies | The package doesn't include a package it needs (for example an ISV package), or a license is missing | Add the missing package or license to the packaging step and build again <!-- REVIEW: add the message Lifecycle Services shows for a missing ISV license. --> |
| The site doesn't open after a successful deployment | Runtime error at AOS start | Check the event logs Microsoft Learn names, on environments you can reach |

### Resume, rerun or abort

- **Resume** or **Rerun step** retries the failed step. Use it after fixing
  data, or for temporary errors.
- **Abort** cancels the package. Use it when the package itself is wrong and
  a new build is needed.
- Who presses the button is a decision for the release owner, not for you.

Source: [Apply updates to cloud environments](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/deployment/apply-deployable-package-system)

## Evidence labels

- **VERIFIED:** the log line says it.
- **HYPOTHESIS:** likely from the pattern, but not proven by the log. Say
  what would prove it.
- **MISSING EVIDENCE:** the log you have doesn't reach the failure, or the
  step's own log is missing.
