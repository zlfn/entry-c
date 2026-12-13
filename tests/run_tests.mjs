/* eslint-env node */
/**
 * Run build/<name>.json projects in headless Chrome on a local entryjs build and
 * compare them with build/<name>.expected.json (written by the reference VM).
 *
 *   ENTRYJS=<built entryjs checkout> node tests/run_tests.mjs <name>... [options]
 *
 * A project whose expected.json has inputs gets them typed, a line at a time, whenever it waits for input.
 *
 * Options:
 *   --print-output  print the project's output list
 *   --shot          save a screenshot to build/<name>.png
 *   --playentry     run on the Entry build that playentry.org serves instead of ENTRYJS
 *   --webgl         draw the stage with WebGL, as playentry does when its WebGL option is on
 *
 * The static server serves /vmtest/index.html from tests/vmtest.html, /vmtest/build/ from
 * build/, and /ext/<host>/<path> from .cache/ext (downloaded from https://<host>/<path> on
 * first use); every other path comes from ENTRYJS.
 * CHROME_PATH overrides the browser (default: the Chromium downloaded by Playwright).
 * Chrome startup and the CDP connection follow entryjs test/browser/run-textcoding.mjs.
 */
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const PROJECT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BUILD = path.join(PROJECT, 'build');
const EXT_CACHE = path.join(PROJECT, '.cache', 'ext');
const ENTRYJS = process.env.ENTRYJS && path.resolve(process.env.ENTRYJS);
if (!ENTRYJS || !fs.existsSync(path.join(ENTRYJS, 'dist/entry.min.js'))) {
    console.error('Set ENTRYJS to a built entryjs checkout (dist/entry.min.js is required).');
    process.exit(1);
}
const CHROME =
    process.env.CHROME_PATH ||
    path.join(os.homedir(), '.cache/ms-playwright/chromium-1248/chrome-linux64/chrome');
