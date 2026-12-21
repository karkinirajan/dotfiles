#!/usr/bin/env node
// ai: one front door for the agent CLIs on this machine (Claude Code, Codex,
// Antigravity's agy, Hermes). It picks an agent and a model for the task from
// routes.json, runs it, and tries the next candidate when one fails.
//
//   ai "why does the login test fail"          pick the role from the prompt
//   ai --role review "check the last commit"   force a role
//   ai -i shot.png "what is wrong here"        images and documents go to a vision route
//   ai --check "npm test" "fix the login"      accept an answer only when the check passes
//   ai --dry-run "..."                         show the commands, run nothing
//   ai routes | ai doctor | ai update openclaw
//
// Needs Node 22 or newer. No packages. The key is never printed.
import { spawnSync } from 'node:child_process';
import { accessSync, constants, existsSync, readFileSync, realpathSync } from 'node:fs';
import { homedir } from 'node:os';
import { delimiter, dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(realpathSync(fileURLToPath(import.meta.url)));
const ROUTES_FILE = process.env.AI_ROUTES_FILE || join(HERE, 'routes.json');
const MEDIA = /\.(png|jpe?g|gif|webp|bmp|heic|pdf|mp4|mov|webm|mkv|mp3|wav|m4a|ogg|flac)\b/i;
const API = process.env.OPENROUTER_BASE_URL || 'https://openrouter.ai/api/v1';
const AGENTS = ['claude', 'codex', 'agy', 'hermes'];
const CHECK_LINES = 60; // what the next candidate sees of a failed check: enough for the error, not the whole log
const CHECK_CHARS = 6000;
const NPM = process.env.AI_NPM || '/usr/bin/npm';

const note = (m) => process.stderr.write(`ai: ${m}\n`);
const die = (m, code = 2) => { note(m); process.exit(code); };

const USAGE = `usage: ai [options] [--] PROMPT...
       ai routes | doctor | update openclaw

  --role ROLE      plan, code, ladder, review, vision, long, quick or free (default: chosen from the prompt)
  --agent NAME     skip routing: claude, codex, agy or hermes
  --model NAME     with --agent: the model that agent should use
  -i, --image FILE attach an image, PDF, audio or video file (repeatable)
  --check COMMAND  run COMMAND in a shell after an agent finishes; when it fails, the next
                   candidate continues from there and is shown the end of the output
  --read-only      never let an agent edit files
  -n, --dry-run    print the commands and run nothing
  -h, --help       this text

With no prompt, the prompt is read from standard input.`;

function parse(argv) {
  const o = { images: [], words: [] };
  const value = (i, flag) => {
    if (i >= argv.length) die(`${flag} needs a value`);
    return argv[i];
  };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--') { o.words.push(...argv.slice(i + 1)); break; }
    else if (a === '-h' || a === '--help') o.help = true;
    else if (a === '-n' || a === '--dry-run') o.dry = true;
    else if (a === '--read-only') o.readOnly = true;
    else if (a === '--check') o.check = value(++i, a);
    else if (a === '--role') o.role = value(++i, a);
    else if (a === '--agent') o.agent = value(++i, a);
    else if (a === '--model') o.model = value(++i, a);
    else if (a === '-i' || a === '--image') o.images.push(value(++i, a));
    else if (a.startsWith('-') && a.length > 1) die(`unknown option ${a} (put -- before a prompt that starts with a dash)`);
    else o.words.push(a);
  }
  return o;
}

function loadRoutes() {
  let cfg;
  try { cfg = JSON.parse(readFileSync(ROUTES_FILE, 'utf8')); }
  catch (e) { die(`cannot read ${ROUTES_FILE}: ${e.message}`); }
  for (const [role, def] of Object.entries(cfg.roles ?? {})) {
    if (!Array.isArray(def.route) || def.route.length === 0) die(`role ${role} has no route`);
    for (const c of def.route) {
      if (!AGENTS.includes(c.agent)) die(`role ${role}: unknown agent ${c.agent}`);
      if (c.effort && !['claude', 'codex'].includes(c.agent)) die(`role ${role}: ${c.agent} takes no effort`);
    }
  }
  if (!cfg.roles?.[cfg.default_role]) die(`default_role ${cfg.default_role} is not a role`);
  for (const r of cfg.rules ?? []) if (!cfg.roles[r.role]) die(`a rule points at unknown role ${r.role}`);
  return cfg;
}

