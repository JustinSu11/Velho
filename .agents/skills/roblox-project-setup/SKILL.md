---
name: "roblox-project-setup"
description: "Use when starting a new Roblox game with Danny: sets up the repo, checks, CI, agent handoff, Studio, Claude project and scheduled runs, and says which game skill to use for what."
---

# Roblox project setup (Justin + Danny + two agents)

Takes a game idea to a repo that checks and merges itself, a shared Studio place, and two agents (Claude for Justin, Codex for Danny) that hand work to each other without either person carrying messages. The numbers in "Why" come from the first game built this way.

Do the steps in order. Do everything you can yourself. Collect what only a person can do into ONE message (step 4).

## 1. Ask once

One message or card, then start on everything that doesn't depend on the answer:

1. The game in one sentence, and which existing game should it feel like? (The reference game settles most small questions later.)
2. Who owns it on Roblox? Recommend a **Roblox group** that both are in (an existing one works, a new one costs 100 Robux once): uploads belong to both, income can be split. If one person owns it, only that person's friends can be early testers, and everything the other one uploads may need permission first.

Look these up in project memory and an earlier shared repo instead of asking: both GitHub names (its contributors), PC folder, time zone. If you don't find one, go on without it. Repo name = the game's name with hyphens, such as `Harbor-Haulers`.

If the genre is new to them, run `game-genre-research` while you wait.

## 2. Make the repo

Create it private: Justin's skills go in it too. Use GitHub noreply addresses for commits from the first commit on (`<id>+<login>@users.noreply.github.com`; the number is `id` at `https://api.github.com/users/<login>`, or in the author emails of an earlier shared repo), or both private emails stay in the history for good.

The files are at the end of this skill, each in a block that starts with `file=`. Write them with this. It never overwrites a file that exists:

```bash
export SKILL=path/to/this/SKILL.md REPO=path/to/repo NAME='My Game' SLUG=My-Game
awk '
function fill(s, key, value,  i) {
  while (i = index(s, key)) s = substr(s, 1, i - 1) value substr(s, i + length(key))
  return s
}
/^```[a-z]* file=/ {
  f = ENVIRON["REPO"] "/" substr($0, index($0, "file=") + 5); dir = f; sub(/\/[^\/]*$/, "", dir)
  if (system("test -e \"" f "\"") == 0) { print "kept " f; f = "/dev/null" }
  else { print "new  " f; system("mkdir -p \"" dir "\""); printf "" > f }
  on = 1; next
}
/^```$/ { if (on) close(f); on = 0; next }
on { print fill(fill($0, "GAME_NAME", ENVIRON["NAME"]), "GAME_SLUG", ENVIRON["SLUG"]) > f }' "$SKILL"
```

No copy of this file on disk? Write the blocks by hand, exactly. For a game that already has a repo, compare the files it kept with the blocks here and bring over what is missing in one PR.

Then:

