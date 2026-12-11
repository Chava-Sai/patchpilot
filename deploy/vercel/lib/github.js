import {sign} from 'node:crypto';
export async function installationToken(env=process.env,fetcher=fetch){
 const encode=v=>Buffer.from(JSON.stringify(v)).toString('base64url');
 const now=Math.floor(Date.now()/1000);
 const input=encode({alg:'RS256',typ:'JWT'})+'.'+encode({iat:now-60,exp:now+540,iss:env.GITHUB_APP_ID});
 const jwt=input+'.'+sign('RSA-SHA256',Buffer.from(input),env.GITHUB_APP_PRIVATE_KEY.replace(/\\n/g,'\n')).toString('base64url');
 const response=await fetcher(`https://api.github.com/app/installations/${env.GITHUB_INSTALLATION_ID}/access_tokens`,{method:'POST',headers:headers(jwt),body:'{}',signal:AbortSignal.timeout(10000)});
 if(!response.ok)throw Error('Installation authentication failed');
 return (await response.json()).token;
}
export const headers=token=>({'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'PatchPilot','Content-Type':'application/json'});
