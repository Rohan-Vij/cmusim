import { spawn, type ChildProcess } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as THREE from 'three';
import { NetClient } from '../../src/net/client.ts';
import type { PlayerState } from '../../src/player/state.ts';

const serverDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

export interface ServerProc {
  port: number;
  proc: ChildProcess;
  output: string[];
  /** hard kill (TerminateProcess on Windows): no shutdown handler runs */
  kill(): Promise<void>;
}

/** Start the real server (node server/index.ts) on a free port, or `port`. */
export async function startServerProc(opts: { dataDir: string | null; port?: number; args?: string[]; env?: Record<string, string> }): Promise<ServerProc> {
  const args = ['index.ts', '--port', String(opts.port ?? 0), '--data', opts.dataDir ?? 'none', ...(opts.args ?? [])];
  const proc = spawn(process.execPath, args, { cwd: serverDir, stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, ...opts.env } });
  const output: string[] = [];
  const port = await new Promise<number>((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error(`server did not start:\n${output.join('')}`)), 10000);
    let buf = '';
    proc.stdout!.on('data', (d: Buffer) => {
      const s = d.toString();
      output.push(s);
      buf += s;
      const m = /\{"listening":(\d+)\}/.exec(buf);
      if (m) { clearTimeout(timer); resolve(Number(m[1])); }
    });
    proc.stderr!.on('data', (d: Buffer) => output.push(d.toString()));
    proc.once('exit', (code) => { clearTimeout(timer); reject(new Error(`server exited ${code}:\n${output.join('')}`)); });
  });
  return {
    port, proc, output,
    kill: () => new Promise<void>((resolve) => {
      // already gone (a killed child has signalCode set and exitCode null)
      if (proc.exitCode !== null || proc.signalCode !== null) { resolve(); return; }
      proc.once('exit', () => resolve());
      proc.kill('SIGKILL');
    }),
  };
}

export function tempDir(label: string): string {
  return fs.mkdtempSync(path.join(os.tmpdir(), `cmusim-${label}-`));
}

export const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export async function waitFor<T>(fn: () => T | undefined | null | false, timeout = 5000, what = 'condition'): Promise<T> {
  const t0 = Date.now();
  for (;;) {
    const v = fn();
    if (v) return v;
    if (Date.now() - t0 > timeout) throw new Error(`timed out waiting for ${what}`);
    await sleep(10);
  }
}

/** A NetClient driven by a fake local player, ticked by a timer like a render loop (60 Hz). */
export function botClient(url: string, name: string, at = new THREE.Vector3()) {
  const state: PlayerState = {
    position: at.clone(), velocity: new THREE.Vector3(), heading: 0, pitch: 0, grounded: true, mode: 'walk', speed: 0,
  };
  const logs: string[] = [];
  const client = new NetClient({ url, source: { getState: () => state }, name, log: (m) => logs.push(m) });
  let last = performance.now();
  const timer = setInterval(() => {
    const now = performance.now();
    client.update((now - last) / 1000, now);
    last = now;
  }, 16);
  return {
    client, state, logs,
    close() { clearInterval(timer); client.disconnect(); },
  };
}

/** Raw WebSocket client collecting parsed messages. */
export async function rawClient(url: string, hello: Record<string, unknown> | null = { t: 'hello', v: 1, name: 'raw' }) {
  const ws = new WebSocket(url);
  const msgs: Record<string, any>[] = [];
  let closed: { code: number; reason: string } | null = null;
  ws.onmessage = (e) => { try { msgs.push(JSON.parse(String(e.data))); } catch { /* ignore */ } };
  ws.onclose = (e) => { closed = { code: e.code, reason: e.reason }; };
  await new Promise<void>((resolve, reject) => {
    ws.onopen = () => resolve();
    ws.onerror = () => reject(new Error('connect failed'));
  });
  if (hello) ws.send(JSON.stringify(hello));
  return {
    ws, msgs,
    get closed() { return closed; },
    send: (m: unknown) => ws.send(typeof m === 'string' ? m : JSON.stringify(m)),
    find: (pred: (m: Record<string, any>) => boolean) => msgs.find(pred),
    close: () => ws.close(),
  };
}