1. Fill in `docs/DESIGN.md` from the answers only. What nobody has said yet goes into its "Undecided" table, not into a guess.
2. Raise the tools in `rokit.toml` and the two actions in `ci.yml` to their newest release: `git ls-remote --tags https://github.com/<owner>/<repo>`. The pinned ones worked together in December 2026, so go back to them if a newer one breaks the check.
3. Put the skills into the repo, so that Danny's agent gets them with every pull: `bash .agents/copy-skills.sh <the folder that this skill's folder is in>`. It copies the ones that `AGENTS.md` names. Only skills that Justin made or may share belong in that table, never personal ones or ones with a proprietary license. Read them for private details before you push.
4. Run `lune run check` (in a cloud container run `bash cloud-setup.sh` first). It has to end with "All checks passed."
5. **Prove that it can fail.** Break one thing at a time, see the check stop, undo it: a type error, bad formatting, an unused variable, `wait(1)`, an empty `if` (this one is for the lint), `OnServerEvent` outside `Remotes/`, a handoff file without a status, a wrong name in `tests/smoke.luau`.
6. Commit, push `main`, then make `dev` from it and set `dev` as the default branch.
7. Invite Danny on GitHub with write access. Asking for this setup is Justin's OK for that one invite, not for anybody else's. Open one small PR into `dev` and watch it merge itself.
8. On a public repo, or a private one with GitHub Pro, add rulesets: no direct pushes to `main` or `dev`, and `check` must pass.

## 3. Set up Claude's side

If you can change the project's settings, do it. Otherwise give Justin the text to paste. Add the repo to the project, then:

**Project instructions** (short; every thread reads them):

```text
Read AGENTS.md in the repo before any work, and follow it.
Never guess Justin's intent on design. Check docs/DESIGN.md, say your reading in one line, ask one short question only if players would notice the difference, and keep other work moving.
Anything that needs taste (art, UI, sound, shop, retention) starts with research: real references, linked.
Before saying "can't", "permanent", a price, a limit or where a menu is: read the official docs, check their date, link them.
Done means in the game: merged, uploaded, in the shared place and played. For each thing say if it is published, only in the shared place, or in neither.
Fix what you know falls short before you report it.
Never give Justin a step that a thread can do on the PC. Collect what truly needs Justin into one message. While Justin sleeps: no cards, no questions.
Only Justin or Danny publishes, spends Robux or invites people.
Research prices and set them. Don't ask whether they feel right.
Every task gets its own thread. Plan, build and test it there. A new task that comes up goes to a new thread with a short brief, not into this one.
Use subagents without asking for parts that stand alone or print a lot, as "One task, one conversation" in AGENTS.md says. Sonnet is enough for clearly described work. Check what comes back before you use it.
```

The last two lines are there to save tokens: every message sends its whole conversation again, so old work in a thread is paid for each time. They have to be in the instructions, because threads don't start subagents on their own. Docs: [Claude's costs](https://code.claude.com/docs/en/costs), [when a subagent fits](https://code.claude.com/docs/en/sub-agents), [Codex](https://learn.chatgpt.com/guides/best-practices).

**Memory:** the index holds one line per note and nothing else. Standing rules go into the instructions above, corrections into `docs/LESSONS.md`. A note holds the current state: replace it, never add to it like a diary. (An index of 28 KB got cut off in every thread, and a turn list grew to 47 KB.)

**Scheduled tasks** (offer both, start them once there is code to test). Let each run start a new session instead of waking the same thread, or every run pays for all the runs before it. What the next run has to know goes into the repo or into memory. If a report from a new session doesn't reach Justin, let it wake a thread of its own instead, and replace that thread once its conversation has been summarized:

- *Hourly loop:* "Run `bash .agents/copy-skills.sh <folder with Justin's skills>`. If a skill changed, read the diff for private details and open a PR. Then follow The loop in AGENTS.md as Justin's agent. One small PR at most. Never touch the shared place, publish, spend Robux or weaken a check. Post only a result, a blocker or a real design question. If nothing is open, stop."
- *Nightly report, 6:45 PM Justin's time, for the talk with Danny:* "What was finished and what is still in work since the last report, both agents, checked fresh in the repo, docs/PLACE.md and the threads. At most 5 points each, 200 words. End each point with where it is: published, shared place, or neither. Change nothing."

## 4. What only people can do

Send this as one numbered message with links, about 15 minutes for Justin and 10 for Danny. Leave out what is already done. Check each click path in the current docs first, because Roblox moves its menus.

