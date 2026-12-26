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
