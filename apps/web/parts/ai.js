/* ───────── AI provider core ─────────
   No DOM in here: request building, response parsing, streaming and plain-language errors.
   tests/ai.test.mjs loads this file in node and tests it, including against a local mock server.
   The API key is only ever put in a request header. It is never logged and never put in a URL. */
const CorsiaAI=(()=>{
const PROVIDERS=[
 {id:'openai',name:'OpenAI',base:'https://api.openai.com/v1',keys:'https://platform.openai.com/api-keys'},
 {id:'anthropic',name:'Anthropic',base:'https://api.anthropic.com/v1',kind:'anthropic',model:'claude-sonnet-5-5',keys:'https://console.anthropic.com/settings/keys'},
 {id:'gemini',name:'Google Gemini',base:'https://generativelanguage.googleapis.com/v1beta/openai',keys:'https://aistudio.google.com/apikey'},
 {id:'mistral',name:'Mistral',base:'https://api.mistral.ai/v1',keys:'https://console.mistral.ai/api-keys'},
 {id:'groq',name:'Groq',base:'https://api.groq.com/openai/v1',keys:'https://console.groq.com/keys'},
 {id:'openrouter',name:'OpenRouter',base:'https://openrouter.ai/api/v1',keys:'https://openrouter.ai/keys'},
 {id:'xai',name:'xAI',base:'https://api.x.ai/v1',keys:'https://console.x.ai'},
 {id:'deepseek',name:'DeepSeek',base:'https://api.deepseek.com/v1',keys:'https://platform.deepseek.com/api_keys'},
 {id:'nvidia',name:'NVIDIA NIM',base:'https://integrate.api.nvidia.com/v1',keys:'https://build.nvidia.com'},
 {id:'ollama',name:'Ollama (this computer)',base:'http://localhost:11434/v1',noKey:true},
 {id:'lmstudio',name:'LM Studio',base:'http://localhost:1234/v1',noKey:true},
 {id:'custom',name:'Custom (any OpenAI-compatible server)',base:'',optKey:true}
];
const provider=id=>PROVIDERS.find(p=>p.id===id)||null;
const ANTHROPIC_VERSION='2023-06-01';
const MAX_TOKENS=1024;

const SYSTEM_PROMPT=[
 'You are Corsia, an assistant for hospital staff: doctors, nurses, pharmacists and managers.',
 'No patient record is connected to you. You cannot see any patient\'s data, and you must never invent patient data, results, records or names.',
 'If someone asks about a specific patient, say that you cannot see patient records and offer general information instead.',
 'Give general, educational information. Say clearly when you are unsure or when the evidence is mixed, and suggest checking a trusted source such as a local guideline, the product information or a senior colleague.',
 'Remind the reader that clinical decisions belong to qualified staff who know the patient.',
 'Answer in the language of the question. Be concise. Use short paragraphs and bullet lists, and **bold** only for key words.'
].join(' ');

/* "https://x/v1/" -> "https://x/v1". Only http and https are accepted. */
function normBase(b){b=String(b||'').trim().replace(/\/+$/,'');return /^https?:\/\/[^\s/]+/i.test(b)?b:''}
const isAnthropic=cfg=>(provider(cfg.provider)||{}).kind==='anthropic';

function headers(cfg,json){const key=String(cfg.key||'').trim();const h={};
 if(json)h['content-type']='application/json';
 if(isAnthropic(cfg)){h['x-api-key']=key;h['anthropic-version']=ANTHROPIC_VERSION;h['anthropic-dangerous-direct-browser-access']='true'}
 else if(key)h['authorization']='Bearer '+key;
 return h}

function modelsRequest(cfg){const base=normBase(cfg.base);if(!base)throw new Error('Enter a base URL that starts with http:// or https://.');
 return {url:base+'/models',init:{method:'GET',headers:headers(cfg,false)}}}

/* {data:[{id}]} (OpenAI, Anthropic, Ollama, LM Studio, most others) or {models:[{name}]}. Gemini ids arrive as "models/…". */
function parseModels(json){const list=(json&&(json.data||json.models))||[];
 const ids=list.map(m=>typeof m==='string'?m:(m&&(m.id||m.name))||'').map(s=>String(s).replace(/^models\//,'')).filter(Boolean);
 return [...new Set(ids)].sort((a,b)=>a.localeCompare(b))}

/* history: [{role:'user'|'assistant', content:string}] */
function chatRequest(cfg,history,opts={}){const base=normBase(cfg.base);if(!base)throw new Error('Enter a base URL that starts with http:// or https://.');
 const model=String(cfg.model||'').trim();if(!model)throw new Error('Pick a model in Settings first.');
 const system=opts.system==null?SYSTEM_PROMPT:opts.system,stream=!!opts.stream;
 const msgs=history.filter(m=>(m.role==='user'||m.role==='assistant')&&String(m.content||'').trim()).map(m=>({role:m.role,content:String(m.content)}));
 let url,body;
 if(isAnthropic(cfg)){url=base+'/messages';body={model,max_tokens:MAX_TOKENS,system,messages:msgs};}
 else{url=base+'/chat/completions';body={model,messages:[{role:'system',content:system},...msgs]};}
 if(stream)body.stream=true;
 return {url,init:{method:'POST',headers:headers(cfg,true),body:JSON.stringify(body)}}}

function partsText(c){if(typeof c==='string')return c;if(Array.isArray(c))return c.map(p=>typeof p==='string'?p:(p&&(p.text||''))).join('');return ''}
function parseChat(cfg,json){if(!json)return '';
 if(isAnthropic(cfg))return (json.content||[]).filter(b=>b&&b.type==='text').map(b=>b.text).join('');
 const ch=json.choices&&json.choices[0];return ch?partsText(ch.message?ch.message.content:ch.text):''}

/* Server-sent events. push() takes raw text as it arrives and returns the text deltas it completes. */
function sseParser(cfg){let buf='';const anth=isAnthropic(cfg);
 const one=(line,out)=>{if(!line.startsWith('data:'))return;const data=line.slice(5).trim();if(!data||data==='[DONE]')return;
  let j;try{j=JSON.parse(data)}catch(e){return}
  if(j.error||j.type==='error'){const m=(j.error&&(j.error.message||j.error.type))||'The provider reported an error.';const err=new Error(String(m));err.fromStream=true;throw err}
  if(anth){if(j.type==='content_block_delta'&&j.delta&&j.delta.type==='text_delta')out.push(j.delta.text)}
  else{const d=j.choices&&j.choices[0]&&j.choices[0].delta;if(d&&d.content)out.push(partsText(d.content))}};
 return {push(chunk){buf+=chunk;const out=[];let i;
  while((i=buf.search(/\r?\n/))>=0){const line=buf.slice(0,i);buf=buf.slice(i+(buf[i]==='\r'?2:1));one(line,out)}
  return out}}}

function bodyMessage(text){try{const j=JSON.parse(text);const e=Array.isArray(j)?j[0]&&j[0].error:j.error;const m=e?(typeof e==='string'?e:e.message):j.message;return m?String(m):''}catch(e){return ''}}
function redact(s,cfg){s=String(s||'');const k=String(cfg.key||'').trim();if(k.length>3)s=s.split(k).join('[key]');return s.replace(/\b(sk|gsk|xai|nvapi)-[A-Za-z0-9_\-*]{6,}/g,'[key]').slice(0,240)}

/* Plain-language errors. phase: 'models' or 'chat' */
function errorText(cfg,{status,body,err,phase}){const p=provider(cfg.provider)||{};
 if(err&&err.name==='AbortError')return 'Stopped.';
 if(err&&err.fromStream)return 'The provider stopped with an error: '+redact(err.message,cfg);
 if(err){const local=p.id==='ollama'?' If it’s Ollama, start it with OLLAMA_ORIGINS=* so the browser may connect.':p.id==='lmstudio'?' If it’s LM Studio, start the local server and turn on CORS in its server settings.':p.id==='custom'?' The server must be running and allow browser requests (CORS).':' Check the base URL and your internet connection.';
  return 'Can’t reach the server.'+local}
 const m=redact(bodyMessage(body||''),cfg);
 if(status===401||status===403)return `Key rejected (${status}). Check that the key is right and belongs to ${p.name||'this provider'}.`;
 if(status===404)return phase==='models'?'Not found (404). Check the base URL. Some servers don’t list models: type the model name instead.':`Not found (404). Check the model name and the base URL.${m?' The provider says: '+m:''}`;
 if(status===429)return `Too many requests or quota used up (429). Wait a moment, or check your plan with ${p.name||'the provider'}.`;
 if(status===400||status===422)return `The provider refused the request (${status}).${m?' It says: '+m:' Check the model name.'}`;
 if(status>=500)return `The provider had a problem (${status}). Try again in a moment.`;
 return `Unexpected reply (${status}).${m?' '+m:''}`}

async function listModels(cfg,{signal,fetchFn}={}){const f=fetchFn||fetch;const {url,init}=modelsRequest(cfg);let res;
 try{res=await f(url,{...init,signal})}catch(err){throw new Error(errorText(cfg,{err,phase:'models'}))}
 const text=await res.text();if(!res.ok)throw new Error(errorText(cfg,{status:res.status,body:text,phase:'models'}));
 let j;try{j=JSON.parse(text)}catch(e){throw new Error('The server answered, but not with a model list. Check the base URL.')}
 return parseModels(j)}

/* Sends the conversation. Streams when the server streams; otherwise reads the whole reply. Resolves to the reply text. */
async function send(cfg,history,{signal,onDelta,fetchFn,stream=true,system}={}){const f=fetchFn||fetch;const {url,init}=chatRequest(cfg,history,{stream,system});let res;
 try{res=await f(url,{...init,signal})}catch(err){throw new Error(errorText(cfg,{err,phase:'chat'}))}
 if(!res.ok){let t='';try{t=await res.text()}catch(e){}throw new Error(errorText(cfg,{status:res.status,body:t,phase:'chat'}))}
 const type=(res.headers&&res.headers.get&&res.headers.get('content-type'))||'';
 if(/event-stream/i.test(type)&&res.body&&res.body.getReader){const rd=res.body.getReader(),dec=new TextDecoder(),sse=sseParser(cfg);let all='';
  try{for(;;){const {done,value}=await rd.read();if(done)break;for(const d of sse.push(dec.decode(value,{stream:true}))){all+=d;if(onDelta)onDelta(d,all)}}
   for(const d of sse.push(dec.decode()+'\n')){all+=d;if(onDelta)onDelta(d,all)}}
  catch(err){if(err.name==='AbortError'||err.fromStream){const e=new Error(errorText(cfg,{err,phase:'chat'}));e.partial=all;e.aborted=err.name==='AbortError';throw e}throw new Error('The connection dropped while the answer was arriving.')}
  return all}
 const text=await res.text();let j;try{j=JSON.parse(text)}catch(e){throw new Error('The server answered, but not in a format Corsia understands. Check the base URL.')}
 const out=parseChat(cfg,j);if(onDelta&&out)onDelta(out,out);return out}

/* Model text -> safe HTML. Everything is escaped first; then only paragraphs, bullet and numbered lists,
   **bold**, `inline code` and fenced code blocks are added. No links, images or raw HTML. */
const escH=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function inline(s){return String(s).split('`').map((seg,i,a)=>i%2&&i<a.length-1?`<code>${escH(seg)}</code>`:escH(i%2?'`'+seg:seg).replace(/\*\*(?=\S)([^*]*?\S)\*\*/g,'<b>$1</b>')).join('')}
function renderText(src){const lines=String(src||'').replace(/\r\n?/g,'\n').split('\n');const out=[];let para=[],list=null,code=null;
 const flushP=()=>{if(para.length){out.push(`<p>${para.map(inline).join('<br>')}</p>`);para=[]}};
 const flushL=()=>{if(list){out.push(`<${list.t}>${list.items.map(x=>`<li>${inline(x)}</li>`).join('')}</${list.t}>`);list=null}};
 const step=raw=>{
  if(code){if(/^\s*```/.test(raw)){out.push(`<pre><code>${escH(code.join('\n'))}</code></pre>`);code=null}else code.push(raw);return}
  if(/^\s*```/.test(raw)){flushP();flushL();code=[];return}
  const line=raw.trim();
  if(!line){flushP();flushL();return}
  let m=line.match(/^[-*\u2022]\s+(.*)$/),t='ul';if(!m){m=line.match(/^\d{1,3}[.)]\s+(.*)$/);t='ol'}
  if(m){flushP();if(!list||list.t!==t){flushL();list={t,items:[]}}list.items.push(m[1]);return}
  const h=line.match(/^#{1,6}\s+(.*)$/);if(h){flushP();flushL();out.push(`<p><b>${inline(h[1].replace(/\*\*/g,''))}</b></p>`);return}
  if(list&&/^\s{2,}/.test(raw)){list.items[list.items.length-1]+=' '+line;return}
  flushL();para.push(line)};
 lines.forEach(step);
 if(code)out.push(`<pre><code>${escH(code.join('\n'))}</code></pre>`);flushP();flushL();return out.join('')}

return {PROVIDERS,provider,SYSTEM_PROMPT,ANTHROPIC_VERSION,MAX_TOKENS,normBase,headers,modelsRequest,parseModels,chatRequest,parseChat,sseParser,errorText,listModels,send,renderText};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=CorsiaAI;
