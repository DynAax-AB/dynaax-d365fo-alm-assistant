# Why an X++ build fails

> **Draft: Nurlin to review.** Error wording differs between compiler
> versions. Match on meaning, not on exact text.

## Read the log first

1. Find the **first real error**: the first line that names a file, an
   element and a problem. `scripts/first_error.py` finds it for you.
2. Ignore the lines that only say something failed: `Build FAILED`,
   `MSB4181 ... returned false`, `Process 'msbuild.exe' exited with code 1`,
   `N Error(s)`, "Compilation of package ... failed", "a previous step
   failed". They are the result, not the cause. The last line of the log is
   almost never the cause.
3. Later errors in the same file are often caused by the first one (an
   undeclared variable after a type that can't be found, a missing method
   on a class that didn't compile).
4. Note which package failed and which packages built before it.
5. Quote the first real error exactly (file, line, message). Paraphrase the
   rest.

## Common causes

### Missing model reference

**Looks like:** the compiler can't find a class, table or EDT by name ("does
not denote a class, a table, or an extended data type", "not found",
"undeclared"), and the element exists in another model in the repository.

**Why:** each model lists the models it may use in its descriptor
(`Metadata/<Package>/Descriptor/<Model>.xml`). A model can only use elements
from packages it references. The code compiles on a developer machine that
happens to have the other model loaded, but not in a clean build.

**Confirm:**

- Find where the element lives: `git ls-files "*<ElementName>.xml"`.
- Read the failing model's descriptor and its list of module references:
  `git show HEAD:Metadata/<Package>/Descriptor/<Model>.xml`. Many build logs
  also print the references for each package.
- Check whether the descriptor changed recently: `git log --oneline -- Metadata/<Package>/Descriptor/`.

**Fix:** add the reference in Visual Studio (**Dynamics 365 > Model
management > Update model parameters**) and commit the changed descriptor.
Or move the element to a model both can use. Before adding it, check that
the other model doesn't already reference this one: that would make a cycle.

Source: [Models and packages](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/models)

### Cyclic references

**Looks like:** the build can't decide an order, or two packages each fail
on the other's elements. <!-- REVIEW: add the real message the build shows for a reference cycle. -->

**Fix:** move the shared elements into a third model that both reference.

### Build references older than the code

**Looks like:** the compiler can't find a standard Microsoft class, method
or field that exists in the version the team develops on.

**Why:** the pipeline compiles against the NuGet packages named in
`packages.config` (compiler tools, platform and application build
references). If those are older than the version the code was written for,
standard elements are missing. Microsoft Learn says to use packages at
least as new as the environment's version.

**Confirm:** compare the versions in `packages.config` (or in the log's
NuGet install lines) with the version on the developer machines and the
target environment.

**Fix:** download the matching NuGet packages, publish them to the
artifacts feed and update `packages.config`.

Source: [Build automation that uses Microsoft-hosted agents](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/hosted-build-automation)

### Metadata XML damaged by a merge

**Looks like:** XML parse errors, duplicate element or node names, or
conflict markers in a file.

**Confirm:** `git grep -n "^<<<<<<<\|^>>>>>>>" -- Metadata` and
`git log --oneline -3 -- <file>` to find the merge that touched it.

**Fix:** redo the merge for that file in Visual Studio, or take one side and
re-apply the other change by hand. Large form and table files conflict most.

### Labels

**Looks like:** a label ID that can't be found, or duplicate label IDs after
a merge.

**Fix:** add the missing label to the label file in the same model, or
remove the duplicate line.

### Best Practice errors that fail the build

**Looks like:** BP rule IDs in error lines, not warning lines.

**Why:** the pipeline may treat some Best Practice results as errors.

**Fix:** fix the code. Suppressing the rule needs the lead developer's
agreement.

### The packaging step fails

The build can compile and still fail when it creates the deployable
package:

- **NuGet too new on the agent:** Microsoft Learn says the packaging step
  needs NuGet 3.3.0 or earlier, installed with the NuGet tool installer task
  before the Create Deployable Package task.
- **Not enough disk space** on the agent during packaging: Microsoft Learn
  suggests deleting the source folder before the packaging step, since
  packaging only uses the build output.
- **ISV or other binary-only packages missing** from the package: the
  packaging step only finds what its search pattern names. Add them.
- **Unified package format:** "fnomoduledefinition.json file not found" in
  the Add Licenses step usually means the step points at the wrong package
  folder. "An item with the specified name ... already exists" means the
  same module appears twice.

Source: [Create deployable packages in Azure Pipelines](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/pipeline-create-deployable-package),
[Continuous integration and deployment (unified developer experience)](https://learn.microsoft.com/en-us/power-platform/developer/unified-experience/finance-operations-pipelines)

## How sure are you?

- **VERIFIED:** the log line says it, or you read the descriptor and the
  reference is missing.
- **HYPOTHESIS:** it fits the pattern but you couldn't see the descriptor or
  the other model. Say what would confirm it.
- **MISSING EVIDENCE:** the log starts too late, or is cut off before the
  first error. Ask for the full log of the failing step.
