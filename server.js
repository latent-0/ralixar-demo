const fs = require('node:fs');
const http = require('node:http');
const path = require('node:path');
const { generateOperationsBrief } = require('./api/_copilot');

// Simple local .env loading without an extra dependency. Vercel injects these values itself.
const envPath = path.join(__dirname, '.env');
const envText = fs.existsSync(envPath) ? fs.readFileSync(envPath, 'utf8') : '';
for (const line of envText.split(/\r?\n/)) {
  const match = line.match(/^([A-Z0-9_]+)=(.*)$/);
  if (match && !process.env[match[1]]) process.env[match[1]] = match[2];
}

const page = path.join(__dirname, 'demo', 'ralixar_demo.html');
const sendJson = (res, status, body) => { res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }); res.end(JSON.stringify(body)); };

http.createServer(async (req, res) => {
  if (req.method === 'GET' && (req.url === '/' || req.url === '/index.html' || req.url === '/demo/ralixar_demo.html')) {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    return fs.createReadStream(page).pipe(res);
  }
  if (req.method === 'POST' && req.url === '/api/operations') {
    let raw = ''; for await (const chunk of req) raw += chunk;
    try { const result = await generateOperationsBrief(JSON.parse(raw || '{}')); return sendJson(res, result.status, result.payload); }
    catch (_error) { return sendJson(res, 400, { error: 'Invalid request body.' }); }
  }
  res.writeHead(404); res.end();
}).listen(process.env.PORT || 3000, () => console.log('Ralixar Operations on http://localhost:3000'));
