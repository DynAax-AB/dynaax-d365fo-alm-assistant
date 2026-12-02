# Install the skill

Pick the tool you use. The skill is the folder `skills/alm-assistant/`, with a
`SKILL.md` file, a `references/` folder and a `scripts/` folder.

<!-- REVIEW: Nurlin to walk through each method once and update the screen names if they've moved. -->

- [Claude on the web or desktop app](#claude-on-the-web-or-desktop-app)
- [Claude Code](#claude-code)
- [Microsoft Copilot Studio](#microsoft-copilot-studio)
- [Other AI assistants](#other-ai-assistants)

---

## Claude on the web or desktop app

Skills work in claude.ai and the Claude desktop app on plans where Skills are
available. Code execution and file creation must be turned on under
**Settings > Capabilities**. On Team and Enterprise plans, an owner controls this.

1. Download `alm-assistant.zip` from the repository's **Releases** page. Or
   build it yourself (see [Build the zip file](#build-the-zip-file)).
2. In Claude, open **Customize > Skills**.
3. Select **+**, then **+ Create skill**, then **Upload a skill**, and upload the
   zip.
4. Turn the skill on from its row in the list.
5. Start a new chat, attach the output of `git log --oneline A..B` and
   `git diff --stat=200 A..B` (or the files in `samples/`) and ask:
   *"Draft release notes and tell me what deploying this needs."* Claude
   picks the skill by itself.

In a chat, Claude can't see your repository. Paste or attach the git output,
logs or pipeline files it needs. Remove tokens and customer names first.

Team and Enterprise admins can also add the skill for everyone in the
organization.

### Build the zip file

The zip must contain the skill folder at the top level
(`alm-assistant/SKILL.md`).

With Python 3 installed, from the repository folder:

```bash
python3 scripts/build_zips.py
```

The zip is written to `dist/`.

Without Python, on Windows PowerShell:

```powershell
Get-ChildItem skills -Directory | ForEach-Object {
  Compress-Archive -Path $_.FullName -DestinationPath "dist\$($_.Name).zip" -Force
}
```

(Create the `dist` folder first.)

---

## Claude Code

### As a plugin (recommended)

In Claude Code, run:

```text
/plugin marketplace add DynAax-AB/dynaax-d365fo-alm-assistant
/plugin install d365fo-alm-assistant@d365fo-alm-assistant
```

Restart Claude Code if the skill doesn't show straight away.

Then open your F&O repository in Claude Code and ask, for example:
*"What changed between tags 2026.10 and 2026.11, and what does deploying it
need?"*, *"Summarize the changes on this branch for a pull request"* or
*"Here's the build log, why did it fail?"*. Claude reads the history with
read-only git commands; it doesn't commit, push or change files unless you
ask for that exact command.

### By copying the folder

Copy the `skills/alm-assistant` folder to one of these places:

- `~/.claude/skills/` to use it in every project, or
- `.claude/skills/` inside your F&O repository, so the whole team gets it.

On Windows, `~` is your user folder, for example `C:\Users\you\.claude\skills\`.

---

## Microsoft Copilot Studio

Copilot Studio can [upload skill files](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agents-experience/skills-add-existing) directly on agents built with
the Microsoft Copilot harness. Using these agents can consume Copilot Credits.
This works well for a release-notes or build-help agent in Teams that
developers paste git output and logs into. The Python helpers in `scripts/`
won't run there; the agent works from the reference notes instead.

The zip on the Releases page is built for Claude, with the skill inside a folder.
For Copilot Studio, make a zip with `SKILL.md` at the top level. From the
repository folder on macOS or Linux:

```bash
mkdir -p dist && cd skills/alm-assistant && zip -r ../../dist/alm-assistant-copilot.zip . -x test-questions.md
```

On Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force dist | Out-Null
$files = Get-ChildItem skills\alm-assistant -Exclude test-questions.md
Compress-Archive -Path $files.FullName -DestinationPath dist\alm-assistant-copilot.zip -Force
```

Then add the skill to your agent:

1. Open your agent in Copilot Studio and select the **Build** tab.
2. In the components panel, select **Skills**.
3. In **Add skill**, select **Upload a skill**, then upload the zip.
4. Test in the **Preview** tab with the questions in `test-questions.md` and the
   files in `samples/`.

### If your agent doesn't show Skills

Older agents can use the same files as knowledge:

1. In Copilot Studio, open the agent.
2. Under **Knowledge**, choose **Add knowledge > Files** and upload:
   - `SKILL.md` (rename it `alm-assistant.md`), and
   - every file in the `references/` folder.
   If your tenant doesn't accept `.md` files, rename them to `.txt`.
3. Paste the text below into the agent's **Instructions**.
4. Test with the questions in `test-questions.md` and the files in `samples/`.

Instructions to paste:

```text
You help Dynamics 365 Finance and Supply Chain Management teams with
releases, builds and deployments. You only read what the user gives you.

Follow the alm-assistant guide in your knowledge files. For a list of
changed files or commits, group the changes by area and say what each
means at deployment (database sync, unique indexes, data entities,
security, batch parameters, labels, descriptors), using the deployment
implications file. Write release notes in business language with a
technical appendix. For a build or deployment log, quote the first real
error, not the last line, and give the likely cause, how to confirm it and
the fix. For branching questions, compare options with trade-offs and don't
prescribe one model.

Label each claim VERIFIED, INFERRED or MISSING EVIDENCE. Never repeat
tokens or secrets you see. Never say a change compiles or is safe to
deploy. End every answer with what you used, what you couldn't check, and
"I described the change from text. I didn't build or deploy anything."
For code quality, say to use an X++ code review skill if one is installed.
```

---

## Other AI assistants

Any assistant that accepts custom instructions or uploaded documents can use the
skill as knowledge: upload the `SKILL.md` and `references/` files as documents,
and paste the instructions above.

---

## Updating

When a new version is released, upload the new zip (Claude), pull the plugin
update (Claude Code: `/plugin marketplace update`), or use **Replace** on the
uploaded skill (Copilot Studio).
