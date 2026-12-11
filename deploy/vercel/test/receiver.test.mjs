import {test} from 'node:test';
import assert from 'node:assert/strict';
import {generateKeyPairSync,createHmac} from 'node:crypto';
import {receive} from '../lib/receiver.js';
const {privateKey}=generateKeyPairSync('rsa',{modulusLength:2048});
const env={GITHUB_WEBHOOK_SECRET:'test-only',GITHUB_APP_ID:'1',GITHUB_INSTALLATION_ID:'2',GITHUB_APP_PRIVATE_KEY:privateKey.export({type:'pkcs8',format:'pem'}),PATCHPILOT_REPOSITORY:'owner/sample',PATCHPILOT_ISSUE_AUTHOR:'owner'};
const payload={action:'opened',installation:{id:2},repository:{full_name:'owner/sample'},issue:{number:1,user:{login:'owner'}}};
function request(value=payload,options={}){const body=JSON.stringify(value);const signature='sha256='+createHmac('sha256',env.GITHUB_WEBHOOK_SECRET).update(body).digest('hex');return new Request('https://example.vercel.app/api/webhook',{method:'POST',body,headers:{'x-hub-signature-256':signature,'x-github-event':'issues',...options}});}
test('tampered signature cannot reach GitHub',async()=>{let calls=0;const response=await receive(request(payload,{'x-hub-signature-256':'sha256=wrong'}),env,()=>{calls++;});assert.equal(response.status,401);assert.equal(calls,0);});
test('unconfigured deployment fails closed',async()=>assert.equal((await receive(request(),{})).status,503));
for(const [name,change] of [['repository',{repository:{full_name:'other/repo'}}],['installation',{installation:{id:3}}],['author',{issue:{number:1,user:{login:'attacker'}}}],['number',{issue:{number:-1,user:{login:'owner'}}}]])test('denies '+name,async()=>{assert.equal((await receive(request({...payload,...change}),env,()=>{throw Error('must not fetch');})).status,403);});
test('oversized payload rejected before processing',async()=>assert.equal((await receive(request(payload,{'content-length':'70000'}),env)).status,413));
test('valid event queues once through installation identity',async()=>{let calls=[];const replies=[{token:'fake-installation-token'},{state:'open',user:{login:'owner'},labels:[]},[]];const fetcher=async(url,opts)=>{calls.push({url,opts});return Response.json(replies.shift());};const response=await receive(request(),env,fetcher);assert.equal(response.status,202);assert.equal((await response.json()).status,'queued');assert.equal(calls.length,3);assert.deepEqual(JSON.parse(calls[2].opts.body),{labels:['patchpilot:queued']});assert.ok(!calls.some(c=>c.url.includes('/merge')));});
test('replay does not change an existing running label',async()=>{const replies=[{token:'fake'},{state:'open',user:{login:'owner'},labels:[{name:'patchpilot:running'}]}];const response=await receive(request(),env,async()=>Response.json(replies.shift()));assert.equal((await response.json()).status,'duplicate');assert.equal(replies.length,0);});
test('upstream failure is retryable and never acknowledged as queued',async()=>assert.equal((await receive(request(),env,async()=>new Response('',{status:503}))).status,502));
