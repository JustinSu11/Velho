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
