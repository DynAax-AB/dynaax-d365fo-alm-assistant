"""Groups a list of changed F&O files by package, model and element type, and
flags what each kind of change can mean at deployment.

Reads the output of any of these (from a file or standard input):

    git diff --stat=200 A..B
    git diff --name-status A..B
    git diff --name-only A..B

Optionally also reads commit messages (git log --oneline A..B) for hints
that file names can't show, such as a new unique index or changed batch
parameters.

    python3 group_changes.py changed-files.txt
    python3 group_changes.py changed-files.txt --commits commits.txt
    git diff --stat=200 A..B | python3 group_changes.py -

Only reads files. Needs Python 3.9 or later, no extra packages. The flags
are hints from names and messages, not proof: check each one in the diff.
"""

import re
import sys
from collections import OrderedDict

# Element type folder -> plain name
ELEMENT_TYPES = OrderedDict(
    [
        ("AxTable", "Table"),
        ("AxTableExtension", "Table extension"),
        ("AxEdt", "Extended data type"),
        ("AxEdtExtension", "EDT extension"),
        ("AxEnum", "Base enum"),
        ("AxEnumExtension", "Base enum extension"),
        ("AxView", "View"),
        ("AxViewExtension", "View extension"),
        ("AxDataEntityView", "Data entity"),
        ("AxDataEntityViewExtension", "Data entity extension"),
        ("AxCompositeDataEntityView", "Composite data entity"),
        ("AxAggregateDataEntity", "Aggregate data entity"),
        ("AxClass", "Class"),
        ("AxForm", "Form"),
        ("AxFormExtension", "Form extension"),
        ("AxMenuItemDisplay", "Menu item (display)"),
        ("AxMenuItemAction", "Menu item (action)"),
        ("AxMenuItemOutput", "Menu item (output)"),
        ("AxMenuItemDisplayExtension", "Menu item extension"),
        ("AxMenuItemActionExtension", "Menu item extension"),
        ("AxMenuItemOutputExtension", "Menu item extension"),
        ("AxMenu", "Menu"),
        ("AxMenuExtension", "Menu extension"),
        ("AxSecurityRole", "Security role"),
        ("AxSecurityRoleExtension", "Security role extension"),
        ("AxSecurityDuty", "Security duty"),
        ("AxSecurityDutyExtension", "Security duty extension"),
        ("AxSecurityPrivilege", "Security privilege"),
        ("AxSecurityPolicy", "Security policy"),
        ("AxLabelFile", "Label file"),
        ("AxReport", "Report"),
        ("AxQuery", "Query"),
        ("AxQuerySimpleExtension", "Query extension"),
        ("AxMap", "Map"),
        ("AxWorkflowType", "Workflow type"),
        ("AxConfigurationKey", "Configuration key"),
        ("AxLicenseCode", "License code"),
    ]
)

SCHEMA_TYPES = {
    "AxTable", "AxTableExtension", "AxEdt", "AxEdtExtension", "AxView", "AxViewExtension",
    "AxDataEntityView", "AxDataEntityViewExtension", "AxCompositeDataEntityView",
    "AxAggregateDataEntity",
}
ENTITY_TYPES = {
    "AxDataEntityView", "AxDataEntityViewExtension", "AxCompositeDataEntityView",
    "AxAggregateDataEntity",
}
MENU_ITEM_TYPES = {t for t in ELEMENT_TYPES if t.startswith("AxMenuItem")}
BUILD_FILE = re.compile(r"(\.ya?ml|packages\.config|nuget\.config|\.rnrproj|\.sln|\.csproj)$", re.I)

FLAG_TEXT = OrderedDict(
    [
        ("DB_SYNC", "Table, EDT, view or entity changes: database synchronization runs at deployment."),
        ("UNIQUE_INDEX", "A new or changed unique index (from commit messages): check existing data for duplicates before deploying."),
        ("DATA_ENTITY", "Data entity changes: refresh the entity list after deployment; check integrations, data projects and mappings."),
        ("SECURITY", "Security changes: review role, duty and privilege assignments and segregation of duties."),
        ("MENU_ITEM", "New or changed menu items: each needs a privilege; check one is in this change."),
        ("BATCH_PARAMETERS", "Contract, controller or pack/unpack changes: saved batch jobs may hold old parameters."),
        ("LABELS", "Label file changes."),
        ("LABELS_ONLY", "Only label files changed: low deployment risk."),
        ("DESCRIPTOR", "Model descriptor changed: model references or version changed; check build order and the packages in the deployable package."),
        ("REPORT", "Report changes: reports are deployed with the package."),
        ("CONFIGURATION_KEY", "Configuration key changes: refresh the entity list after deployment."),
        ("PIPELINE", "Build or pipeline files changed: check the next build carefully."),
    ]
)

BATCH_WORDS = re.compile(r"\b(pack|unpack|CurrentVersion|contract|parm\w+)\b", re.I)
UNIQUE_INDEX_WORDS = re.compile(r"\bunique\b.*\bindex\b|\bindex\b.*\bunique\b", re.I)


