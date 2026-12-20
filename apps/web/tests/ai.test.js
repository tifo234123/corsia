// Tests for parts/ai.js: request building, response parsing, streaming, errors and text rendering.
// Run from apps/web:  node --test tests/
// No dependencies. The integration tests start a local mock provider on 127.0.0.1.
const test = require('node:test');
const assert = require('node:assert/strict');
const http = require('node:http');
const AI = require('../parts/ai.js');

const KEY = 'sk-test-0123456789abcdef';
const oa = (o = {}) => ({ provider: 'openai', base: 'https://api.openai.com/v1', key: KEY, model: 'test-model', ...o });
const an = (o = {}) => ({ provider: 'anthropic', base: 'https://api.anthropic.com/v1', key: KEY, model: 'claude-sonnet-5-5', ...o });
const hist = [{ role: 'user', content: 'Hello' }, { role: 'assistant', content: 'Hi' }, { role: 'user', content: 'What is NEWS2?' }];

test('provider presets carry the documented base URLs', () => {
  const want = {
    openai: 'https://api.openai.com/v1', anthropic: 'https://api.anthropic.com/v1',
    gemini: 'https://generativelanguage.googleapis.com/v1beta/openai', mistral: 'https://api.mistral.ai/v1',
    groq: 'https://api.groq.com/openai/v1', openrouter: 'https://openrouter.ai/api/v1', xai: 'https://api.x.ai/v1',
    deepseek: 'https://api.deepseek.com/v1', nvidia: 'https://integrate.api.nvidia.com/v1',
    ollama: 'http://localhost:11434/v1', lmstudio: 'http://localhost:1234/v1', custom: '',
  };
  assert.deepEqual(Object.fromEntries(AI.PROVIDERS.map(p => [p.id, p.base])), want);
  assert.equal(AI.provider('ollama').noKey, true);
  assert.equal(AI.provider('lmstudio').noKey, true);
  assert.equal(AI.provider('anthropic').model, 'claude-sonnet-5-5');
  for (const p of AI.PROVIDERS) if (p.id !== 'anthropic') assert.equal(p.model, undefined, `${p.id} must not hard-code a model`);
});

test('normBase trims slashes and accepts only http(s)', () => {
  assert.equal(AI.normBase(' https://x.test/v1/// '), 'https://x.test/v1');
  assert.equal(AI.normBase('ftp://x.test'), '');
  assert.equal(AI.normBase('javascript:alert(1)'), '');
  assert.equal(AI.normBase(''), '');
});

test('OpenAI-compatible chat request', () => {
  const { url, init } = AI.chatRequest(oa(), hist, { stream: true });
  assert.equal(url, 'https://api.openai.com/v1/chat/completions');
  assert.equal(init.method, 'POST');
  assert.equal(init.headers.authorization, 'Bearer ' + KEY);
  assert.equal(init.headers['content-type'], 'application/json');
  const body = JSON.parse(init.body);
  assert.equal(body.model, 'test-model');
  assert.equal(body.stream, true);
  assert.deepEqual(body.messages[0], { role: 'system', content: AI.SYSTEM_PROMPT });
  assert.deepEqual(body.messages.slice(1), hist);
  assert.ok(!url.includes(KEY));
});

test('no key means no Authorization header', () => {
  const { init } = AI.chatRequest({ provider: 'ollama', base: 'http://localhost:11434/v1', key: '', model: 'm' }, hist);
  assert.equal(init.headers.authorization, undefined);
  assert.equal(JSON.parse(init.body).stream, undefined);
  const m = AI.modelsRequest({ provider: 'custom', base: 'http://h/v1', key: '  ' });
  assert.deepEqual(m.init.headers, {});
});

