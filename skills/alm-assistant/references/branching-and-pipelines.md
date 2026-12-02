# Branching and pipelines: options and trade-offs

> **Draft: Nurlin to review.** There is no single right model. Present the
> options that fit the team, with what each costs. Tooling for the unified
> developer experience changes often; check Microsoft Learn before advising.

## Branching options

| Model | Fits when | Watch out for |
|---|---|---|
| Trunk-based: short feature branches, pull requests into `main`, a validation build on every pull request | Small to medium teams, frequent releases | Unfinished work needs feature flags or must stay on its branch; needs a fast, reliable build |
| `main` plus release branches (`release/2026.11`), hotfixes on the release branch and merged back | Scheduled releases with hotfixes between them | Merge-back discipline; fixes that never reach `main` come back as regressions |
| Promotion branches (`dev` to `test` to `main`) | Teams used to TFVC-style promotion, or strict test gates per environment | Long-lived branches drift apart; merges of large XML files get painful; what's in `test` is hard to tell from what's tested |

Points that hold for any model:

- X++ metadata is XML, one file per element, so most merges are clean. Large
  forms and tables conflict most. Small pull requests help more than any
  branching diagram.
- Tag what you release (`2026.11`), so "what changed between releases" is
  one `git diff` away.
- Build the deployable package once and promote the same package through
  sandbox to production. Rebuilding per environment means production runs
  something nobody tested.
- Put descriptor changes and new packages in their own small pull requests.
  They change build order for everyone.

Questions to ask before comparing options: team size, release rhythm, how
hotfixes reach production today, how many sandboxes, and who approves a
release.

## What a typical X++ build pipeline does

From Microsoft Learn, a basic pipeline on a Microsoft-hosted agent:

1. Install the NuGet packages named in `packages.config` from the team's
   artifacts feed (`nuget.config` points to it).
2. Update the model versions.
3. Build the solution or projects with MSBuild (the Visual Studio build
   task), pointing at the compiler tools and reference packages.
4. Install NuGet 3.3.0 or earlier on the agent (needed by packaging).
5. Create the deployable package.
6. Publish it as a build artifact.

The NuGet packages come from the Lifecycle Services shared asset library or
from the Power Platform tools for Visual Studio:

- `Microsoft.Dynamics.AX.Platform.CompilerPackage` (compiler and tools)
- `Microsoft.Dynamics.AX.Platform.DevALM.BuildXpp`
- `Microsoft.Dynamics.AX.Application1.DevALM.BuildXpp`
- `Microsoft.Dynamics.AX.Application2.DevALM.BuildXpp`
- `Microsoft.Dynamics.AX.ApplicationSuite.DevALM.BuildXpp`

Facts worth repeating:

- Hosted builds compile and package only. No database sync and no X++ unit
  tests (those need a running environment).
- Use NuGet packages at least as new as the target environment's version.
- The pipeline tasks come from the "Dynamics 365 finance and operations
  Tools" extension for Azure DevOps.
- YAML pipelines work with Git repositories. TFVC repositories need classic
  pipelines.
- A package has to be built as a whole, even if only one model changed.

Source: [Build automation that uses Microsoft-hosted agents](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/hosted-build-automation),
[Create deployable packages in Azure Pipelines](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/pipeline-create-deployable-package),
[Update model versions](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/pipeline-model-version)

## Reviewing a pipeline file

Say what the file does, step by step, then check:

- **Secrets in plain text** (tokens, passwords, connection strings in
  `variables`). Say a secret is there and where, never its value. Suggest a
  secret pipeline variable, a variable group or Azure Key Vault, and that
  the value be rotated because it is in the repository history.
- **Triggers.** Which branches build. Pull request validation for Azure
  Repos is set as a branch policy, not in the YAML, so ask whether one
  exists. <!-- REVIEW: confirm the team uses Azure Repos; for GitHub repos the YAML pr trigger applies. -->
- **NuGet versions** in `packages.config` against the target environment.
- **NuGet tool version** before the packaging step (3.3.0 or earlier).
- **Packaging search pattern:** does it include every package that must be
  deployed (including ISV binaries) and exclude test packages?
- **Package format:** Lifecycle Services format, or the Power Platform
  unified format for unified environments (task version 3 has a checkbox
  for it).
- **One package per release,** promoted through environments, instead of a
  rebuild per environment.
- **Best Practice checks and tests:** where they run, if at all.

Don't rewrite the pipeline unless asked. Suggest changes as a list.

## Unified developer experience (UDE)

What Microsoft Learn says today (check again before advising):

- Developers write and compile X++ in Visual Studio on their own machine,
  with the finance and operations Visual Studio extension and the Power
  Platform tools.
- Code runs in a cloud environment connected to Dataverse, not on the
  developer machine. Developers deploy their packages to that environment
  from Visual Studio (**Deploy models to online environment**), and can
  choose to synchronize the database as part of the deployment or run sync
  on its own.
- Source control is still the team's choice (Git or TFVC in Azure DevOps).
  <!-- REVIEW: confirm Learn's current wording on supported source control for UDE. -->
- For pipelines, the Create Deployable Package task (version 3) can produce
  a package in the Power Platform unified format. A release pipeline then
  uses Power Platform Build Tools tasks (tool installer, WhoAmI, deploy
  package) to deploy it to an environment.
- The build NuGet packages can be downloaded with the Power Platform tools
  for Visual Studio.

Trade-offs to raise, without choosing for the team:

- No local runtime: every test run needs a deployment to the cloud
  environment. Fast for small changes, slower for large ones.
- Each developer usually needs their own environment, which has a cost and
  capacity impact. <!-- REVIEW: check current capacity and licensing guidance for developer environments. -->
- Pipelines may need both package formats while some environments are in
  Lifecycle Services and some aren't.

Source: [Unified developer experience for finance and operations apps](https://learn.microsoft.com/en-us/power-platform/developer/unified-experience/finance-operations-dev-overview),
[Write, deploy, and debug X++ code](https://learn.microsoft.com/en-us/power-platform/developer/unified-experience/finance-operations-debug),
[Continuous integration and deployment](https://learn.microsoft.com/en-us/power-platform/developer/unified-experience/finance-operations-pipelines)
