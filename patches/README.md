# Patches

## libuv-2cadaa401670.patch

- Origin: libuv project, commit `2cadaa40167050baf7c6905ac897e6fb57afb2c6` (short hash `2cadaa401670`), "win: fix unique named pipes to work inside Windows AppContainer (#5181)". The commit message says it fixes libuv issue #5178.
- Licence: libuv is MIT-licensed. The patch keeps that licence.
- Patch file, unchanged from upstream: https://github.com/libuv/libuv/commit/2cadaa40167050baf7c6905ac897e6fb57afb2c6.patch
- Commit page: https://github.com/libuv/libuv/commit/2cadaa40167050baf7c6905ac897e6fb57afb2c6
- Contained in libuv v1.53.0: https://github.com/libuv/libuv/releases/tag/v1.53.0
- Related Node.js issue: https://github.com/nodejs/node/issues/66374
- SHA-256 of this file: `69C9776D5D93346620E71019AD8931E949427D06D4DCA1213F3F517AF9027327`

### Applied part

Only the `src/win/pipe.c` part of the commit is applied to `deps/uv` (the workflow uses `--include=deps/uv/src/win/pipe.c`). The rest of the commit is **not** applied:

- `.github/workflows/CI-win.yml`
- `CMakeLists.txt`
- `test/appcontainer.c`, `test/task.h`, `test/test-fs-readdir.c`, `test/test-fs.c`, `test/test-pipe-connect-multiple.c`, `test/test-spawn.c`, `test/test-tcp-write-fail.c`

The patch file itself is not edited; the include filter is applied by `git apply` when the workflow runs.

## libuv-b05973ed36b2.patch

Unmodified [upstream change #5279](https://github.com/libuv/libuv/commit/b05973ed36b2de7ca51a3dca9cfa9160b42fe34d), MIT, limited to src/win/thread.c. SHA-256 `2818a742acc11f518ec6f6b14fb109594959136f69b285fd028b23b96d5cc19c`.

Windows reserves the explicit stack size and commits pages on demand. This affects threads with explicit stack sizes beyond the libuv pool. Keep the four-worker default. Review both patches on a version change. An existing marker, digest mismatch or failed context check stops the build for review.
