// Local Studio transport. Reuses Tim's encrypted ESPHome service at 115200 baud.
// File requests are not evidence of physical flashing. Never retry upload_tft.
import { randomBytes } from 'node:crypto';
import { networkInterfaces } from 'node:os';
import { PanelConnection } from '../lib/panel/PanelConnection';

export function byteRange(header: string | null, size: number): [number, number] | null {
  if (!Number.isSafeInteger(size) || size <= 0) return null;
  if (!header) return [0, size - 1];
  const match = /^bytes=(\d+)-(\d*)$/.exec(header);
  if (!match) return null;
  const start = Number(match[1]);
  const end = match[2] ? Math.min(Number(match[2]), size - 1) : size - 1;
  if (!Number.isSafeInteger(start) || !Number.isSafeInteger(end) || start < 0 || start >= size || end < start) return null;
  return [start, end];
}
const emit = (event: string, extra: Record<string, unknown> = {}) => console.log(JSON.stringify({ event, ...extra }));

async function main() {
  const [panel, host, path] = process.argv.slice(2);
  if (!panel || !host || !path || panel === host) throw Error('Invalid upload arguments');
  if (!Object.values(networkInterfaces()).flat().some(a => a && a.family === 'IPv4' && !a.internal && a.address === host))
    throw Error('Selected computer IP is not assigned to a local network adapter');
  const config = await Bun.file(new URL('../firmware/secrets.yaml', import.meta.url)).text();
  const key = /^\s*api_encryption_key:\s*"?([^"\s#]+)"?/m.exec(config)?.[1];
  if (!key || !/^[A-Za-z0-9+/]{43}=$/.test(key) || Buffer.from(key, 'base64').length !== 32)
    throw Error('Invalid or missing firmware API key');
  const file = Bun.file(path);
  const size = file.size;
  if (!size || size > 64 * 1024 * 1024) throw Error('Invalid TFT file size');
  const route = '/' + randomBytes(18).toString('hex') + '/display.tft';
  let lastRequest = Date.now(), startedAt = 0, requested = false, offset = 0;
  let dispatched = false, finished = false;
  const server = Bun.serve({
    hostname: host, port: 8000, idleTimeout: 255,
    fetch(req, server) {
      if (server.requestIP(req)?.address !== panel || new URL(req.url).pathname !== route)
        return new Response(null, { status: 404 });
      if (req.method !== 'GET' && req.method !== 'HEAD') return new Response(null, { status: 405 });
      const range = req.headers.get('range');
      const bounds = byteRange(range, size);
      if (!bounds) return new Response(null, { status: 416, headers: { 'Content-Range': 'bytes */' + size } });
      const [start, end] = bounds;
      lastRequest = Date.now();
      if (req.method === 'GET') {
        requested = true;
        offset = Math.max(offset, start);
        emit('request', { offset, size });
      }
      const headers: Record<string, string> = { 'Content-Length': String(end - start + 1), 'Accept-Ranges': 'bytes', 'Content-Type': 'application/octet-stream' };
      if (range) headers['Content-Range'] = 'bytes ' + start + '-' + end + '/' + size;
      return new Response(req.method === 'HEAD' ? null : file.slice(start, end + 1), { status: range ? 206 : 200, headers });
    },
  });
  const conn = new PanelConnection({ host: panel, port: 6053, encryptionKey: key, log: () => {}, error: () => {} });
  let timer: ReturnType<typeof setInterval>;
  function finish(event: string, code: number) {
    if (finished) return;
    finished = true; clearInterval(timer); conn.stop(); server.stop(false);
    emit(event); process.exitCode = code;
  }
  timer = setInterval(() => {
    const now = Date.now();
    // Never cut an in-flight HTTP request short. Idle only after no new requests.
    if (!dispatched && now - lastRequest > 60000) finish('connection_failed', 1);
    else if (dispatched && !requested && now - startedAt > 120000 && server.pendingRequests === 0)
      finish('no_requests', 1);
    else if (requested && now - lastRequest > 180000 && server.pendingRequests === 0)
      finish('verify_display', 0);
  }, 1000);
  conn.once('fatal', () => finish('connection_failed', 1));
  conn.once('ready', async () => {
    if (finished || dispatched) return;
    dispatched = true; startedAt = Date.now(); lastRequest = startedAt;
    try {
      await conn.call('upload_tft', { url: 'http://' + host + ':8000' + route, baud: 0 });
      emit('command_sent'); conn.stop();
    } catch { finish('command_uncertain', 1); }
  });
  emit('connecting');
  try { conn.start(); } catch { finish('connection_failed', 1); }
}

if (import.meta.main) main().catch(() => { emit('setup_failed'); process.exitCode = 1; });
