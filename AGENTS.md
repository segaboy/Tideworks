# Tideworks development

Read [README.md](README.md), [worker tests](docs/workers.md) and the
[BootHush game guide](https://github.com/segaboy/boothush/blob/a85c1858469b8ab95043ed1b6d7faf7745da7e95/docs/game-development.md).
Inspect the game and engine checkouts separately before editing.

- Keep the game ID in `game.json` stable. Check the minimum BootHush revision
  and v10 inventory in `project.lock.json` before building. Resolve both
  board files against `BOOTHUSH_ROOT`. Review hardware changes explicitly.
- Keep game logic on the guest. Document and test each worker's contribution.
  Make runtime fixes and their regressions in the separate BootHush checkout.
- Use the README campaign recipe with a fresh output directory. Keep private
  media outside Git and use the workspace's `Builds/` for evidence and local
  packages. Preserve the last passing build.
- Run the project check, art tests and bounded Vault and campaign replays
  headlessly. Report the tested engine, host, output path and image manifest
  SHA-256. The Windows play folder is a native build.
  Use interactive play only when requested. Never publish as part of a build.
