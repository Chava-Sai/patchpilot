import {createHmac,timingSafeEqual} from 'node:crypto';
import {installationToken,headers} from './github.js';
const answer=(status,payload)=>Response.json(payload,{status,headers:{'Cache-Control':'no-store'}});
const states=['patchpilot:queued','patchpilot:running','patchpilot:done','patchpilot:failed'];
export async function receive(request,env=process.env,fetcher=fetch){
 if(request.method!=='POST')return answer(405,{error:'POST required'});
 if(!env.GITHUB_WEBHOOK_SECRET)return answer(503,{error:'App activation pending'});
 const declared=Number(request.headers.get('content-length'));
 if(declared>65536)return answer(413,{error:'Payload too large'});
 const reader=request.body?.getReader();if(!reader)return answer(400,{error:'Body required'});
 let chunks=[],size=0;
 try{while(true){const {value,done}=await reader.read();if(done)break;size+=value.length;if(size>65536){await reader.cancel();return answer(413,{error:'Payload too large'});}chunks.push(Buffer.from(value));}}catch{return answer(400,{error:'Invalid body'});}
 const body=Buffer.concat(chunks);
 const signature=request.headers.get('x-hub-signature-256')||'';
 const expected='sha256='+createHmac('sha256',env.GITHUB_WEBHOOK_SECRET).update(body).digest('hex');
 if(signature.length!==expected.length||!timingSafeEqual(Buffer.from(signature),Buffer.from(expected)))return answer(401,{error:'Invalid signature'});
 let payload;try{payload=JSON.parse(body);}catch{return answer(400,{error:'Invalid JSON'});}
 const event=request.headers.get('x-github-event');
 if(event==='ping')return answer(200,{status:'pong'});
 if(event!=='issues'||payload.action!=='opened')return answer(202,{status:'ignored'});
 const repo=env.PATCHPILOT_REPOSITORY;
 if(!/^[\w.-]+\/[\w.-]+$/.test(repo||'')||payload.repository?.full_name!==repo||String(payload.installation?.id)!==env.GITHUB_INSTALLATION_ID)return answer(403,{error:'Repository or installation denied'});
 // Only the configured repository owner can request compute in this pilot.
 if(payload.issue?.user?.login!==env.PATCHPILOT_ISSUE_AUTHOR||payload.issue?.pull_request||!Number.isSafeInteger(payload.issue?.number)||payload.issue.number<=0)return answer(403,{error:'Issue author or issue type denied'});
 try{
  const token=await installationToken(env,fetcher);
  const url=`https://api.github.com/repos/${repo}/issues/${payload.issue.number}`;
  const read=await fetcher(url,{headers:headers(token),signal:AbortSignal.timeout(10000)});
  if(!read.ok)throw Error('Issue read failed');const issue=await read.json();
  if(issue.state!=='open'||issue.user?.login!==env.PATCHPILOT_ISSUE_AUTHOR||issue.pull_request)return answer(403,{error:'Issue no longer eligible'});
  if(issue.labels.some(label=>states.includes(label.name)))return answer(202,{status:'duplicate'});
  const queued=await fetcher(url+'/labels',{method:'POST',headers:headers(token),body:JSON.stringify({labels:['patchpilot:queued']}),signal:AbortSignal.timeout(10000)});
  if(!queued.ok)throw Error('Queue write failed');
  return answer(202,{status:'queued',worker:'local',automatic_merge:false});
 }catch{return answer(502,{error:'GitHub queue unavailable; delivery can be retried'});}
}
