import {readFile,access} from 'node:fs/promises';
const html=await readFile('public/index.html','utf8');
if(!html.includes('id="root"')||html.includes('figmacapture')||html.includes('mcp.figma.com'))throw Error('Invalid production UI');
const assets=[...html.matchAll(/(?:src|href)="(\/assets\/[^"?]+)"/g)].map(m=>m[1]);
if(!assets.some(a=>a.endsWith('.js'))||!assets.some(a=>a.endsWith('.css')))throw Error('Missing compiled assets');
for(const asset of assets)await access('public'+asset);
const evidence=JSON.parse(await readFile('public/evidence.json','utf8'));
if(evidence.token||evidence.runs.some(r=>r.repository||r.pull_request_url))throw Error('Private evidence in public build');
console.log('Validated compiled React UI and public evidence boundary.');
