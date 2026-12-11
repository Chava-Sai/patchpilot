import {receive} from '../lib/receiver.js';
export async function POST(request){return receive(request);}
export function GET(){return Response.json({service:'PatchPilot webhook',activation:process.env.GITHUB_WEBHOOK_SECRET?'configured':'pending',execution:'local worker',automatic_merge:false},{headers:{'Cache-Control':'no-store'}});}
