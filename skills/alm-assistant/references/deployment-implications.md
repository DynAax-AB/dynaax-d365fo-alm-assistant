# What a change means at deployment

> **Draft: Nurlin to review.** Product details change between releases.
> Check Microsoft Learn before you give this to a customer as advice.

Use this file to turn a list of changed files into deployment notes and
release-note points. Find the element type in the file path (the folder that
starts with `Ax`, or `Descriptor`). Then read the row for it.

Paths in an F&O repository usually look like this:

```text
Metadata/<Package>/<Model>/<ElementType>/<ElementName>.xml
Metadata/<Package>/Descriptor/<Model>.xml
```

`scripts/group_changes.py` does this grouping for you and prints a flag for
each row below that applies.

## Quick table

| Change in the diff | What it means at deployment | Flag |
|---|---|---|
| `AxTable`, `AxTableExtension`, `AxEdt`, `AxEdtExtension`, `AxView`, data entities | Database synchronization changes the SQL schema | DB_SYNC |
| A new or changed unique index on a table that already has data | Sync fails if the existing data has duplicates | UNIQUE_INDEX |
| `AxDataEntityView`, entity extensions, staging tables | Refresh the entity list; integrations and data projects may need remapping | DATA_ENTITY |
| `AxSecurityRole`, `AxSecurityDuty`, `AxSecurityPrivilege` and extensions | Users need the right roles; review segregation of duties | SECURITY |
| `AxMenuItem...` | Each new menu item needs a privilege, or only admins can open it | MENU_ITEM |
| Data contract or controller classes, `pack`/`unpack`, `#CurrentVersion` | Saved batch jobs may hold parameters in the old shape | BATCH_PARAMETERS |
| `AxLabelFile` only | Text changes only; low risk | LABELS_ONLY |
| `AxReport` | Reports are deployed with the package | REPORT |
| `Descriptor/*.xml` | Model references or version changed; build order and packaging may change | DESCRIPTOR |
| A new package (new folder with its own `Descriptor`) | The build and the packaging step must include it | DESCRIPTOR |
| `AxConfigurationKey`, or configuration keys on tables or entities | Refresh the entity list after the change | CONFIGURATION_KEY |
| Pipeline YAML, `packages.config`, `nuget.config`, `.rnrproj`, `.sln` | The build itself changed; watch the next run | PIPELINE |
| Classes, forms and Chain of Command extensions only | No schema impact; behavior changes need testing | none |

## Database synchronization

Database synchronization updates the SQL schema so that it matches the
table, view and data entity metadata. It runs when a deployable package is
applied, and a developer can run it from Visual Studio.

What to say in deployment notes:

- **New tables, new fields, new EDTs:** sync adds them. Usually quick.
- **New index on a large table:** sync can take a long time. Say which table,
  and ask how many rows it has. <!-- REVIEW: is there a rule of thumb on table size or sync duration worth giving? -->
- **New or changed unique index on a table that already has data:** sync
  fails if two rows have the same key. Ask the team to check for duplicates
  in a recent copy of production (a sandbox) before the release, and to agree
  with the data owner which row wins. Microsoft Learn's list of typical sync
  failures names this case: fix the data, then run the step again.
- **Field type narrowed** (shorter string, smaller number type, changed EDT):
  sync may fail or data may be cut. Treat it as high risk and ask for the
  reason. <!-- REVIEW: confirm what sync does today when a string field is made shorter and data is longer. -->
- **Removed fields or tables:** the data in them is gone after sync. Check
  that nothing still needs it (reports, integrations, BYOD exports).
- **Data entities:** entities are views, so they are synchronized too. A
  table that fails to sync often makes its entities fail as well.

Builds on Microsoft-hosted agents only compile and package. They don't run
database synchronization or X++ unit tests, so a green build says nothing
about whether sync will succeed.

Source: [Build operations](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/build-operations),
[Troubleshoot package application issues](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/deployment/deployable-package-troubleshooting),
[Build automation that uses Microsoft-hosted agents](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/hosted-build-automation)

## Data entities

- After code packages are deployed to an environment that already uses data
  management, refresh the entity list by hand: **Data management >
  Framework parameters > Entity settings > Refresh entity list**. Wait for
  it to finish before running jobs.