def parse_line(line):
    """Returns (status, path) for one line of --stat, --name-status or --name-only output."""
    line = line.rstrip("\n")
    if not line.strip() or line.lstrip().startswith("#"):
        return None
    if re.match(r"^\s*\d+ files? changed", line):
        return None
    status = ""
    if "|" in line:
        path = line.split("|", 1)[0].strip()
    elif "\t" in line:
        parts = line.split("\t")
        status, path = parts[0].strip(), parts[-1].strip()
    else:
        path = line.strip()
    # Renames in --stat look like dir/{old => new}.xml or old => new
    if "=>" in path:
        if "{" in path:
            path = re.sub(r"\{[^}]*=> *([^}]*)\}", r"\1", path)
        else:
            path = path.split("=>", 1)[1]
        path = path.strip().replace("//", "/")
    return status[:1], path.replace("\\", "/")


def classify(path):
    """Returns (package, model, element type folder, element name) or None for non-metadata files."""
    parts = [p for p in path.split("/") if p]
    name = re.sub(r"\.(xml|txt)$", "", parts[-1])
    if "Descriptor" in parts:
        i = parts.index("Descriptor")
        package = parts[i - 1] if i >= 1 else "?"
        return package, name, "Descriptor", name
    for i, part in enumerate(parts):
        if part in ELEMENT_TYPES:
            model = parts[i - 1] if i >= 1 else "?"
            package = parts[i - 2] if i >= 2 else model
            if part == "AxLabelFile":
                name = parts[-1]
            return package, model, part, name
    return None


def flags_for(rows, other_files, commits):
    flags = OrderedDict()

    def add(flag, item):
        flags.setdefault(flag, [])
        if item not in flags[flag]:
            flags[flag].append(item)

    for package, model, etype, name, _status in rows:
        label = f"{name} ({ELEMENT_TYPES.get(etype, etype)}, {model})"
        if etype in SCHEMA_TYPES:
            add("DB_SYNC", label)
        if etype in ENTITY_TYPES or (etype == "AxTable" and name.lower().endswith("staging")):
            add("DATA_ENTITY", label)
        if etype.startswith("AxSecurity"):
            add("SECURITY", label)
        if etype in MENU_ITEM_TYPES:
            add("MENU_ITEM", label)
        if etype == "AxClass" and re.search(r"(Contract|Controller)$", name):
            add("BATCH_PARAMETERS", label)
        if etype == "AxLabelFile":
            add("LABELS", label)
        if etype == "Descriptor":
            add("DESCRIPTOR", f"{name} (descriptor, package {package})")
        if etype == "AxReport":
            add("REPORT", label)
        if etype == "AxConfigurationKey":
            add("CONFIGURATION_KEY", label)
    for path in other_files:
        if BUILD_FILE.search(path):
            add("PIPELINE", path)
    for message in commits:
        if UNIQUE_INDEX_WORDS.search(message):
            add("UNIQUE_INDEX", f"commit: {message}")
        if BATCH_WORDS.search(message) and re.search(r"contract|batch|pack", message, re.I):
            add("BATCH_PARAMETERS", f"commit: {message}")
    if rows and all(r[2] == "AxLabelFile" for r in rows) and not other_files:
        add("LABELS_ONLY", "every changed metadata file is a label file")
    return flags


def read_lines(source):
    if source == "-":
        return sys.stdin.read().splitlines()
    with open(source, encoding="utf-8") as handle:
        return handle.read().splitlines()


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    commits = []
    if "--commits" in argv:
        i = argv.index("--commits")
        commits = [
            re.sub(r"^[0-9a-f]{6,40}\s+(\([^)]*\)\s+)?", "", c).strip()
            for c in read_lines(argv[i + 1])
            if c.strip() and not c.lstrip().startswith("#")
        ]
    rows, other_files = [], []
    for line in read_lines(argv[1]):
        parsed = parse_line(line)
        if not parsed:
            continue
        status, path = parsed
        found = classify(path)
        if found:
            rows.append((*found, status))
        else:
            other_files.append(path)

    print("## Changed elements by package and type\n")
    print("| Package | Model | Type | Element |")
    print("|---|---|---|---|")
    for package, model, etype, name, status in sorted(rows, key=lambda r: (r[0], r[1], r[2], r[3])):
        state = {"A": " (added)", "D": " (deleted)", "M": "", "R": " (renamed)"}.get(status, "")
        print(f"| {package} | {model} | {ELEMENT_TYPES.get(etype, etype)} | {name}{state} |")
    if other_files:
        print("\nOther files (not F&O metadata):")
        for path in other_files:
            print(f"- {path}")

    flags = flags_for(rows, other_files, commits)
    print("\n## Deployment flags\n")
    if not flags:
        print("No flags. Check the diff by hand anyway.")
    for flag, items in flags.items():
        print(f"FLAG {flag}: {FLAG_TEXT[flag]}")
        for item in items:
            print(f"  - {item}")
    print(
        "\nThese flags come from file names and commit messages only. Confirm each one in the"
        " diff (git diff A..B -- <file>) before you put it in release notes."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