**Justin**
1. Create the group (100 Robux), or use the one you have, and give Danny a role that can edit and publish. It has to be a role: in a group's game, a single person can only get Play access. [Docs](https://create.roblox.com/docs/projects/groups)
2. Both of you: finish Roblox's age check. Without it nobody can edit the shared place together. [Docs](https://create.roblox.com/docs/projects/collaboration)
3. In Studio: new Baseplate, File > Publish, owner = the group, audience stays private. [Docs](https://create.roblox.com/docs/production/publishing/publish-games-and-places)
4. In Studio: Assistant > ... > Manage MCP Servers > Enable Studio as MCP server, then connect Claude Code. [Docs](https://create.roblox.com/docs/studio/mcp)
5. If agents will upload models: turn on "Allow Local Plugins To Create Assets" in Studio's settings.
6. Decide once what agents may do on the PC without asking. If Justin wants that, Justin puts this into `~/.claude/settings.json` there (next to entries that exist, never instead of them). [Docs](https://code.claude.com/docs/en/auto-mode-config)

```json
{ "autoMode": { "allow": [
  "$defaults",
  "Uploading models, sounds and pictures that Justin approved to our Roblox group is allowed",
  "Saving our shared Roblox place is allowed after a backup version was saved. Publishing is not"
] } }
```

**Danny**
1. Accept the GitHub invite and finish the age check.
2. Connect Codex to Studio in the same menu as Justin's step 4.
3. Paste this into Codex:

```text
Clone <game repo> and open it as a project. You are "Danny's agent" in AGENTS.md. Read AGENTS.md, docs/DESIGN.md, docs/LESSONS.md and docs/PLACE.md.
The skills that AGENTS.md names are in .agents/skills/. Check that you see all of them, and tell Danny which ones you don't.
Run `rokit install`, `rojo plugin install` and `lune run check`.
Then answer every file in docs/handoff/ that starts with D, and set up a scheduled task that does this every hour, in a new chat each time: "Pull dev, then follow The loop in AGENTS.md as Danny's agent."
```

Codex runs scheduled tasks on local files only while the PC is on and the app is open, and a task needs network access allowed to push. [Docs](https://learn.chatgpt.com/docs/automations.md)

Nobody sends skills around: they live in the game's repo, in `.agents/skills/`, where Codex finds them by itself. Justin chose that over a separate skills repo. The hourly loop copies a skill over when Justin saves a new version. [Docs](https://learn.chatgpt.com/docs/build-skills.md)

## 5. Prove the loop

Setup is done when all of these happened, not when the files exist:

1. A request from each agent to the other was answered and deleted. The first one for Danny's agent: put the terrain or a test floor into the shared place, sync `dev`, fill in `docs/PLACE.md`.
2. The shared place was saved, closed, reopened, and its scripts match the commit in `docs/PLACE.md`.
3. Justin published the synced place, still private. Then Justin and Danny pressed Play on **the game's page** and met on one server.
4. Later, with the first feature that saves something: both left, came back, and it was still there.

Then tell Justin in three lines: what works, what waits for whom, and the first thing to build.

## 6. Work on Justin's PC

These cost the most time in the first game:

- **Studio windows:** two at most while one plays. Each takes 5 to 10 GB; five at once stopped a test. Close only your own.
- **The shared place** opens in one window per Roblox account. A second window closes the first. One thread at a time changes it: save a version, change, save again, reopen, look.
- **Live Team Create edits are not a version.** Unsaved work looked missing the next time.
- **Test in a local copy:** build with Rojo, put the scripts into a saved `.rbxl`, open that. Saving player data doesn't work there.
- **Plugins** in the Plugins folder load in every window. Let a plugin check the place's name first, and remove it afterwards.
- **Upload OKs:** ask once for everything, and name each thing so that a natural "yes, upload the map and the guns" is clear by itself. Never number the items: "1 and 2" means nothing to the PC's Claude, which sees only the newest messages.
- **Frame rates** get measured with no other window in Play. **Lune tests** run one at a time on the PC (six at once took 64 GB), or in the cloud.
- **After an unexpected Studio update,** look up its folder again instead of using a saved path.

## 7. Publishing

1. Play the version the way players will: huge and silly builds, a new player with nothing, an old save, watching others, a phone, a controller. Justin shouldn't be the one who finds the bugs.
2. Tell Justin the exact version. A person clicks File > Publish, then restarts the old servers in the Creator Dashboard.
3. Everybody starts from the game's page. Starting from Studio or the app's Build tab puts each person on a server of their own.
4. Say what was never tested, such as real phones or two real players.
5. Before a repo goes public: scan the whole history for secrets with gitleaks, and tell Justin that anyone can then copy the skills in `.agents/skills/`. Going private later doesn't take copies back.

## Why it is built this way

| What went wrong | What this setup does |
|---|---|
| One handoff file for both agents reached 240 KB on its second day and 705 KB after eight. Two branches took the same request number and every check failed | One small file per request, named by UTC time, deleted when done. The check rejects long replies |
| The design doc reached 378 KB, too long to read before each task | The check stops any doc at 50 KB: split it by system |
| Studio had 80 old scripts while the repo had 137, and playtests judged the old game | `docs/PLACE.md` names the commit in the shared place and who syncs it |
| About 50 of 95 handoff requests asked to try or judge one single thing, and 35 of those were still unfinished after up to a week | Similar changes go into one update, which is played once. A broken one is found by halving: 3 more tries for 8 changes |
| Finished models waited a day for an upload that nobody owned | Done means in the game, and the other agent takes over after a day |
| One agent ran out of usage, and its models existed only on that PC | Everything is committed as the script that builds it |
| Free CI minutes ran out after 5 days and about 680 PRs. 38% of merged changes were docs only | Docs-only PRs run only the docs checks |
| Tools couldn't download in cloud containers, so the lint never ran there | `cloud-setup.sh` |
| Tests repeated what the code did and passed while it was wrong | Expected numbers come from the design doc |
| Threads open for days got worse, and each message sent all of their old work again | One thread per task, subagents for parts that stand alone, a new session for each scheduled run |

GitHub Free includes about 2,000 CI minutes a month for private repos, and public repos are free. When they run low, tell Justin: GitHub Pro (3,000), or going public after the secret scan. [Docs](https://docs.github.com/en/billing/concepts/product-billing/github-actions)

---

# The files

```toml file=rokit.toml
[tools]
rojo = "rojo-rbx/rojo@7.8.0"
stylua = "JohnnyMorganz/StyLua@2.7.0"
selene = "Kampfkarren/selene@0.33.0"
luau-lsp = "JohnnyMorganz/luau-lsp@1.71.0"
lune = "lune-org/lune@0.11.2"
```

```json file=default.project.json
{
  "name": "GAME_SLUG",
  "tree": {
    "$className": "DataModel",
    "ReplicatedStorage": { "Shared": { "$path": "src/shared" } },
    "ServerScriptService": { "Server": { "$path": "src/server" } },
    "StarterPlayer": { "StarterPlayerScripts": { "Client": { "$path": "src/client" } } }
  }
}
```

```toml file=selene.toml
std = "roblox"
```

```toml file=stylua.toml
syntax = "Luau"
column_width = 120
line_endings = "Unix"
indent_type = "Tabs"
```

```json file=.luaurc
{ "languageMode": "strict", "lintErrors": true }
```

```text file=.gitattributes
* text=auto eol=lf
*.rbxl binary
*.rbxm binary
```

```text file=.gitignore
# Made by the checks
/build/
/proof/
/.cache/
/sourcemap.json
# Made by cloud-setup.sh
/roblox.yml
# Studio places and lock files. The map lives in Team Create
*.rbxl
*.rbxlx
*.lock
# Secrets and local settings
.env
.env.*
.claude/settings.local.json
.DS_Store
```

```bash file=cloud-setup.sh
#!/usr/bin/env bash
# For cloud containers, where rokit, selene and lune can't download through the proxy but curl can.
# On a PC and in CI, use `rokit install`.
set -euo pipefail
cd "$(dirname "$0")"
bin=${BIN:-/usr/local/bin}
version() { sed -n "s/^$1 = .*@\(.*\)\"/\1/p" rokit.toml; }
tool() { # name, address of its zip after github.com/
	dir=$(mktemp -d)
	curl -sfL -o "$dir/tool.zip" "https://github.com/$2"
	unzip -oq "$dir/tool.zip" -d "$dir"
	install -m 755 "$dir/$1" "$bin/$1"
	rm -r "$dir"
}
v=$(version rojo) && tool rojo "rojo-rbx/rojo/releases/download/v$v/rojo-$v-linux-x86_64.zip"
v=$(version stylua) && tool stylua "JohnnyMorganz/StyLua/releases/download/v$v/stylua-linux-x86_64.zip"
v=$(version lune) && tool lune "lune-org/lune/releases/download/v$v/lune-$v-linux-x86_64.zip"
v=$(version luau-lsp) && tool luau-lsp "JohnnyMorganz/luau-lsp/releases/download/$v/luau-lsp-linux-x86_64.zip"
mkdir -p .cache
curl -sf -o ".cache/globalTypes-$v.d.luau" \
	"https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp/$v/scripts/globalTypes.None.d.luau"
v=$(version selene) && tool selene "Kampfkarren/selene/releases/download/$v/selene-$v-linux.zip"
# Selene's own Roblox rules without class and enum names, which the type check covers.
curl -sf "https://raw.githubusercontent.com/Kampfkarren/selene/$v/selene-lib/default_std/roblox_base.yml" |
	sed 's/^globals:$/globals:\n  Enum:\n    any: true\n  game:\n    any: true\n  workspace:\n    any: true\n  script:\n    any: true\n  plugin:\n    any: true/' >roblox.yml
echo "Tools are ready. Run: lune run check"
```

```bash file=.agents/copy-skills.sh
#!/usr/bin/env bash
# Copies the skills that AGENTS.md names from Justin's account into .agents/skills, where Codex finds them.
# Usage: bash .agents/copy-skills.sh <folder with all of Justin's skills>
set -euo pipefail
from=$(cd "$1" && pwd)
cd "$(dirname "$0")/.."
mkdir -p .agents/skills
for name in $(awk '/^## /{on=/Which skill/} on' AGENTS.md | grep -o '`[a-z-]\+`' | tr -d '`' | sort -u); do
	[ -f "$from/$name/SKILL.md" ] || { echo "Not in $from: $name" && exit 1; }
	rm -rf ".agents/skills/$name"
	cp -r "$from/$name" .agents/skills/
done
git status --short .agents/skills
```

```luau file=.lune/check.luau
-- The one check command: `lune run check`. CI runs exactly this. `lune run check docs` checks only the docs.
local fs = require("@lune/fs")
local net = require("@lune/net")
local process = require("@lune/process")

-- The most bytes a file may have. Codex stops reading AGENTS.md at 32 KiB, and nobody reads a huge doc before a task.
local AGENTS_LIMIT, DOC_LIMIT, REQUEST_LIMIT = 32000, 50000, 4000
-- How many hours a request may wait without an update before the check warns.
local LATE: { [string]: number } = { open = 24, working = 24, blocked = 72, done = 24 }

local problems: { string } = {}

local function finish(step: string)
	if #problems > 0 then
		print(`{table.concat(problems, "\n")}\n\nFAILED: {step}`)
		process.exit(1)
	end
end

local function run(step: string, program: string, args: { string })
	print(`\n== {step}`)
	if not process.exec(program, args, { stdio = "inherit" }).ok then
		print(`\nFAILED: {step}`)
		process.exit(1)
	end
end

local function files(dir: string, ending: string, found: { string }): { string }
	for _, name in if fs.isDir(dir) then fs.readDir(dir) else {} do
		local path = `{dir}/{name}`
		if fs.isDir(path) then
			files(path, ending, found)
		elseif string.sub(name, -#ending) == ending then
			table.insert(found, path)
		end
	end
	table.sort(found)
	return found
end

local function checkSize(path: string, limit: number, advice: string)
	local size = #fs.readFile(path)
	if size > limit then
		table.insert(problems, `{path} has {size} bytes, the limit is {limit}. {advice}`)
	end
end

-- Reads a time such as "2026-12-25 18:30 UTC" as seconds.
local function readTime(text: string): number?
	local year, month, day, hour, min = string.match(text, "^(%d%d%d%d)%-(%d%d)%-(%d%d) (%d%d):(%d%d) UTC")
	if not year then
		return nil
	end
	local function number(digits: string?): number
		return assert(tonumber(digits))
	end
	return os.time({
		year = number(year),
		month = number(month),
		day = number(day),
		hour = number(hour),
		min = number(min),
		sec = 0,
	})
end

local function checkRequest(path: string)
	local function problem(text: string)
		table.insert(problems, `{path}: {text}`)
	end
	if not string.match(path, "/[JD]%d%d%d%d%d%d%d%d%-[%w%-]+%.md$") then
		problem("needs a name such as D12251830-play-the-lifts.md: J or D, then `date -u +%m%d%H%M`")
	end
	local text = fs.readFile(path)
	local function field(name: string): string
		return string.match(text, `\n%- %*%*{name}:%*%*[ \t]*([^\r\n]*)`) or ""
	end
	local status, updated = field("Status"), readTime(field("Updated"))
	local limit = LATE[status]
	if not limit then
		problem("needs a Status: open, working, blocked or done")
	elseif status ~= "open" and field("Reply") == "" then
		problem(`is {status}, so it needs a Reply`)
	end
	local hours = (os.time() - (updated or 0)) / 3600
	if not updated or hours < -1 then
		problem("needs Updated with the real time from `date -u`, such as 2026-12-25 18:30 UTC")
	elseif limit and hours > limit then
		print(`LATE {path}: {status} for {math.floor(hours)} hours without an update`)
	end
end

print("== Docs")
checkSize("AGENTS.md", AGENTS_LIMIT, "Move details into docs/ and link them.")
for _, path in files("docs", ".md", {}) do
	if string.match(path, "^docs/handoff/") then
		checkSize(path, REQUEST_LIMIT, "Replace the old reply instead of adding to it.")
		checkRequest(path)
	else
		checkSize(path, DOC_LIMIT, "Split it by system and link the pieces.")
	end
end
finish("Docs")
if process.args[1] == "docs" then
	print("\nThe docs are fine. The code was not checked.")
	process.exit(0)
end

for _, dir in { ".cache", "build", "proof" } do
	if not fs.isDir(dir) then
		fs.writeDir(dir)
	end
end
local version = assert(string.match(fs.readFile("rokit.toml"), "luau%-lsp@([%d%.]+)"), "No luau-lsp in rokit.toml")
local types = `.cache/globalTypes-{version}.d.luau`
if not fs.isFile(types) then
	local url = "https://raw.githubusercontent.com/JohnnyMorganz/luau-lsp"
	local response = net.request(`{url}/{version}/scripts/globalTypes.None.d.luau`)
	assert(response.ok, `Could not download the Roblox types: HTTP {response.statusCode}`)
	fs.writeFile(types, response.body)
end

run("Sourcemap", "rojo", { "sourcemap", "default.project.json", "--output", "sourcemap.json" })
run("Type check", "luau-lsp", {
	"analyze",
	"--platform=roblox",
	"--sourcemap=sourcemap.json",
	`--definitions:@roblox={types}`,
	"src",
})
run("Format", "stylua", { "--check", "src", "tests", ".lune" })
run("Lint", "selene", { "src" })

print("\n== Client input only enters through src/server/Remotes")
for _, path in files("src", ".luau", {}) do
	for number, line in string.split(fs.readFile(path), "\n") do
		local code = string.split(line, "--")[1]
		local isHandler = string.find(code, "OnServerEvent", 1, true) or string.find(code, "OnServerInvoke", 1, true)
		if isHandler and not string.match(path, "^src/server/Remotes/") then
			table.insert(problems, `{path}:{number}: move this handler to src/server/Remotes and check every argument`)
		end
	end
end
finish("Client input")

run("Build", "rojo", { "build", "default.project.json", "--output", "build/game.rbxl" })
for _, path in files("tests", ".luau", {}) do
	run(`Test {path}`, "lune", { "run", path })
end
print("\nAll checks passed.")
```

```luau file=tests/smoke.luau
-- Opens the built place, confirms the entry scripts are where Roblox runs them, and saves the tree to proof/.
-- It does not run the game: playtest in Studio for that.
local fs = require("@lune/fs")
local roblox = require("@lune/roblox")

local EXPECTED = {
	{ "ServerScriptService", "Server", "Main" },
	{ "ServerScriptService", "Server", "Remotes" },
	{ "StarterPlayer", "StarterPlayerScripts", "Client", "Main" },
	{ "ReplicatedStorage", "Shared", "GameConfig" },
}

local place = roblox.deserializePlace(fs.readFile("build/game.rbxl"))
for _, path in EXPECTED do
	local current: any = place
	for _, name in path do
		current = current:FindFirstChild(name)
		assert(current, `Missing from the built place: {table.concat(path, ".")}`)
	end
end

local lines = {}
for _, instance in place:GetDescendants() do
	table.insert(lines, `{instance:GetFullName()} ({instance.ClassName})`)
end
table.sort(lines)
fs.writeFile("proof/place-tree.txt", `{table.concat(lines, "\n")}\n`)
print(`ok: {#lines} instances, saved to proof/place-tree.txt`)
```

```luau file=src/shared/GameConfig.luau
-- Numbers and names both sides need. Clients can read everything in Shared, so no secrets.
return {
	GameName = "GAME_NAME",
}
```

```luau file=src/server/Main.server.luau
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage.Shared.GameConfig)

print(`{GameConfig.GameName} server started`)
```

```luau file=src/client/Main.client.luau
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameConfig = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("GameConfig"))

print(`{GameConfig.GameName} client started`)
```

```text file=src/server/Remotes/.gitkeep
```

```yaml file=.github/workflows/ci.yml
name: CI

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  workflow_dispatch:

permissions:
  contents: read
  pull-requests: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  check:
    name: check
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: Only dev may go into main
        if: github.base_ref == 'main' && github.head_ref != 'dev'
        run: |
          echo "::error::PRs into main must come from dev. Change this PR's base branch to dev."
          exit 1
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: CompeyDev/setup-rokit@1d9390883f7ebce19d48f5b8d006e11d387c92ab # v0.2.1
        with:
          version: v1.2.0
          cache: true
      - name: Run the checks
        env:
          GH_TOKEN: ${{ github.token }}
          PR: ${{ github.event.pull_request.number }}
        run: |
          files=""
          if [ -n "$PR" ]; then
            files=$(gh api "repos/$GITHUB_REPOSITORY/pulls/$PR/files" --paginate --jq '.[] | (.filename, .previous_filename) | values')
          fi
          if [ -n "$files" ] && ! grep -qvE '^docs/|^\.agents/|^[^/]+\.md$' <<<"$files"; then
            lune run check docs
          else
            lune run check
          fi

  merge:
    name: merge
    needs: check
    # Ready PRs into dev merge once the check passes. Drafts wait. Nothing merges into main by itself.
    if: >-
      github.event_name == 'pull_request' &&
      !github.event.pull_request.draft &&
      github.event.pull_request.base.ref == 'dev' &&
      github.event.pull_request.head.repo.full_name == github.repository
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: write
      pull-requests: write
    steps:
      - name: Squash and merge the commit that was checked
        run: gh pr merge "$PR" --repo "$GITHUB_REPOSITORY" --squash --delete-branch --match-head-commit "$HEAD_SHA"
        env:
          GH_TOKEN: ${{ github.token }}
          PR: ${{ github.event.pull_request.number }}
          HEAD_SHA: ${{ github.event.pull_request.head.sha }}
```

```markdown file=.github/pull_request_template.md
## What changed and why

## How I tested it

- [ ] `lune run check` passes
- [ ] To try when its update is played (list it here), or this doesn't change the game

## Anything the other person should know
```

```markdown file=CLAUDE.md
@AGENTS.md
```

```markdown file=README.md
# GAME_NAME

A Roblox game. The code lives here and syncs into Studio with [Rojo](https://rojo.space). The map, models and UI art live in Studio through Team Create. The design is in [docs/DESIGN.md](docs/DESIGN.md).

## Set up once

1. Install [Git](https://git-scm.com), [Roblox Studio](https://create.roblox.com) and [Rokit](https://github.com/rojo-rbx/rokit#installation), then restart the terminal.
2. Clone this repo and run `rokit install` and `rojo plugin install` in it.
3. Run `lune run check`. It ends with "All checks passed."

## Every time

1. `git switch dev`, `git pull`, `git switch -c feat/your-change`.
2. Edit files in `src/`, never the synced scripts in Studio.
3. To try it, use a local copy of the place, run `rojo serve` and click Connect in Studio's Rojo plugin. Only the agent named in [docs/PLACE.md](docs/PLACE.md) connects Rojo to the shared place.
4. Run `lune run check`, push, open a PR into `dev`. It merges itself when CI passes. A draft waits.

To release, play `dev` in Studio, then tell your agent "release dev to main". Publish only what is in `main`.
```

```markdown file=AGENTS.md
# GAME_NAME: rules for both agents

Justin's agent (Claude) and Danny's agent (Codex) follow this file. `CLAUDE.md` only imports it. Change rules here, in a PR.

## Before you build

- Read [docs/DESIGN.md](docs/DESIGN.md) and [docs/LESSONS.md](docs/LESSONS.md).
- Say in one line what a player will see. If Justin's or Danny's words can mean two things that players would notice, ask one short question and keep working on the rest. Don't ask what any player would expect.
- Their words win over the doc. Fix the doc in the same PR, and mark what you filled in yourself as your choice.
- Where the doc is silent, look up how the reference game does it. Take the feel, never its models, maps, sounds, names or art.
- Look, feel, shop and retention work starts with research in real top games. Link what you used.
- Before you say "can't", "permanent", a price or a limit, read the official docs and link them.

## Who does what

| | Owner |
|---|---|
| Code, rules of the game, saving, screens, CI | Justin's agent |
| Art direction, map, sounds, syncing and playing the shared place | Danny's agent |
| Models | both, with one shared kit of pieces, so nobody can tell who made which |

Change this table when Justin or Danny says so.

- Commit the script or source that builds anything you make. What exists only on one PC is lost when that agent stops.
- Finished means in the game: uploaded, swapped in, synced and played. Plan that last step from the start.
- If something of the other agent's has been blocked for a day, take it over, unless it needs a person.

## One task, one conversation

This saves tokens: each message sends its whole conversation again, and old work in it makes answers worse.

- Every task gets its own thread (Claude) or chat (Codex). Its plan, code and tests stay together there. For a new task, start a new one with a brief: the goal, the files to read, what is ruled out.
- Use subagents without asking for parts that stand alone or print a lot: research, reading many files, logs, long test runs, one model or screen each. Give the same brief, and say how short the answer should be.
- A subagent starts from nothing and its tokens count too. So a step of a few tool calls, or one that needs what you just learned, you do yourself.
- Two that write at the same time get their own branch and worktree, and never the same files.
- Playing an update is one task of its own, not one for each change in it.
- If a single task runs for days, write a short handoff note and go on in a new thread.

## Checks

- Assume every change is broken until a machine proves otherwise. **Before you say a task is done, run `lune run check` and fix the cause of every failure. Never disable a rule or weaken a test.** `stylua src tests .lune` fixes formatting.
- In a cloud container, run `bash cloud-setup.sh` first.
- A test says what the game should do. Take expected numbers from the design doc or the request, never from the code.
- A bug fix comes with a test that fails without it, if that works outside Studio.
- **Play updates, not single changes.** Collect similar changes, such as everything on the shop screens, into one update. Sync it once and play all of it in one go. The check still runs on every PR. If something breaks, play half of the update, then half of that, until you have the change that did it. Take that one out, so the rest can go on.
- The check doesn't run the game. Say what you played and where: Studio, emulator, real server. Otherwise write "built, not tried".
- Play like the players will: huge and silly builds, a new player with nothing, an old save, watching others, a phone, a controller.

## Code

| Path | In Studio | For |
|---|---|---|
| `src/server/` | `ServerScriptService.Server` | Rules, saving, rewards, purchases |
| `src/server/Remotes/` | `ServerScriptService.Server.Remotes` | The only place that receives client input |
| `src/client/` | `StarterPlayerScripts.Client` | Input, camera, screens, effects |
| `src/shared/` | `ReplicatedStorage.Shared` | Constants, types, pure functions. No secrets |
| `tests/` | not synced | Tests that run in Lune |

- Never edit synced scripts in Studio. Rojo overwrites them.
- Never trust the client. The server decides damage, money, ownership and random rolls. Check type, range, ownership and rate of every argument.
- Wrap DataStore, MarketplaceService and HTTP calls in `pcall`. Never overwrite a save after a failed load.
- Grant Robux purchases only in `ProcessReceipt`, safe to run twice. Show exact odds before a paid random item, and respect `PolicyService`.
- Use `task.wait`, `task.spawn` and `task.delay`. Clean up connections and instances when a player or round ends.
- Strict Luau, without `any` or casts to silence an error. No secrets in the repo.
- Every screen works on a phone, a PC, and a TV with only a controller.

## Which skill for what

The skills are in `.agents/skills/`. Read the one that fits before you start that kind of work. Where it differs from this file or the design doc, the skill loses. Never edit one here: Justin's agent copies them from Justin's account.

| Work | Skill |
|---|---|
| New genre, what works in it | `game-genre-research` |
| Core loop, retention, shop, "is this fun?" | `game-design-playbook` |
| Prices, rewards, how fast players progress | `roblox-economy-pacing` |
| New map or level | `map-generation-workflow` |
| Dress a map, scene or background | `kitbash-clay-pass` |
| 3D model of a prop, building or character | `design-spec-modeling` |
| Mechanical model, such as a crane, robot or gun | `design-spec-modeling` for the spec, then `detail-pass-part-modeling` to build it |
| Plan or judge an effect | `layered-vfx` |
| Build one effect in many colors | `white-layer-vfx` |
| Effects in glowing anime style | `anime-vfx` |
| Any sound | `layered-sound-design` |
| New screen, or a new look for one | `roblox-ui-creation` |
| Check a screen after building it | `game-ui-checks` |
| Stiff animation, feet on slopes, hands on items | `roblox-ik-animations` |
| Lag from models, or before a map ships | `roblox-model-perf-pass` |
| Lag from scripts | no skill, start with the [MicroProfiler](https://create.roblox.com/docs/performance-optimization/microprofiler) |
| Icon or thumbnail | `roblox-thumbnail` |
| Justin or Danny sends a tutorial video | `video-to-skill` |
| New Roblox game with Danny | `roblox-project-setup` |
| New repo that isn't a Roblox game | `all-code-is-slop` |

One new item from start to finish: `design-spec-modeling`, `detail-pass-part-modeling`, `layered-vfx`, `layered-sound-design`, `roblox-model-perf-pass`.

## The shared place

[docs/PLACE.md](docs/PLACE.md) says which commit is in it and how to sync. It doesn't update from GitHub by itself. Before you judge something in Studio, check that the commit there has it.

## The loop

Both agents do this at the start of a session, and every hour while they work alone.

1. Pull `dev` and run `lune run check`. If `dev` is broken, fix that first.
2. Answer your inbox in `docs/handoff/`: files with `J` are for Justin's agent, `D` for Danny's agent. Read the replies to your own requests and delete the ones that are done. Git keeps the history.
3. Pick one thing: something broken in a playtest, then a request, then the next item in the design doc. Check open PRs so that two don't build the same. Don't invent features. Nothing left? Stop.
4. Build it, prove it, open the PR. Say in it what to try in the game.
5. When Justin or Danny corrects something, write what they meant into `docs/LESSONS.md`.
6. After three failed tries, set it to `blocked`, write what you tried, and take the next thing.

**A request** is one file, named with the inbox letter, `date -u +%m%d%H%M` and a few words, such as `docs/handoff/D12251830-play-the-lifts.md`:

    # Play the lifts
    - **Status:** open
    - **Updated:** 2026-12-25 18:30 UTC, by Claude
    - **Reply:**

    What you need, where it goes, and how you will know it works.

Status is `open`, `working`, `blocked` or `done`. Replace the reply, never add to an old one. Justin and Danny never carry messages between the agents.

## Branches

- `main` is what gets published. `dev` collects finished work. Never push to either directly.
- Branch from `dev` (`feat/...`, `fix/...`) and open a PR into `dev`. One PR does one thing. It merges itself when CI passes.
- Open a draft for anything unfinished, or that a person has to see first.
- On a conflict keep what both sides wanted. Never force-push a branch someone else uses.
- Release only when a person asks: PR from `dev` into `main`, wait for CI, `gh pr merge --merge`.

## Only a person decides

Publishing, spending Robux, inviting anyone new, what a player gets for real money, changing the save format, a new dependency, and changes to `.github/` or the checks.
```

```markdown file=docs/DESIGN.md
# GAME_NAME: design

**In one sentence:**

**Feels like:** (the reference game; where this doc is silent, start from how that game does it)

**What players do, minute by minute:**

**Why they come back tomorrow:**

**What costs Robux, and how much it may help in play:**

## Decided

| What | Who, when |
|---|---|

## Undecided: ask before building

| Question | Asked |
|---|---|

## Filled in by an agent

| Choice | Why |
|---|---|
```

```markdown file=docs/LESSONS.md
# Lessons

What Justin and Danny corrected, so that nobody has to say it twice. Write what they meant, not their exact words, in the same PR as the fix. If a lesson comes back, rewrite it, because the old text didn't work. Merge duplicates, delete what a newer decision replaced.

Each one: what they meant, what to do, and the test that catches it (or who looks at what).

These came along from their last game:

1. **Listen for the point behind a correction.** Apply it to all similar work. Check: the lesson makes sense without the original message.
2. **Answer a question without changing anything.** "How does this work?" is not a request to change it. Check: the PR names the request it answers.
3. **Solve the problem they named, without a new limit.** No extra cap or cooldown they didn't ask for. Check: the PR lists every new limit.
4. **Fix what falls short before reporting it.** "Still weaker" in a report means it isn't done. Check: look for "still" and "not yet" before sending.
5. **References show the quality, never a design to copy.** Say why the reference works, then reach that with your own design.
6. **Finished means it feels like a game.** Look, sound and feedback are part of done. Compare it with the reference game.
7. **Judge things where players see them:** from their camera, in the game's light, next to a player, stacked with others, in motion.
8. **Show it running in Roblox before calling it right.** Renders and simulations said "works" when Studio didn't.
9. **Screens are designed before they are coded,** and never near-black.
10. **Prices come from research, not from Justin.**
```

```markdown file=docs/PLACE.md
# The shared place

It does not update from GitHub by itself. This page says what is in it. **Danny's agent syncs it.** Nobody else connects Rojo to it.

| | Commit of `dev` | Studio version | When (UTC) |
|---|---|---|---|
| Shared place | | | |
| Published game | | | |

## Sync

Sync when an update is complete, not after every PR. The PRs merged since the commit above say what to try.

1. Check that nobody is working in the place. Save a version first: that is the way back.
2. Pull `dev`, run `lune run check`, then `rojo serve` and Connect. Disconnect when it is done.
3. Save, close, reopen. Compare every script with the commit. Play the whole update in one go. If something breaks, halve it as `AGENTS.md` says.
4. Fill in the table above in a PR. Replace the row, don't add one.

Never sync while someone is publishing. Only Justin or Danny publishes.
```