#!/usr/bin/env bash
# Publishes a place file to Roblox, then waits until Roblox confirms it.
# Usage: ROBLOX_API_KEY=... ROBLOX_PLACE_ID=... publish.sh file.rbxl
# Docs: https://create.roblox.com/docs/cloud/guides/usage-place-publishing
set -euo pipefail
file=$1
api=${ROBLOX_API:-https://apis.roblox.com/assets/v1}

fail() { echo "::error::$1"; exit 1; }
[[ -n "${ROBLOX_API_KEY:-}" ]] || fail "The ROBLOX_API_KEY secret is missing from the 'roblox' environment."
[[ "${ROBLOX_PLACE_ID:-}" =~ ^[0-9]+$ ]] || fail "The ROBLOX_PLACE_ID variable must be the place's number."

# Prints the response body. The key goes in through stdin, so it never shows in a process list.
call() {
	local out code
	out=$(curl -sS --max-time 120 -H @- -w '\n%{http_code}' "$@" <<<"x-api-key: $ROBLOX_API_KEY") || return 1
	code=${out##*$'\n'}
	out=${out%$'\n'*}
	[[ $code == 2* ]] || { echo "HTTP $code: $out" >&2; return 1; }
	echo "$out"
}

started=$(call -X PATCH "$api/assets/$ROBLOX_PLACE_ID" \
	--form-string "request={\"assetId\": $ROBLOX_PLACE_ID, \"assetType\": \"Place\", \"published\": true}" \
	-F "fileContent=@$file;type=application/octet-stream") || fail "Roblox refused the upload. Check the key's permission and the place ID."
operation=$(jq -r '.path // empty' <<<"$started")
[[ -n $operation ]] || fail "Unexpected answer from Roblox: $started"

for _ in {1..30}; do
	# A failed status check is retried. The upload itself never is.
	status=$(call "$api/$operation") || status='{}'
	if [[ $(jq -r '.done // false' <<<"$status") == true ]]; then
		[[ $(jq -r '.response.isPublished // false' <<<"$status") == true ]] || fail "Roblox didn't publish it: $status"
		echo "Published version $(jq -r .response.revisionId <<<"$status"): https://www.roblox.com/games/$ROBLOX_PLACE_ID" | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"
		exit 0
	fi
	sleep "${POLL_SECONDS:-5}"
done
fail "Roblox didn't confirm the publish in time. Check the place's version history before trying again."