export function pickRole(cfg, prompt, images) {
  const media = images.length > 0 || MEDIA.test(prompt);
  const words = prompt.trim().split(/\s+/).filter(Boolean).length;
  for (const r of cfg.rules ?? []) {
    if (r.media && media) return { role: r.role, why: 'a media file is attached' };
    if (r.match && new RegExp(r.match, 'i').test(prompt)) return { role: r.role, why: `matched /${r.match}/` };
    if (r.maxWords && words <= r.maxWords) return { role: r.role, why: `${words} words or fewer` };
  }
  return { role: cfg.default_role, why: 'no rule matched' };
}

const dirs = (files) => [...new Set(files.map((f) => dirname(f)))].flatMap((d) => ['--add-dir', d]);

// The command line for one candidate, or null when that agent cannot take the input.
export function command(c, prompt, images, readOnly) {
  const mode = readOnly ? 'read' : c.mode;
  const withFiles = images.length ? `${prompt}\n\nAttached files:\n${images.join('\n')}` : prompt;
  const model = (flag) => (c.model ? [flag, c.model] : []);
  const effort = (...flag) => (c.effort ? flag : []);
  switch (c.agent) {
    case 'claude':
      return ['claude', ['-p', withFiles, ...model('--model'), ...effort('--effort', c.effort), ...(mode === 'read' ? ['--permission-mode', 'plan'] : []), ...dirs(images)]];
    case 'codex':
      // -i takes a list of files, so the prompt has to come first.
      return ['codex', ['exec', '--skip-git-repo-check', ...model('-m'), ...effort('-c', `model_reasoning_effort=${c.effort}`), '-s', mode === 'write' ? 'workspace-write' : 'read-only', prompt, ...images.flatMap((f) => ['-i', f])]];
    case 'agy':
      return ['agy', ['-p', withFiles, ...model('--model'), ...(mode === 'read' ? ['--mode', 'plan'] : mode === 'write' ? ['--mode', 'accept-edits'] : [])]];
    case 'hermes':
      return images.length ? null : ['hermes', ['-z', prompt, '--provider', 'openrouter', ...model('-m')]];
    default:
      return null;
  }
}

export function which(bin) {
  const found = [];
  for (const d of (process.env.PATH || '').split(delimiter)) {
    const p = join(d, bin);
    try { accessSync(p, constants.X_OK); found.push(p); } catch { /* not here */ }
  }
  return found;
}