- A **new field** on an entity: existing data projects may need their
  mapping regenerated to use it.
- A **removed or renamed field**: integrations, data projects, Excel
  templates and OData clients that use it will break. Call this out as a
  breaking change and name the field.
- A **changed staging table**: data projects and recurring integrations that
  use the entity should be tested after deployment.
- **Public entity name or collection name changed**: OData clients use these
  names. Treat it as breaking.
- Each entity needs a unique label. Two entities with the same label can go
  missing after the entity list refresh.
- If the entity is used by dual-write or virtual tables, say that those maps
  need checking too. <!-- REVIEW: add what to check for dual-write maps after an entity change. -->

Source: [Data entities overview](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/data-entities/data-entities)

## Security

- **New privilege, duty or role:** after deployment, someone must assign the
  role to users, or add the duty to an existing role. Say who should do that.
- **Changed privilege:** check what access level changed. A privilege that
  now grants Delete is a bigger change than one that grants Read.
- **Role extension on a standard role:** every user with that role gets the
  new access. Ask whether that is intended.
- Ask the security owner to check segregation of duties rules for new or
  changed roles.
- A **new menu item with no privilege** in the change: only users with full
  admin access can open it. Ask where the privilege is.

Source: [Role-based security](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/sysadmin/role-based-security)

## Batch parameters (pack, unpack and data contracts)

Batch jobs store their parameters in a packed form. When a release changes
the parameter list, jobs that were scheduled before the release still hold
the old packed values.

- **RunBase classes:** look for changes to `pack`, `unpack`, the
  `#CurrentVersion` macro or the `#CurrentList` macro. If the version number
  went up and `unpack` doesn't handle the old version, existing jobs can fail
  with an error about unpacking parameters for the batch job.
- **SysOperation classes:** look for added, removed or renamed `parm`
  methods on the data contract class, or changed types. Treat saved batch
  jobs and saved dialog values as possibly stale. <!-- REVIEW: confirm how SysOperation handles a saved batch job after contract members are removed or renamed (error, or default values?). -->
- **What to put in the deployment notes:** list the batch jobs that run the
  changed class before the release, check them in a sandbox after deploying,
  and re-create them (or re-enter their parameters) if they fail or show
  wrong values. Say "may", not "will": you can't see how the class handles
  old versions without reading the code.

Source: [Batch parameter versioning](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/sysadmin/batch-parameter-versioning)

## Labels only

A change that touches only `AxLabelFile` files (the `.label.txt` resources
and the label file XML) is low risk. It still needs a build and a deployable
package; labels are compiled into the package. Watch for:

- A label ID that was deleted but is still used somewhere (build error).
- Changed text on a label that many screens share.

## Model descriptors and new packages

- A **new module reference** in a descriptor changes what the model can use
  and the build order. The referenced package must be built before this one
  and must be in every environment you deploy to.
- A **removed reference** can break the build if code still uses elements
  from that model.
- A **version change** only is usually the pipeline's "Update model version"
  step and is not a functional change.
- A **new package** must be picked up by the build (a project for it in the
  solution) and by the packaging step's search pattern.

Source: [Models and packages](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/dev-tools/models)

## Downtime and order of environments

- Applying a deployable package through Lifecycle Services stops the
  services while it runs. Plan a window.
- Lifecycle Services won't apply a package to production until it has been
  applied to a sandbox in the same project.
- Environments in the unified developer experience and in the Power Platform
  admin center have their own deployment steps. Don't assume the Lifecycle
  Services steps apply there. <!-- REVIEW: add the current production deployment path for Power Platform admin center managed environments. -->

Source: [Apply updates to cloud environments](https://learn.microsoft.com/en-us/dynamics365/fin-ops-core/dev-itpro/deployment/apply-deployable-package-system)

## Turning findings into release-note points

Write release notes for two readers:

1. **Business readers.** One line per change, in their words: what they can
   now do, what looks different, what they must do. No element names.
   Example: "Credit controllers can review a customer's credit risk score on
   a new Credit review page."
2. **The technical appendix.** Element names, deployment steps, risks and
   who must act after the deployment.

Mark anything you only inferred from a name or a commit message with
`(inferred)`. Don't promise behavior you can't see in the diff.