const TIMEOUT_MS = Number(process.env.TEST_TIMEOUT_MS || 60000);
const MIME = {
    '.html': 'text/html; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8',
    '.css': 'text/css; charset=utf-8',
    '.json': 'application/json',
    '.svg': 'image/svg+xml',
    '.png': 'image/png',
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function fetchExternal(rel, file) {
    for (let attempt = 1; ; attempt++) {
        try {
            const res = await fetch(`https://${rel}`);
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            fs.mkdirSync(path.dirname(file), { recursive: true });
            fs.writeFileSync(file, Buffer.from(await res.arrayBuffer()));
            return;
        } catch (e) {
            if (attempt === 3) throw new Error(`https://${rel}: ${e.message}`);
            await sleep(500 * attempt);
        }
    }
}

function resolveRequest(pathname) {
    if (pathname === '/vmtest/index.html') return path.join(PROJECT, 'tests/vmtest.html');
    const [root, rel] = pathname.startsWith('/vmtest/build/')
        ? [BUILD, pathname.slice('/vmtest/build/'.length)]
        : pathname.startsWith('/ext/')
          ? [EXT_CACHE, pathname.slice('/ext/'.length)]
          : [ENTRYJS, pathname];
    const file = path.join(root, rel);
    return file.startsWith(root + path.sep) ? file : null;
}

function startServer() {
    const server = http.createServer(async (req, res) => {
        const pathname = decodeURIComponent(new URL(req.url, 'http://localhost').pathname);
        const file = resolveRequest(pathname);
        if (!file) {
            res.writeHead(403);
            return res.end();
        }
        if (pathname.startsWith('/ext/') && !fs.existsSync(file)) {
            try {
                await fetchExternal(pathname.slice('/ext/'.length), file);
            } catch (e) {
                console.error('download failed:', e.message);
                res.writeHead(502);
                return res.end();
            }
        }
        fs.stat(file, (err, stat) => {
            if (err || !stat.isFile()) {
                res.writeHead(404);
                return res.end();
            }
            res.writeHead(200, {
                'Content-Type': MIME[path.extname(file)] || 'application/octet-stream',
                'Content-Length': stat.size,
                'Cache-Control': 'no-store',
            });
            fs.createReadStream(file).pipe(res);
        });
    });
    return new Promise((resolve) => server.listen(0, '127.0.0.1', () => resolve(server)));
}

async function launchChrome(userDataDir) {
    const chrome = spawn(
        CHROME,
        [
            '--headless=new',
            '--no-first-run',
            '--no-default-browser-check',
            '--disable-dev-shm-usage',
            '--disable-background-timer-throttling',
            '--disable-renderer-backgrounding',
            `--user-data-dir=${userDataDir}`,
            '--remote-debugging-port=0',
            'about:blank',
        ],
        { stdio: ['ignore', 'ignore', 'pipe'] }
    );
    let stderr = '';
    chrome.stderr.on('data', (c) => (stderr = (stderr + c).slice(-4000)));
    const portFile = path.join(userDataDir, 'DevToolsActivePort');
    const deadline = Date.now() + 30000;
    while (Date.now() < deadline) {
        if (fs.existsSync(portFile)) {
            const port = fs.readFileSync(portFile, 'utf8').split('\n')[0];
            if (port) return { chrome, port };
        }
        await sleep(100);
    }
    chrome.kill();
    throw new Error('Could not get the Chrome debugging port.\n' + stderr);
}

async function connect(port) {
    const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    const ws = new WebSocket(targets.find((t) => t.type === 'page').webSocketDebuggerUrl);
    await new Promise((resolve, reject) => {
        ws.addEventListener('open', resolve);
        ws.addEventListener('error', reject);
    });
    let lastId = 0;
    const pending = new Map();
    const exceptions = [];
    const failedRequests = [];
    const requestUrls = new Map();
    ws.addEventListener('message', (event) => {
        const msg = JSON.parse(event.data);
        if (msg.id && pending.has(msg.id)) {
            pending.get(msg.id)(msg);
            pending.delete(msg.id);
        } else if (msg.method === 'Runtime.exceptionThrown') {
            const { exception, text } = msg.params.exceptionDetails;
            exceptions.push(((exception && exception.description) || text).split('\n')[0]);
        } else if (msg.method === 'Network.requestWillBeSent') {
            requestUrls.set(msg.params.requestId, msg.params.request.url);
        } else if (msg.method === 'Network.loadingFailed') {
            failedRequests.push(`${requestUrls.get(msg.params.requestId)} (${msg.params.errorText})`);
        }
    });
    const send = (method, params = {}) =>
        new Promise((resolve) => {
            const id = ++lastId;
            pending.set(id, resolve);
            ws.send(JSON.stringify({ id, method, params }));
        });
    return { ws, send, exceptions, failedRequests };
}

async function evaluate(send, expression, awaitPromise = false) {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise });
    if (r.result?.exceptionDetails) {
        const { exception, text } = r.result.exceptionDetails;
        throw new Error(`page: ${exception?.value ?? exception?.description ?? text}`);
    }
    return r.result && r.result.result && r.result.result.value;
}

/** First differing words between two line lists, for failure reports. */
function diff(got, want, limit = 10) {
    const diffs = [];
    for (let i = 0; i < Math.max(got.length, want.length); i++) {
        const a = (got[i] ?? '').split(' ');
        const b = (want[i] ?? '').split(' ');
        for (let j = 0; j < Math.max(a.length, b.length); j++) {
            if (a[j] !== b[j]) diffs.push({ line: i, word: j, got: a[j], want: b[j] });
        }
    }
    return { count: diffs.length, first: diffs.slice(0, limit) };
}