const quote = (s) => (/^[A-Za-z0-9_@%+=:,./~-]+$/.test(s) ? s : `'${s.replace(/'/g, `'\\''`)}'`);
const label = (c) => `${c.agent}${c.model ? ` (${c.model})` : ''}${c.effort ? ` ${c.effort}` : ''}${c.mode ? ` [${c.mode}]` : ''}`;

// Runs the check and returns null when it passes, or the end of its output when it fails.
function failedCheck(check) {
  const r = spawnSync('bash', ['-c', `exec 2>&1; ${check}`], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'inherit'], maxBuffer: 256 * 1024 * 1024 });
  if (r.signal === 'SIGINT') process.exit(130);
  if (r.status === 0) return null;
  // Not a verdict on the work: another agent cannot repair a check that did not run.
  if (r.error || r.status === 126 || r.status === 127) die(`the check could not run: ${r.error?.message ?? r.stdout.trim()}`);
  return r.stdout.split('\n').slice(-CHECK_LINES).join('\n').slice(-CHECK_CHARS).trim();
}

const retryPrompt = (prompt, check, output) => `${prompt}

An earlier attempt is already in the working tree, but this check still fails:
${check}

End of its output:
${output}

Continue from the current files and fix the cause. Do not weaken, skip or delete the check or its tests.`;

// connectors: false starts Claude without the account's claude.ai connectors, whose tool names and
// instructions otherwise fill most of a fresh context.
const agentEnv = (c) => (c.agent === 'claude' && c.connectors === false ? { ...process.env, ENABLE_CLAUDEAI_MCP_SERVERS: 'false' } : process.env);

function runRoute(candidates, task, o, stdinMode) {
  let last = 127;
  let prompt = task;
  for (const [i, c] of candidates.entries()) {
    const built = command(c, prompt, o.images, o.readOnly);
    if (!built) { note(`skipping ${c.agent}: it cannot take this input`); continue; }
    const [bin, args] = built;
    if (o.dry) { console.log(`${bin} ${args.map(quote).join(' ')}`); continue; }
    if (which(bin).length === 0) { note(`skipping ${bin}: not installed`); continue; }
    note(`trying ${label(c)}`);
    const r = spawnSync(bin, args, { stdio: [stdinMode, 'inherit', 'inherit'], env: agentEnv(c) });
    if (r.signal) process.exit(130); // the user interrupted: do not start another agent
    if (r.status === 0) {
      const output = o.check ? failedCheck(o.check) : null;
      if (output === null) { if (o.check) note('check passed'); return 0; }
      last = 1;
      prompt = retryPrompt(task, o.check, output);
      note(`check failed after ${label(c)}${i < candidates.length - 1 ? '; escalating' : ''}`);
      continue;
    }
    last = r.status ?? 1;
    note(`${bin} exited with ${last}${i < candidates.length - 1 ? '; trying the next candidate' : ''}`);
  }
  if (o.dry && o.check) console.log(`check: ${o.check}`);
  return o.dry ? 0 : last;
}

function ask(o) {
  const cfg = loadRoutes();
  if (o.check !== undefined && !o.check.trim()) die('--check needs a command');
  if (o.check && o.readOnly) die('--check needs an agent that may edit, so it cannot be used with --read-only');
  let prompt = o.words.join(' ');
  let stdinMode = 'inherit';
  if (!prompt) {
    if (process.stdin.isTTY) die(`no prompt given\n${USAGE}`);
    prompt = readFileSync(0, 'utf8').trim();
    stdinMode = 'ignore'; // already consumed
    if (!prompt) die('no prompt given');
  }
  let candidates;
  if (o.agent) {
    if (!AGENTS.includes(o.agent)) die(`unknown agent ${o.agent} (use ${AGENTS.join(', ')})`);
    candidates = [{ agent: o.agent, model: o.model, mode: 'write' }];
    note(`agent ${o.agent} chosen by you`);
  } else {
    if (o.model) die('--model needs --agent');
    const pick = o.role ? { role: o.role, why: 'chosen by you' } : pickRole(cfg, prompt, o.images);
    if (!cfg.roles[pick.role]) die(`unknown role ${pick.role} (use ${Object.keys(cfg.roles).join(', ')})`);
    if (cfg.roles[pick.role].needsCheck && !o.check) die(`role ${pick.role} needs --check: without one nothing decides when to escalate`);
    candidates = cfg.roles[pick.role].route;
    note(`role ${pick.role} (${pick.why}): ${candidates.map(label).join(' > ')}`);
  }
  return runRoute(candidates, prompt, o, stdinMode);
}

function routes() {
  const cfg = loadRoutes();
  for (const [role, def] of Object.entries(cfg.roles)) {
    console.log(`${role.padEnd(7)} ${def.why}`);
    console.log(`        ${def.route.map(label).join(' > ')}`);
  }
}

// ---- doctor -----------------------------------------------------------------

const first = (r) => String(r.stdout || r.stderr || '').split('\n').find((l) => l.trim()) ?? '';
const sh = (bin, args, ms = 20000) => spawnSync(bin, args, { encoding: 'utf8', timeout: ms, stdio: ['ignore', 'pipe', 'pipe'] });

function repoKey() {
  if (process.env.OPENROUTER_API_KEY) return process.env.OPENROUTER_API_KEY;
  const file = join(HERE, '..', '..', '.env');
  if (!existsSync(file)) return '';
  const m = readFileSync(file, 'utf8').match(/^OPENROUTER_API_KEY=(.+)$/m);
  return m ? m[1].trim() : '';
}

async function getJson(path, key) {
  const r = await fetch(API + path, { headers: key ? { Authorization: `Bearer ${key}` } : {}, signal: AbortSignal.timeout(30000) });
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  return (await r.json()).data;
}

async function doctor() {
  const cfg = loadRoutes();
  let problems = 0;
  const ok = (m) => console.log(`  ok    ${m}`);
  const warn = (m) => { problems++; console.log(`  WARN  ${m}`); };

  console.log('Command line tools');
  for (const name of [...AGENTS, 'openclaw', 'topgrade']) {
    const paths = which(name);
    if (!paths.length) { warn(`${name} is not installed`); continue; }
    ok(`${name.padEnd(9)} ${first(sh(paths[0], ['--version'])).slice(0, 70)}  (${paths[0]})`);
    const real = [...new Set(paths.map((p) => realpathSync(p)))];
    if (real.length > 1) warn(`${name} has ${real.length} copies on PATH and the first one wins: ${real.join(', ')}`);
  }

  console.log('OpenRouter');
  const key = repoKey();
  let models = [];
  try { models = (await getJson('/models')).map((m) => m.id); } catch (e) { warn(`model list unavailable (${e.message})`); }
  if (!key) warn('no OPENROUTER_API_KEY in the environment or in the repo .env');
  else {
    try {
      const k = await getJson('/key', key);
      ok(`key valid; spent $${k.usage}${k.limit == null ? ', no spending limit' : ` of a $${k.limit} limit`}; expires ${k.expires_at ?? 'never'}`);
      if (k.limit == null) warn('the key has no spending limit');
      if (k.expires_at && Date.parse(k.expires_at) - Date.now() < 7 * 864e5) warn(`the key expires on ${k.expires_at}`);
      const f = k.free_model_daily_requests;
      if (f) { (f.remaining < 10 ? warn : ok)(`free requests today: ${f.used} used, ${f.remaining} left of ${f.limit}`); }
    } catch (e) { warn(`key check failed (${e.message})`); }
  }

  console.log('Routes');
  const before = problems;
  const agyModels = which('agy').length ? sh('agy', ['models'], 30000).stdout.split('\n').map((l) => l.split('\t')[0]).filter(Boolean) : [];
  for (const [role, def] of Object.entries(cfg.roles)) {
    for (const c of def.route) {
      if (!c.model) continue;
      if (c.agent === 'hermes' && models.length && !models.includes(c.model)) warn(`${role}: ${c.model} is not in OpenRouter's list`);
      if (c.agent === 'agy' && agyModels.length && !agyModels.includes(c.model)) warn(`${role}: ${c.model} is not in "agy models"`);
    }
  }
  if (problems === before) ok(`${Object.keys(cfg.roles).length} roles, models checked against the live lists`);

  console.log('OpenClaw');
  const active = sh('systemctl', ['--user', 'is-active', 'openclaw-gateway.service']);
  (first(active) === 'active' ? ok : warn)(`gateway service: ${first(active) || 'unknown'}`);
  for (const line of sh('openclaw', ['models', 'status'], 30000).stdout.split('\n')) {
    if (/^(Default|Fallbacks|Image model|Image fallbacks)\b/.test(line)) ok(line.replace(/\s+/g, ' ').trim());
  }

  console.log('Hermes');
  for (const k of ['model.provider', 'model.default']) ok(`${k} = ${first(sh('hermes', ['config', 'get', k], 30000))}`);

  console.log(problems ? `\n${problems} warning(s).` : '\nAll checks passed.');
  return problems ? 1 : 0;
}