test('Anthropic uses the native Messages API', () => {
  const { url, init } = AI.chatRequest(an(), hist, {});
  assert.equal(url, 'https://api.anthropic.com/v1/messages');
  assert.deepEqual(init.headers, {
    'content-type': 'application/json', 'x-api-key': KEY,
    'anthropic-version': '2023-06-01', 'anthropic-dangerous-direct-browser-access': 'true',
  });
  assert.deepEqual(JSON.parse(init.body), { model: 'claude-sonnet-5-5', max_tokens: 1024, system: AI.SYSTEM_PROMPT, messages: hist });
  const m = AI.modelsRequest(an());
  assert.equal(m.url, 'https://api.anthropic.com/v1/models');
  assert.equal(m.init.headers['x-api-key'], KEY);
  assert.equal(m.init.headers['anthropic-version'], '2023-06-01');
  assert.equal(m.init.headers.authorization, undefined);
});

test('history is cleaned and a model is required', () => {
  const { init } = AI.chatRequest(oa(), [{ role: 'user', content: 'a' }, { role: 'assistant', content: '' }, { role: 'system', content: 'x' }, { role: 'user', content: 'b' }]);
  assert.deepEqual(JSON.parse(init.body).messages.slice(1), [{ role: 'user', content: 'a' }, { role: 'user', content: 'b' }]);
  assert.throws(() => AI.chatRequest(oa({ model: ' ' }), hist), /Pick a model/);
  assert.throws(() => AI.chatRequest(oa({ base: 'nope' }), hist), /base URL/);
});

test('system prompt says no patient record is connected', () => {
  assert.match(AI.SYSTEM_PROMPT, /No patient record is connected/);
  assert.match(AI.SYSTEM_PROMPT, /never invent patient data/);
  assert.match(AI.SYSTEM_PROMPT, /clinical decisions belong to qualified staff/);
});

test('parseModels handles the common shapes', () => {
  assert.deepEqual(AI.parseModels({ data: [{ id: 'b' }, { id: 'a' }, { id: 'a' }] }), ['a', 'b']);
  assert.deepEqual(AI.parseModels({ data: [{ id: 'models/gemini-x' }] }), ['gemini-x']);
  assert.deepEqual(AI.parseModels({ models: [{ name: 'llama' }] }), ['llama']);
  assert.deepEqual(AI.parseModels({}), []);
  assert.deepEqual(AI.parseModels(null), []);
});

test('parseChat reads OpenAI and Anthropic replies', () => {
  assert.equal(AI.parseChat(oa(), { choices: [{ message: { content: 'hello' } }] }), 'hello');
  assert.equal(AI.parseChat(oa(), { choices: [{ message: { content: [{ type: 'text', text: 'a' }, { type: 'text', text: 'b' }] } }] }), 'ab');
  assert.equal(AI.parseChat(oa(), { choices: [] }), '');
  assert.equal(AI.parseChat(an(), { content: [{ type: 'text', text: 'x' }, { type: 'tool_use' }, { type: 'text', text: 'y' }] }), 'xy');
});

test('SSE parser: OpenAI chunks split anywhere', () => {
  const p = AI.sseParser(oa());
  const raw = 'data: {"choices":[{"delta":{"role":"assistant"}}]}\n\ndata: {"choices":[{"delta":{"content":"Hel"}}]}\n\ndata: {"choices":[{"delta":{"content":"lo"}}]}\n\ndata: [DONE]\n\n';
  const got = [];
  for (let i = 0; i < raw.length; i += 7) got.push(...p.push(raw.slice(i, i + 7)));
  assert.equal(got.join(''), 'Hello');
});

test('SSE parser: Anthropic events and errors', () => {
  const p = AI.sseParser(an());
  const raw = 'event: message_start\ndata: {"type":"message_start"}\n\nevent: content_block_delta\r\ndata: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"Hi"}}\r\n\r\nevent: ping\ndata: {"type":"ping"}\n\n';
  assert.deepEqual(p.push(raw), ['Hi']);
  assert.throws(() => p.push('data: {"type":"error","error":{"type":"overloaded_error","message":"Overloaded"}}\n'), /Overloaded/);
});

