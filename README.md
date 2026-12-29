# node-builder

GitHub Actions workflow that builds Node.js v24 for Windows x64 with two libuv patches and a rebranded `node.exe` icon and version resource, and uploads a tested codesbx3 candidate for sandbox validation.

**Not an official Node.js release.** Builds from this repository are community builds and are not provided, supported or endorsed by the Node.js project.

## What this is

- The workflow downloads the Node.js source tarball from nodejs.org and checks its SHA-256 against the official `SHASUMS256.txt` before extracting it outside the checkout.
- The pipe patch is `patches/libuv-2cadaa401670.patch`. The patch is the upstream libuv commit `2cadaa40167050baf7c6905ac897e6fb57afb2c6` ("win: fix unique named pipes to work inside Windows AppContainer (#5181)"), unchanged.
- Only the `src/win/pipe.c` part of that commit is applied to `deps/uv`. The rest of the commit (`.github/workflows/CI-win.yml`, `CMakeLists.txt` and the `test/` files) is **not** applied. The workflow uses `--include=deps/uv/src/win/pipe.c`.
- Before the build, it also rebrands the `node.exe` resources (workflow step 2b). `src/res/node.ico` is replaced with `branding/icon.ico`. In `src/res/node.rc`, the `CompanyName`, `ProductName` and `FileDescription` strings are set to code-sbx values and a `Comments` string is added. Node's `LegalCopyright` string is kept unchanged.
- It builds a release x64 `node.exe` without code signing, runs a smoke test and a subset of Node.js's own pipe and child-process tests, and uploads an artifact with `node.exe`, Node's `LICENSE`, `runtime.json`, `BUILD-INFO.txt` and `SHA256SUMS`.

## Why it exists

Inside a Windows AppContainer, pipes must use the `\\.\pipe\LOCAL\` prefix. The libuv commit changes how unique pipe names are built so that they include `\LOCAL\` when the process runs inside an AppContainer. Node.js issue [nodejs/node#66374](https://github.com/nodejs/node/issues/66374), titled "Backport libuv 1.53.0 (Windows AppContainer named-pipe fix) to v24.x", asked for that fix to be backported to Node.js v24. It was closed as "not planned" on 2026-09-28. The libuv fix commit is contained in libuv v1.53.0.

This build is intended to fix the AppContainer named-pipe hang in Node.js v24. It has not been verified against that hang yet, and nothing here guarantees that it does.

## How to verify a download

1. Check the file hash against `SHA256SUMS` from the same candidate artifact:

   ```powershell
   (Get-FileHash -Algorithm SHA256 .\node.exe).Hash
   Select-String -Path .\SHA256SUMS -SimpleMatch 'node.exe'
   ```

2. Verify the build provenance attestation with the GitHub CLI:

   ```
   gh attestation verify node.exe --repo skttr87/node-builder
   ```

A matching hash shows the file is the one listed in `SHA256SUMS`. It does not, by itself, show that the build is trustworthy; use the attestation check for the build origin.

## Running the workflow

Dispatch **Build codesbx3 candidate** on the reviewed candidate ref with `node_version=v24.22.3`. Confirm the selected ref contains this workflow before dispatch. The previous workflow publishes a codesbx2 prerelease. This candidate workflow creates no tags or releases. Download the artifact and verify its commit and attestation before sandbox testing.

The [stack patch](patches/README.md#libuv-b05973ed36b2patch) addresses initial private commitment. Five fresh processes measure the change on first async file lookup with four workers. A median increase of 16 MiB or more blocks upload for investigation. This provisional threshold is half the observed codesbx2 increase. Working set and startup are reported separately. The check also exercises real paths, missing files, child output, worker messages and concurrent compression. Run `scripts/check-runtime.py` with an existing verified executable path, output JSON path and `--baseline` to measure a control without the threshold.

The Windows runner cannot establish behavior in a restricted AppContainer. Test on the target sandbox before considering publication. Keep the prior binary available for rollback.

## Licences

- The files in this repository (workflow, patch notes and this README) are licensed under the Apache License, Version 2.0. See `LICENSE`.
- `branding/icon.ico` is this project's own asset, licensed under the Apache License, Version 2.0 like the rest of this repository. It is the icon embedded in the built `node.exe`.
- Node.js keeps its own licence (MIT, with the licences of its bundled dependencies). Node's `LICENSE` is shipped next to `node.exe` in each release.
- Each libuv patch keeps libuv's MIT licence. See `patches/README.md`.

## Trademarks

"Node.js" is used here only to describe the software that is built. Node.js trademarks belong to their respective owners. This project is not affiliated with, endorsed by or sponsored by the Node.js project or the OpenJS Foundation. The Node.js logo is not used.