// ---- update -----------------------------------------------------------------

function updateOpenclaw(o) {
  const have = (first(sh('openclaw', ['--version'])).match(/\d{4}\.\d+\.\d+/) || [])[0];
  const latest = sh(NPM, ['view', 'openclaw', 'version'], 60000).stdout.trim();
  if (!have || !latest) { note('could not read the installed or the latest OpenClaw version'); return 1; }
  if (have === latest) { console.log(`OpenClaw ${have} is current.`); return 0; }
  const install = ['install', '-g', '--prefix', join(homedir(), '.local'), '--allow-scripts=openclaw', `openclaw@${latest}`];
  if (o.dry) { console.log(`${NPM} ${install.join(' ')}`); return 0; }
  console.log(`OpenClaw ${have} -> ${latest}`);
  // The service runs on the system Node, so the install must too (not the nvm one).
  const env = { ...process.env, PATH: `/usr/bin:${process.env.PATH}` };
  if (spawnSync(NPM, install, { stdio: 'inherit', env }).status !== 0) { note('npm install failed; nothing was restarted'); return 1; }
  if (spawnSync('openclaw', ['config', 'validate'], { stdio: 'inherit' }).status !== 0) {
    note('the new version rejects the current config; the gateway was NOT restarted');
    return 1;
  }
  if (spawnSync('systemctl', ['--user', 'restart', 'openclaw-gateway.service'], { stdio: 'inherit' }).status !== 0) { note('gateway restart failed'); return 1; }
  console.log('Gateway restarted. Check it with: ai doctor');
  return 0;
}

// ---- main -------------------------------------------------------------------

async function main() {
  const argv = process.argv.slice(2);
  // A subcommand must match exactly, so a prompt such as "update the readme" still routes.
  if (argv.length === 1 && argv[0] === 'routes') return routes();
  if (argv.length === 1 && argv[0] === 'doctor') return process.exit(await doctor());
  if (argv[0] === 'update' && argv[1] === 'openclaw') return process.exit(updateOpenclaw(parse(argv.slice(2))));
  const o = parse(argv);
  if (o.help || argv.length === 0) { console.log(USAGE); return; }
  process.exit(ask(o));
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) await main();