test('errors are in plain language and never show the key', () => {
  assert.match(AI.errorText(oa(), { status: 401, body: `{"error":{"message":"Incorrect API key provided: ${KEY}"}}` }), /^Key rejected \(401\)/);
  assert.ok(!AI.errorText(oa(), { status: 400, body: `{"error":{"message":"bad ${KEY}"}}` }).includes(KEY));
  assert.match(AI.errorText(oa(), { status: 400, body: '{"error":{"message":"model not found"}}' }), /model not found/);
  assert.match(AI.errorText(oa(), { status: 429 }), /429/);
  assert.match(AI.errorText(oa(), { status: 503 }), /503/);
  assert.match(AI.errorText(oa(), { status: 404, phase: 'models' }), /base URL/);
  const net = new TypeError('fetch failed');
  assert.match(AI.errorText({ provider: 'ollama' }, { err: net }), /Can.t reach the server\. If it.s Ollama, start it with OLLAMA_ORIGINS=\*/);
  assert.match(AI.errorText({ provider: 'lmstudio' }, { err: net }), /CORS/);
  const ab = new Error('x'); ab.name = 'AbortError';
  assert.equal(AI.errorText(oa(), { err: ab }), 'Stopped.');
});

test('renderText escapes everything and adds only minimal formatting', () => {
  const h = AI.renderText('<script>alert(1)</script>\n\n**Bold** and `x<y`\n- one\n- **two**\n\n1. first\n2. second\n\n```\n<b>raw</b>\n```\n<img src=x onerror=alert(1)>');
  assert.ok(!/<script|<img|<b>raw/i.test(h), h);
  assert.ok(h.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
  assert.ok(h.includes('<b>Bold</b>'));
  assert.ok(h.includes('<code>x&lt;y</code>'));
  assert.ok(h.includes('<ul><li>one</li><li><b>two</b></li></ul>'));
  assert.ok(h.includes('<ol><li>first</li><li>second</li></ol>'));
  assert.ok(h.includes('<pre><code>&lt;b&gt;raw&lt;/b&gt;</code></pre>'));
  assert.ok(h.includes('&lt;img src=x onerror=alert(1)&gt;'));
  assert.equal(AI.renderText('a "quote" & \'x\''), '<p>a &quot;quote&quot; &amp; &#39;x&#39;</p>');
  assert.equal(AI.renderText('unclosed `tick'), '<p>unclosed `tick</p>');
  assert.equal(AI.renderText(''), '');
});

/* ───────── integration: a local mock provider ───────── */
function mockServer() {
  const seen = [];
  const srv = http.createServer((req, res) => {
    let body = '';
    req.on('data', c => (body += c));
    req.on('end', () => {
      seen.push({ method: req.method, url: req.url, headers: req.headers, body });
      const cors = { 'access-control-allow-origin': '*', 'access-control-allow-headers': 'authorization, content-type, x-api-key, anthropic-version, anthropic-dangerous-direct-browser-access', 'access-control-allow-methods': 'GET, POST, OPTIONS' };
      if (req.method === 'OPTIONS') { res.writeHead(204, cors); return res.end(); }
      const auth = req.headers.authorization || req.headers['x-api-key'];
      if (auth && auth.includes('bad')) { res.writeHead(401, { ...cors, 'content-type': 'application/json' }); return res.end('{"error":{"message":"invalid key bad-key-123456"}}'); }
      if (req.url === '/v1/models') { res.writeHead(200, { ...cors, 'content-type': 'application/json' }); return res.end('{"data":[{"id":"mock-b"},{"id":"mock-a"}]}'); }
      const j = body ? JSON.parse(body) : {};
      const last = (j.messages || []).at(-1)?.content || '';
      if (req.url === '/v1/chat/completions' || req.url === '/v1/messages') {
        const anth = req.url === '/v1/messages';
        if (last === 'slow') { res.writeHead(200, { ...cors, 'content-type': 'text/event-stream' }); res.write('data: {"choices":[{"delta":{"content":"partial"}}]}\n\n'); return; }
        if (j.stream) {
          res.writeHead(200, { ...cors, 'content-type': 'text/event-stream' });
          const parts = ['Echo: ', last];
          for (const p of parts) res.write(anth ? `event: content_block_delta\ndata: ${JSON.stringify({ type: 'content_block_delta', delta: { type: 'text_delta', text: p } })}\n\n` : `data: ${JSON.stringify({ choices: [{ delta: { content: p } }] })}\n\n`);
          res.write(anth ? 'event: message_stop\ndata: {"type":"message_stop"}\n\n' : 'data: [DONE]\n\n');
          return res.end();
        }
        res.writeHead(200, { ...cors, 'content-type': 'application/json' });
        return res.end(JSON.stringify(anth ? { content: [{ type: 'text', text: 'Echo: ' + last }] } : { choices: [{ message: { role: 'assistant', content: 'Echo: ' + last } }] }));
      }
      res.writeHead(404, cors); res.end('{"error":{"message":"no route"}}');
    });
  });
  return new Promise(r => srv.listen(0, '127.0.0.1', () => r({ srv, seen, base: `http://127.0.0.1:${srv.address().port}/v1` })));
}

test('integration with a mock provider', async t => {
  const { srv, seen, base } = await mockServer();
  t.after(() => { srv.closeAllConnections(); srv.close(); });
  const cfg = { provider: 'custom', base, key: 'local-key-1', model: 'mock-a' };

  assert.deepEqual(await AI.listModels(cfg), ['mock-a', 'mock-b']);
  assert.equal(seen.at(-1).headers.authorization, 'Bearer local-key-1');

  const deltas = [];
  const text = await AI.send(cfg, [{ role: 'user', content: 'ping' }], { onDelta: d => deltas.push(d) });
  assert.equal(text, 'Echo: ping');
  assert.deepEqual(deltas, ['Echo: ', 'ping']);
  assert.equal(JSON.parse(seen.at(-1).body).messages[0].role, 'system');
  assert.ok(!seen.some(r => r.url.includes('local-key-1')), 'key must never be in a URL');

  assert.equal(await AI.send(cfg, [{ role: 'user', content: 'plain' }], { stream: false }), 'Echo: plain');

  const noKey = { ...cfg, key: '' };
  await AI.send(noKey, [{ role: 'user', content: 'x' }]);
  assert.equal(seen.at(-1).headers.authorization, undefined);

  await assert.rejects(AI.listModels({ ...cfg, key: 'bad-key-123456' }), /Key rejected \(401\)/);
  await assert.rejects(AI.send({ ...cfg, base: base.replace('/v1', '/nope') }, [{ role: 'user', content: 'x' }]), /Not found \(404\)/);

  const ctl = new AbortController();
  const p = AI.send(cfg, [{ role: 'user', content: 'slow' }], { signal: ctl.signal, onDelta: () => ctl.abort() });
  await assert.rejects(p, e => e.message === 'Stopped.' && e.aborted === true && e.partial === 'partial');

  await assert.rejects(AI.listModels({ ...cfg, base: 'http://127.0.0.1:1/v1' }), /Can.t reach the server/);
});

test('integration: Anthropic shape against the mock', async t => {
  const { srv, seen, base } = await mockServer();
  t.after(() => { srv.closeAllConnections(); srv.close(); });
  const cfg = { provider: 'anthropic', base, key: 'ant-key-1', model: 'claude-sonnet-5-5' };
  assert.equal(await AI.send(cfg, [{ role: 'user', content: 'hey' }]), 'Echo: hey');
  const r = seen.at(-1);
  assert.equal(r.url, '/v1/messages');
  assert.equal(r.headers['x-api-key'], 'ant-key-1');
  assert.equal(r.headers['anthropic-version'], '2023-06-01');
  assert.equal(r.headers['anthropic-dangerous-direct-browser-access'], 'true');
  assert.equal(r.headers.authorization, undefined);
  const b = JSON.parse(r.body);
  assert.equal(b.max_tokens, 1024);
  assert.equal(typeof b.system, 'string');
  assert.deepEqual(b.messages, [{ role: 'user', content: 'hey' }]);
  assert.equal(await AI.send(cfg, [{ role: 'user', content: 'plain' }], { stream: false }), 'Echo: plain');
});
