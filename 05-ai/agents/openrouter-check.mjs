#!/usr/bin/env node
// Check an OpenRouter key end to end: balance, one real chat request, live prices.
//
// Run from the project root so the key file is found:
//   node --env-file-if-exists=.env --env-file-if-exists=.env.local 05-ai/agents/openrouter-check.mjs
//
// Reads OPENROUTER_API_KEY from the environment or those files and never prints it.
// Costs a fraction of a cent: one chat request to openrouter/auto, output capped at 300 tokens.
// Exit codes: 0 ok, 2 no key, 3 key lifetime limit, 4 key expired or revoked, 5 payment required.
// OPENROUTER_BASE_URL overrides https://openrouter.ai and exists for tests only.

const BASE = (process.env.OPENROUTER_BASE_URL || 'https://openrouter.ai').replace(/\/+$/, '');
const KEY = process.env.OPENROUTER_API_KEY;
const PRICED = ['~anthropic/claude-sonnet-latest', '~openai/gpt-terra-latest', '~anthropic/claude-haiku-latest'];
const RECOMMENDED = '~anthropic/claude-sonnet-latest';
const MAX_TOKENS = 300;

if (!KEY) {
  console.error('OPENROUTER_API_KEY is not set. Run 05-ai/agents/openrouter-oauth.mjs start, or load the key file.');
  process.exit(2);
}

async function api(path, init = {}) {
  const res = await fetch(`${BASE}/api/v1${path}`, {
    ...init,
    headers: { Authorization: `Bearer ${KEY}`, 'Content-Type': 'application/json' },
    signal: AbortSignal.timeout(60_000),
  });
  return { status: res.status, body: await res.json().catch(() => ({})) };
}

const errorMessage = (r) => r.body?.error?.message ?? `HTTP ${r.status}`;

function stopOn401(r) {
  if (r.status !== 401) return;
  const message = errorMessage(r);
  if (/lifetime/i.test(message)) {
    console.error(`401 from OpenRouter: ${message}`);
    process.exit(3);
  }
  console.error(`401 from OpenRouter: ${message}\nThe key is expired or revoked. Run 05-ai/agents/openrouter-oauth.mjs start for a new one.`);
  process.exit(4);
}

const usd = (n) => `$${Number(n).toFixed(n < 0.01 ? 6 : 2)}`;

// 1. Balance: account credits first, this key's own limit when that is not available.
const credits = await api('/credits');
stopOn401(credits);
if (credits.status === 200) {
  const { total_credits: total, total_usage: used } = credits.body.data ?? credits.body;
  const balance = total - used;
  console.log(`balance: ${usd(balance)} (total credits ${usd(total)}, used ${usd(used)})`);
  if (balance <= 0) console.log('balance is 0: add credits at https://openrouter.ai/settings/credits');
} else {
  const key = await api('/key');
  stopOn401(key);
  const d = key.body.data ?? key.body;
  console.log(`credits endpoint returned ${credits.status}; this key's limit: ${d.limit ?? 'none'}, remaining: ${d.limit_remaining ?? 'n/a'} (spend limit of the key, not the account balance)`);
}

// 2. One real request. The cap is max_tokens on /chat/completions, checked before sending.
const payload = {
  model: 'openrouter/auto',
  messages: [{ role: 'user', content: 'In one short sentence, confirm this request reached you.' }],
  max_tokens: MAX_TOKENS,
};
if (payload.max_tokens !== MAX_TOKENS) throw new Error('output cap missing from the request');
const chat = await api('/chat/completions', { method: 'POST', body: JSON.stringify(payload) });
stopOn401(chat);
if (chat.status === 402) {
  const e = chat.body.error ?? {};
  const source = e.metadata?.limit_source;
  console.error(source === 'openrouter_credits'
    ? 'Payment required: add credits at https://openrouter.ai/settings/credits'
    : `Payment required (limit_source: ${source ?? 'unknown'}): ${e.metadata?.remedy_hint ?? e.message ?? 'no detail'}`);
  process.exit(5);
}
if (chat.status !== 200) {
  console.error(`chat request failed: ${errorMessage(chat)}`);
  process.exit(1);
}
const served = chat.body.model;
const choice = chat.body.choices?.[0];
const reply = typeof choice?.message?.content === 'string' ? choice.message.content.trim() : '(no text content)';
const u = chat.body.usage ?? {};
console.log(`request: HTTP 200, max_tokens sent ${MAX_TOKENS}, finish_reason ${choice?.finish_reason ?? 'n/a'}`);
console.log(`served by: ${served}`);
console.log(`tokens: ${u.prompt_tokens ?? 'n/a'} in, ${u.completion_tokens ?? 'n/a'} out`);
console.log(`cost: ${u.cost !== undefined ? usd(u.cost) : 'the charge is not in the response'}`);
console.log(`reply: ${reply}`);

// 3. Live prices (USD per token in the list, shown per million) and what $10 buys.
const models = await api('/models');
const list = models.body.data ?? [];
const perM = (m) => ({ input: Number(m.pricing.prompt) * 1e6, output: Number(m.pricing.completion) * 1e6 });
for (const id of [...PRICED, served]) {
  const m = list.find((x) => x.id === id);
  if (!m) { console.log(`price ${id}: not in the live list`); continue; }
  const p = perM(m);
  console.log(`price ${id}: $${p.input.toFixed(2)} in / $${p.output.toFixed(2)} out per million tokens`);
}
const rec = list.find((x) => x.id === RECOMMENDED);
if (rec) {
  const p = perM(rec);
  console.log(`$10 on ${RECOMMENDED} buys about ${(10 / p.input).toFixed(1)}M input tokens or ${(10 / p.output).toFixed(1)}M output tokens`);
}