function report(name, r, expected, flags) {
    const ok = !r.error && r.finished &&
        JSON.stringify(r.out) === JSON.stringify(expected.out) && r.exit === expected.exit;
    const seconds = r.elapsed || (r.wallMs ?? 0) / 1000;
    console.log(`${ok ? 'PASS' : 'FAIL'} ${name.padEnd(20)} ${seconds.toFixed(3)} s`);
    if (flags.printOutput) for (const line of r.out || []) console.log('      ' + line);
    if (!ok) {
        if (r.error) console.log('      error:', r.error);
        if (!r.finished && !r.error) console.log('      did not finish');
        if (r.errors?.length) console.log('      page errors:', r.errors);
        if (r.out) {
            if (r.exit !== expected.exit) console.log(`      exit: got ${r.exit}, want ${expected.exit}`);
            const d = diff(r.out, expected.out);
            if (d.count) console.log(`      ${d.count} differing word(s):`, JSON.stringify(d.first));
        }
    }
    return ok;
}

async function main() {
    const names = process.argv.slice(2).filter((a) => !a.startsWith('--'));
    const flags = {
        printOutput: process.argv.includes('--print-output'),
        shot: process.argv.includes('--shot'),
        playentry: process.argv.includes('--playentry'),
        webgl: process.argv.includes('--webgl'),
    };
    const server = await startServer();
    const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), 'entry-vm-'));
    const { chrome, port } = await launchChrome(userDataDir);
    let failed = 0;
    try {
        const { ws, send, exceptions, failedRequests } = await connect(port);
        await send('Runtime.enable');
        await send('Page.enable');
        await send('Network.enable');
        const type = flags.shot || flags.playentry ? 'workspace' : 'invisible';
        const prod = (flags.playentry ? '&prod=1' : '') + (flags.webgl ? '&webgl=1' : '');
        await send('Page.navigate',
            { url: `http://127.0.0.1:${server.address().port}/vmtest/index.html?type=${type}${prod}` });
        const t0 = Date.now();
        while (!(await evaluate(send, 'window.vmReady !== undefined'))) {
            if (Date.now() - t0 > 30000) throw new Error('test page did not load');
            await sleep(50);
        }
        const ready = evaluate(send, 'window.vmReady', true);
        const timeout = sleep(30000).then(() => 'timeout');
        if ((await Promise.race([ready, timeout])) === 'timeout') {
            throw new Error(`test page not ready (stage: ${await evaluate(send, 'window.vmStage')})\n` +
                `  page errors: ${JSON.stringify(exceptions.slice(0, 5))}\n` +
                `  failed requests: ${JSON.stringify(failedRequests.slice(0, 10))}`);
        }
        for (const name of names) {
            const expected = JSON.parse(fs.readFileSync(path.join(BUILD, `${name}.expected.json`), 'utf8'));
            exceptions.length = 0;
            const r = (await evaluate(send, `vmRun(${JSON.stringify(name)}, ${TIMEOUT_MS}, ${JSON.stringify(expected.inputs ?? [])})`, true))
                ?? { error: 'no result' };
            if (exceptions.length) r.errors = [...(r.errors || []), ...exceptions.slice(0, 5)];
            if (!report(name, r, expected, flags)) failed++;
            if (flags.shot) {
                await send('Emulation.setDeviceMetricsOverride',
                    { width: 1600, height: 1000, deviceScaleFactor: 1, mobile: false });
                await sleep(1500);
                const rect = await evaluate(send,
                    'JSON.stringify(document.getElementById("entryCanvas").getBoundingClientRect())');
                const { x, y, width, height } = JSON.parse(rect);
                const shot = await send('Page.captureScreenshot',
                    { format: 'png', clip: { x, y, width, height, scale: 3 } });
                const file = path.join(BUILD, `${name}.png`);
                fs.writeFileSync(file, Buffer.from(shot.result.data, 'base64'));
                console.log('      screenshot:', path.relative(PROJECT, file));
            }
        }
        ws.close();
    } finally {
        const exited = new Promise((resolve) => chrome.once('exit', resolve));
        chrome.kill();
        await Promise.race([exited, sleep(5000)]);
        fs.rmSync(userDataDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
        server.close();
    }
    process.exit(failed ? 1 : 0);
}

main().catch((e) => {
    console.error(e);
    process.exit(1);
});
