# The shared place

**It does not exist yet.** Justin has to create it first. Until then, build from `dev` with `lune run build`, and skip the sync steps.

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
