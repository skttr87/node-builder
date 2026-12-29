"""Windows Node candidate check. Run on a verified executable only."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
import time


class Counters(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in
        'peak_ws ws peak_paged paged peak_nonpaged nonpaged pagefile peak_pagefile private'.split()
    ]


def sample(proc):
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    if not kernel.K32GetProcessMemoryInfo(wintypes.HANDLE(int(proc._handle)),
                                         ctypes.byref(counters), counters.cb):
        raise ctypes.WinError()
    return {'private': counters.private, 'working_set': counters.ws}


PROBE = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const cp = require('node:child_process');
const zlib = require('node:zlib');
const {promisify} = require('node:util');
const {Worker} = require('node:worker_threads');
let phase = 0;
const ready = () => console.log('ready');
process.stdin.on('data', async () => {
  if (++phase === 1) {
    const resolved = await fs.promises.realpath('.');
    assert.equal(resolved, fs.realpathSync.native('.'));
    assert.equal(resolved, fs.realpathSync('.'));
    await assert.rejects(fs.promises.realpath('missing'), {code:'ENOENT'});
    ready();
    return;
  }
  assert.equal(cp.execFileSync(process.execPath, ['-e','process.stdout.write("ok")'],
    {encoding:'utf8', timeout:10000}), 'ok');
  const ignored = cp.spawnSync(process.execPath, ['-e','process.stdout.write(Buffer.alloc(1048576))'],
    {stdio:'ignore', timeout:10000});
  assert.equal(ignored.status, 0);
  const worker = new Worker("require('node:worker_threads').parentPort.postMessage('ok')", {eval:true});
  const message = require('node:events').once(worker, 'message');
  const exit = require('node:events').once(worker, 'exit');
  assert.deepEqual(await message, ['ok']);
  assert.deepEqual(await exit, [0]);
  const data = Buffer.alloc(1024 * 1024, 65);
  await Promise.all(Array.from({length:12}, async () => {
    const compressed = await promisify(zlib.gzip)(data);
    assert.deepEqual(await promisify(zlib.gunzip)(compressed), data);
  }));
  process.stdin.destroy();
});
ready();
"""


def trial(exe, cwd):
    env = os.environ.copy()
    env['UV_THREADPOOL_SIZE'] = '4'
    env.pop('NODE_OPTIONS', None)
    start = time.perf_counter()
    with subprocess.Popen([exe, '-e', PROBE], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          env=env, cwd=cwd) as proc:
        try:
            readings = []
            for _ in range(2):
                if proc.stdout.readline().strip() != b'ready':
                    raise RuntimeError('Node probe ended before its memory sample')
                readings.append(sample(proc))
                if len(readings) == 1:
                    startup = (time.perf_counter() - start) * 1000
                proc.stdin.write(b'go\n')
                proc.stdin.flush()
            if proc.wait(timeout=30):
                raise RuntimeError('Node functionality check failed')
        finally:
            if proc.poll() is None:
                proc.kill()
    before, after = readings
    return {'startup_ms': round(startup, 2), 'before': before, 'after': after,
            'private_delta_mib': round((after['private'] - before['private']) / 1048576, 3)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('executable', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--baseline', action='store_true', help='Measure without enforcing the candidate threshold')
    args = parser.parse_args()
    exe = args.executable.resolve(strict=True)
    with tempfile.TemporaryDirectory(dir=args.output.resolve().parent) as cwd:
        rows = [trial(exe, cwd) for _ in range(5)]
    median = statistics.median(row['private_delta_mib'] for row in rows)
    stats = {'pool_size': 4, 'node_bytes': exe.stat().st_size, 'trials': rows,
             'median_private_delta_mib': median,
             'median_startup_ms': statistics.median(row['startup_ms'] for row in rows)}
    args.output.write_text(json.dumps(stats, indent=2) + '\n', encoding='utf-8')
    print(f'Private commit growth after async lookup with four workers: {median} MiB')
    if not args.baseline and median >= 16:
        raise SystemExit('Investigate worker stack commitment before uploading this candidate')


if __name__ == '__main__':
    main()
