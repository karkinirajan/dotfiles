#!/usr/bin/env node
// Get an OpenRouter API key through OAuth PKCE, for a project with no web callback.
// Docs: https://openrouter.ai/docs/guides/overview/auth/oauth
//
//   node openrouter-oauth.mjs start           print the authorization link
//   node openrouter-oauth.mjs finish <code>   exchange the one-time code, write OPENROUTER_API_KEY
//
// Dependency-free (Node 22+). Run it from inside the project: files go to the git root.
// The key is never printed. The PKCE verifier lives in .openrouter-pkce (mode 600) until
// "finish" succeeds. The key goes to .env, or to .env.local when .env is tracked by git.
// OPENROUTER_BASE_URL overrides https://openrouter.ai and exists for tests only.

import { execFileSync } from 'node:child_process';
import { createHash, randomBytes } from 'node:crypto';
import {
  appendFileSync, chmodSync, existsSync, readdirSync, readFileSync, renameSync, unlinkSync, writeFileSync,
} from 'node:fs';
import { basename, join } from 'node:path';

const BASE = (process.env.OPENROUTER_BASE_URL || 'https://openrouter.ai').replace(/\/+$/, '');
const KEY_NAME = 'OPENROUTER_API_KEY';
const PKCE_FILE = '.openrouter-pkce';

function die(message) {
  console.error(message);
  process.exit(1);
}

function git(args, cwd) {
  try {
    return execFileSync('git', args, { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
  } catch {
    return null;
  }
}

const root = git(['rev-parse', '--show-toplevel'], process.cwd()) || process.cwd();
const inGit = git(['rev-parse', '--is-inside-work-tree'], root) === 'true';

const isTracked = (file) => inGit && Boolean(git(['ls-files', '--', file], root));
const isIgnored = (file) => git(['check-ignore', '-q', '--', file], root) !== null;

function appendLine(file, line) {
  const path = join(root, file);
  const current = existsSync(path) ? readFileSync(path, 'utf8') : '';
  const lead = current === '' || current.endsWith('\n') ? '' : '\n';
  appendFileSync(path, `${lead}${line}\n`);
}

// A secret file must be untracked and ignored before anything is written to it.
function ensureIgnored(file) {
  if (!inGit) return;
  if (isTracked(file)) die(`${file} is tracked by git. Untrack it first (git rm --cached ${file}).`);
  if (!isIgnored(file)) {
    appendLine('.gitignore', file);
    if (!isIgnored(file)) die(`${file} is still not ignored after editing .gitignore. Check its patterns.`);
  }
}

function ensureDockerignored(file) {
  const hasDockerfile = readdirSync(root).some((name) => name.startsWith('Dockerfile'));
  if (!hasDockerfile) return;
  const path = join(root, '.dockerignore');
  const lines = existsSync(path) ? readFileSync(path, 'utf8').split('\n').map((l) => l.trim()) : [];
  if (!lines.includes(file)) appendLine('.dockerignore', file);
}

// Write through a mode-600 temp file so the secret is never readable by others.
function writeSecret(path, text) {
  const tmp = `${path}.tmp-${process.pid}`;
  writeFileSync(tmp, text, { mode: 0o600, flag: 'wx' });
  chmodSync(tmp, 0o600);
  renameSync(tmp, path);
}

function start() {
  const pkce = join(root, PKCE_FILE);
  if (existsSync(pkce) && !process.argv.includes('--force')) {
    die(`A link is already outstanding (${PKCE_FILE} exists). Use it with "finish <code>", or run "start --force" for a new one.`);
  }
  ensureIgnored(PKCE_FILE);
  const verifier = randomBytes(32).toString('base64url');
  const challenge = createHash('sha256').update(verifier).digest('base64url');
  if (existsSync(pkce)) unlinkSync(pkce);
  writeSecret(pkce, verifier);
  const label = encodeURIComponent(basename(root));
  console.log(`${BASE}/auth?code_challenge=${challenge}&code_challenge_method=S256&key_label=${label}&limit=10&expiration=30-days`);
}

async function finish(rawCode) {
  const code = (rawCode || '').trim();
  if (!code) die('Usage: openrouter-oauth.mjs finish <code>');
  const pkce = join(root, PKCE_FILE);
  if (!existsSync(pkce)) die('No pending link. Run "start" first.');
  const verifier = readFileSync(pkce, 'utf8').trim();

  // Make the key file safe first: the code works once, so nothing may fail after the exchange.
  const keyFile = isTracked('.env') ? '.env.local' : '.env';
  ensureIgnored(keyFile);
  ensureDockerignored(keyFile);

  let res;
  try {
    res = await fetch(`${BASE}/api/v1/auth/keys`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code, code_verifier: verifier, code_challenge_method: 'S256' }),
      signal: AbortSignal.timeout(30_000),
    });
  } catch (err) {
    die(`Could not reach OpenRouter: ${err.message}. The pending link is kept; try "finish" again.`);
  }
  const body = await res.json().catch(() => ({}));
  if (res.status === 400 || res.status === 403) {
    unlinkSync(pkce);
    die('The code was invalid, expired or already used. Run "start" again for a new link.');
  }
  if (!res.ok) die(`Exchange failed: HTTP ${res.status}${body?.error?.message ? ` (${body.error.message})` : ''}.`);
  if (typeof body.key !== 'string' || body.key === '') die('Exchange returned no key.');

  try {
    const path = join(root, keyFile);
    const existing = existsSync(path) ? readFileSync(path, 'utf8').split('\n') : [];
    const out = [];
    let replaced = false;
    for (const line of existing) {
      if (/^\s*(export\s+)?OPENROUTER_API_KEY=/.test(line)) {
        if (!replaced) out.push(`${KEY_NAME}=${body.key}`);
        replaced = true;
      } else {
        out.push(line);
      }
    }
    if (!replaced) {
      while (out.length && out[out.length - 1] === '') out.pop();
      out.push(`${KEY_NAME}=${body.key}`);
    }
    writeSecret(path, `${out.join('\n').replace(/\n*$/, '')}\n`);
  } catch (err) {
    die(`The key was created but could not be saved (${err.message}). Revoke it at https://openrouter.ai/settings/keys, then run "start" again.`);
  }
  unlinkSync(pkce);
  console.log(`Saved ${KEY_NAME} to ${keyFile} (mode 600). The key was not printed.`);
}

const [command, arg] = process.argv.slice(2);
if (command === 'start') start();
else if (command === 'finish') await finish(arg);
else die('Usage: openrouter-oauth.mjs start | finish <code>');
