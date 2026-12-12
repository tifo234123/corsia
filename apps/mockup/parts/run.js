{
/* ───────── Agent at work: a computer-use agent that drives the hospital's existing desktop programs ─────────
   The screen state is a pure function of how many steps are complete (build(n)), so the run can be
   paused, stepped, replayed from the recording and jumped to (?runstep=N) without drift. */
Object.assign(I,{
 runpause:'<path d="M9 5.5v13M15 5.5v13"/>',
 runplay:'<path d="M8 5.2v13.6L18.6 12z"/>',
 runstep:'<path d="M6.5 5.8v12.4L15 12zM18 5.8v12.4"/>',
 runstop:'<rect x="6" y="6" width="12" height="12" rx="2.8"/>',
 runhand:'<path d="M7.5 13V7.5a1.5 1.5 0 0 1 3 0V12M10.5 11V5.5a1.5 1.5 0 0 1 3 0V11M13.5 11V7a1.5 1.5 0 0 1 3 0v6.5c0 4-2.6 6.5-6 6.5-2.3 0-3.6-1-4.7-2.8L4.2 14a1.5 1.5 0 0 1 2.4-1.7l.9 1.2"/>',
 runlock:'<rect x="5.5" y="10.5" width="13" height="9.5" rx="2.6"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
 runrec:'<rect x="3.5" y="6.5" width="12" height="11" rx="2.6"/><path d="m15.5 10.6 5-2.9v8.6l-5-2.9z"/>',
 runscreen:'<rect x="3.5" y="4.5" width="17" height="12" rx="2.5"/><path d="M9 20h6M12 16.5V20"/>',
 runmask:'<path d="M4 4l16 16"/><path d="M9.9 5.7A9 9 0 0 1 12 5.5c5 0 8.5 4.7 9 6.5-.3.9-1.2 2.3-2.6 3.7M6.4 7.6C4.6 8.9 3.4 10.7 3 12c.5 1.8 4 6.5 9 6.5 1.5 0 2.9-.4 4.1-1"/>',
 runreplay:'<path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3"/><path d="M4.5 4.5v3.7h3.7"/>',
 runclock:'<circle cx="12" cy="12" r="8"/><path d="M12 7.5V12l3 2"/>',
 runplug:'<path d="M9 3.5v4M15 3.5v4M6.5 7.5h11v3a5.5 5.5 0 0 1-11 0zM12 16v4.5"/>'
});

const RW=900,RH=580,GATE=16;
const APPS={EHR:{name:'Ward Record 8.4',short:'Patient record'},RX:{name:'Pharmacy Orders 5.1',short:'Pharmacy'},BED:{name:'Outpatient Scheduler 3.0',short:'Scheduling'}};
const appC=m=>(SYSTEMS.find(x=>x.m===m)||{c:'#666'}).c;
const SRC=['Patient search in the patient record · MRN 512907','Discharge summary in the patient record · Dr. L. Ferri, 10 Dec 17:20','Current medicines in the pharmacy program · read today','Admission medicine list in the pharmacy program · 05 Dec','Wound clinic calendar in the scheduler · read today','Registered GP in the patient record banner'];
const ct=(...n)=>n.map(x=>`<span class="cite" title="${esc(SRC[x-1])}">${x}</span>`).join(' ');
const val=x=>typeof x==='function'?x():x;
const lockG='<svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" aria-hidden="true"><rect x="5.5" y="10.5" width="13" height="10" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/></svg>';

/* scheduler grid: B booked, F free */
const TIMES=['09:00','09:20','09:40','10:00','10:20','10:40','11:00','11:20','11:40'];
const DAYS=[['mon','Mon 15/12'],['tue','Tue 16/12'],['wed','Wed 17/12'],['thu','Thu 18/12'],['fri','Fri 19/12']];
const BOOK={mon:'FBFBBFBFF',tue:'BBBFBFBFB',wed:'BFBBFBFFB',thu:'BBFBFFBBF',fri:'FBBFBFFBB'};
const cfg={late:false};
const slot=()=>cfg.late?{d:'wed',i:1,lab:'Wed 17 Dec 09:20',sh:'17/12/2026 09:20',to:'09:40'}:{d:'tue',i:3,lab:'Tue 16 Dec 10:00',sh:'16/12/2026 10:00',to:'10:20'};
const sk=(d,i)=>`bed-${d}-${i}`;

/* ───────── the run: 16 agent steps, then the gated Submit ───────── */
const STEPS=[
 {app:'EHR',plan:'Open S. Greco in the patient record',now:'Searching the patient record',
  ops:[{a:'app',v:'EHR'},{a:'type',k:'q',v:'GRECO'},{a:'click',t:'ehr-find',fx:s=>{s.ehrRes=true}},{a:'click',t:'ehr-row',fx:s=>{s.ehrSel=true}},
   {a:'read',t:'ehr-row',l:'read: GRECO, S. · MRN 512907 · bed 15 · confidence 0.99',p:'b'},{a:'click',t:'ehr-open',fx:s=>{s.ehr='patient';s.ehrTab='summary'}}],
  did:'Opened S. Greco in the patient record',saw:()=>`1 match for “GRECO” on your wards: MRN 512907, Bed 15, admitted 05 Dec ${ct(1)}`,why:'Name, MRN and bed must match the request before anything else is read.',tag:'Rule'},
 {app:'EHR',plan:'Open the discharge form',now:'Opening the Discharge tab',
  ops:[{a:'click',t:'ehr-tab-dis',fx:s=>{s.ehrTab='discharge'}},{a:'read',t:'ehr-dstat',l:'read: status draft · 4 fields empty',p:'b'}],
  did:'Opened the discharge form',saw:'Status draft. Summary written; medicines, follow-up and GP letter fields empty.',why:'These are the fields this run has to complete.'},
 {app:'EHR',plan:'Read the discharge summary',now:'Reading the discharge summary',
  ops:[{a:'read',t:'ehr-sum',l:'read: cellulitis, left lower leg · improving · confidence 0.97'},{a:'read',t:'ehr-plan',l:'read: plan · amoxicillin/clavulanic acid to 14/12, wound check in 5 days · 0.96',p:'b'}],
  did:'Read the discharge summary',saw:()=>`Cellulitis of the left lower leg, CRP 142 → 38 mg/L, afebrile 48 h. Plan: finish amoxicillin/clavulanic acid on 14 Dec, wound check in 5 days, letter to GP ${ct(2)}`,why:'Sets what the prescription and the follow-up must contain.'},
 {app:'RX',plan:'Open S. Greco in the pharmacy program',now:'Switching to the pharmacy program',
  ops:[{a:'app',v:'RX'},{a:'type',k:'rxmrn',v:'512907'},{a:'click',t:'rx-go',fx:s=>{s.rxPt=true;s.rxTab='current'}},{a:'read',t:'rx-ban',l:'read: GRECO, S. · DOB 09/02/1968 · matches the record',p:'b'}],
  did:'Opened S. Greco in the pharmacy program',saw:()=>`Typed MRN 512907. Name and date of birth match the record ${ct(1)}`,why:'The pharmacy program has no link to the record, so the agent enters the MRN as a person would.',tag:'Rule'},
 {app:'RX',plan:'Read current medicines',now:'Reading the current medicines',
  ops:[{a:'read',t:['rx-r1-m','rx-r1-f'],l:'read: Amoxicillin/clavulanic acid 875/125 mg every 8 h · from 09/12 · 0.99',p:'r'}],
  did:'Read the current medicines',saw:()=>`Amoxicillin/clavulanic acid 875/125 mg oral every 8 h since 9 Dec. No other active medicines ${ct(3)}`,why:'The discharge prescription starts from what is active now.'},
 {app:'RX',plan:'Read the admission medicine list',now:'Reading the admission medicine list',
  ops:[{a:'click',t:'rx-tab-adm',fx:s=>{s.rxTab='adm'}},{a:'read',t:['rx-a1-m','rx-a1-n'],l:'read: no regular home medicines recorded · 0.97',p:'b'}],
  did:'Read the admission medicine list',saw:()=>`No regular home medicines recorded on admission, 05 Dec ${ct(4)}`,why:'Every home medicine must be continued or deliberately stopped on the letter.'},
 {app:'RX',plan:'Reconcile against the admission list',now:'Comparing the two medicine lists',
  ops:[{a:'read',t:['rx-a1-m','rx-a1-n'],k:'warn',l:'flag: empty home list · confirm with the patient',p:'b'}],
  did:'Flagged for you: no home medicines on the admission list',saw:()=>`Nothing to continue or stop from home. An empty list can also mean nobody asked ${ct(3,4)}`,why:'The agent does not assume an empty list is complete. You confirm it with the patient before approving. Lists compared by rule.',tag:'Flag'},
 {app:'RX',plan:'Start a discharge prescription',now:'Starting a discharge prescription',
  ops:[{a:'click',t:'rx-new',fx:s=>{s.rxTab='dis'}},{a:'read',t:'rx-ref',l:'read: draft D-20431 · not sent',p:'b'}],
  did:'Started a discharge prescription',saw:'Empty form, reference D-20431, status draft.',why:'A draft can be saved without a signature. Sending it needs a prescriber.'},
 {app:'RX',plan:'Fill the antibiotic to finish the course',now:'Typing line 1 of the prescription',
  ops:[{a:'type',k:'d1m',v:'Amoxicillin/clavulanic acid'},{a:'type',k:'d1d',v:'875/125 mg'},{a:'type',k:'d1r',v:'Oral'},{a:'type',k:'d1f',v:'Every 8 hours'},{a:'type',k:'d1u',v:'3 days, to 14/12'}],
  did:'Filled amoxicillin/clavulanic acid 875/125 mg every 8 h to 14 Dec',saw:()=>`Oral since 9 Dec; the plan says finish on 14 Dec ${ct(2,3)}`,why:'Copied from the plan and the current order. The course length is a prescriber decision: you confirm it at the gate.'},
 {app:'RX',plan:'Check the dose; save the draft',now:'Checking the dose, then saving the draft',
  ops:[{a:'read',t:['f-d1d','f-d1f'],k:'ok',l:'dose rule: 875/125 mg every 8 h · adult table · no allergy recorded',p:'b'},
   {a:'read',t:'rx-egfr',k:'warn',l:'kidney check could not be done: no creatinine in 48 h',p:'b'},{a:'click',t:'rx-save',fx:s=>{s.rxSaved=true}}],
  did:'Checked the dose and saved the draft',saw:()=>`875/125 mg every 8 h is within the adult dose table and no allergy is recorded. The kidney-dose check could not be done: no creatinine in the last 48 h ${ct(3)}`,why:'Said as “could not be checked”, not “normal kidney function”. Whether a creatinine is needed before discharge is your decision. The draft is saved, not sent to pharmacy.',tag:'Rule'},
 {app:'BED',plan:'Open the wound clinic calendar',now:'Switching to the outpatient scheduler',
  ops:[{a:'app',v:'BED'},{a:'type',k:'bmrn',v:'512907'},{a:'click',t:'bed-go',fx:s=>{s.bedPt=true}},{a:'click',t:'bed-clinic',fx:s=>{s.bedDd=true}},
   {a:'click',t:'bed-dd-wound',fx:s=>{s.bedDd=false;s.bedClinic='Wound check · nurse-led';s.bedGrid=true}}],
  did:'Opened the wound clinic calendar',saw:'Nurse-led wound check, 20-minute slots, week of 15 Dec.',why:()=>`The summary asks for a wound check in 5 days ${ct(2)}`},
 {app:'BED',plan:'Find the first free slot in 5 days',now:'Reading the calendar grid',
  ops:()=>cfg.late?[{a:'read',t:[sk('mon',0),sk('mon',8)],k:'mute',l:'skip: Mon 15 Dec is day 4',p:'c'},{a:'read',t:[sk('tue',0),sk('tue',8)],k:'mute',l:'skip: you asked for later',p:'c'},
     {a:'read',t:sk('wed',0),l:'read: Wed 17 Dec 09:00 booked',p:'r'},{a:'read',t:sk('wed',1),l:'read: Wed 17 Dec 09:20 free · confidence 0.99',p:'r'}]
   :[{a:'read',t:[sk('mon',0),sk('mon',8)],k:'mute',l:'skip: Mon 15 Dec is day 4',p:'c'},{a:'read',t:[sk('tue',0),sk('tue',2)],l:'read: 09:00 to 09:40 booked',p:'r'},
     {a:'read',t:sk('tue',3),l:'read: Tue 16 Dec 10:00 free · confidence 0.99',p:'r'}],
  did:()=>`Found the first free slot: ${slot().lab}`,saw:()=>cfg.late?`Tue 16 Dec 10:00 free, but you asked for later. Wed 17 Dec 09:00 booked, 09:20 free ${ct(5)}`:`Mon 15 Dec is day 4. Tue 16 Dec: 09:00 to 09:40 booked, 10:00 free ${ct(5)}`,
  why:'Earliest free slot on or after 16 Dec (today plus 5 days), chosen by rule.',tag:'Rule'},
 {app:'BED',plan:'Select the slot, no booking yet',now:'Selecting the slot',
  ops:[{a:'click',t:()=>sk(slot().d,slot().i),fx:s=>{s.bedSel=true}},{a:'type',k:'breason',v:'Wound check, cellulitis left leg'},{a:'read',t:'bed-bstat',l:'read: not saved',p:'b'}],
  did:()=>`Selected ${slot().lab}, not booked yet`,saw:'Room W2, 20 minutes, status not saved.',why:'The booking is made only when you approve. If the slot goes in the meantime, the agent offers the next free one.'},
 {app:'EHR',plan:'Fill the record’s discharge form',now:'Typing into the discharge form',
  ops:[{a:'app',v:'EHR'},{a:'type',k:'rxref',v:'D-20431 · 1 medicine (draft)'},{a:'type',k:'stopped',v:'None: no home medicines recorded (confirm with the patient)'},{a:'type',k:'fu',v:()=>`Wound clinic W2 · ${slot().sh}`}],
  did:'Copied medicines and follow-up into the discharge form',saw:()=>`1 medicine in draft D-20431; no home medicines to stop; ${slot().lab} ${ct(3,4,5)}`,why:'Submit in the record releases the linked prescription and booking together.'},
 {app:'EHR',plan:'Fill the GP letter recipient',now:'Looking up the GP',
  ops:[{a:'read',t:'ehr-gp',l:'read: registered GP · Dr. E. Marchetti · 0.99',p:'b'},{a:'type',k:'gp',v:'Marchetti'},{a:'fx',fx:s=>{s.gpDd=true}},
   {a:'click',t:'ehr-gp-o1',fx:s=>{if(edits.gp===undefined)s.f.gp='Dr. E. Marchetti · Borgo Nuovo';s.gpDd=false}}],
  did:'Filled the GP letter recipient',saw:()=>`Registered GP: Dr. E. Marchetti, Borgo Nuovo. The lookup offered 2 doctors called Marchetti ${ct(6)}`,why:'Picked the one that matches the registered GP. The letter goes by secure e-mail.'},
 {app:'EHR',plan:'Assemble everything for your approval',now:'Checking every field before stopping',
  ops:[{a:'read',t:'f-rxref',k:'ok',l:''},{a:'read',t:'f-stopped',k:'ok',l:''},{a:'read',t:'f-fu',k:'ok',l:''},{a:'read',t:'f-gp',k:'ok',l:''},
   {a:'read',t:'ehr-submit',k:'lock',l:'stop: Submit needs Dr. Ferri'},{a:'fx',fx:s=>{s.gate=true}}],
  did:'Stopped before Submit',saw:'All fields filled. Nothing submitted, sent or booked.',why:'Submit discharges the patient, sends the prescription and books the visit. Only Dr. Ferri can approve that.',tag:'Wait'},
 {app:'EHR',plan:'Submit, only after your approval',now:'Pressing Submit discharge',
  ops:[{a:'click',t:'ehr-submit',fx:s=>{s.submitted=true;s.gate=false}},{a:'read',t:'ehr-ok',l:'read: discharge submitted · DSC-88213'}],
  did:'Pressed Submit discharge, once',saw:'Confirmation DSC-88213: prescription sent for pharmacist verification, wound check booked, letter queued.',why:'Approved by Dr. L. Ferri with PIN.'}
];
const ops=i=>val(STEPS[i].ops);
/* nominal duration of each step (s), estimated from its actions, so jumps and live runs keep similar clocks */
const est=o=>o.a==='app'?1.3:o.a==='click'?1.1:o.a==='type'?1+String(val(o.v)).length*.04:o.a==='read'?(o.l?1.6:.9):.3;
const NOMC=[0];STEPS.forEach((s,i)=>NOMC.push(NOMC[i]+Math.round(.4+ops(i).reduce((a,o)=>a+est(o),0))));
const NACT=STEPS.reduce((a,s,i)=>a+ops(i).length,0);
const FL={q:'Search',rxmrn:'pharmacy MRN',bmrn:'scheduler MRN',rxref:'Prescription',stopped:'Stopped medicines',fu:'Follow-up',gp:'GP letter recipient',breason:'Booking reason'};
[1,2,3].forEach(n=>['medicine','dose','route','frequency','duration'].forEach((w,j)=>{FL['d'+n+'mdrfu'[j]]=`line ${n} ${w}`}));

/* ───────── run state ───────── */
let S=null,done=0,status='idle',gen=0,stepMode=false,speed=1,booted=false,el=0,logs=[],replay=null,resumeAfter=false,looping=false,wake=null,tick=0,rro=null,planOpen=false,changed=new Set(),submitAt='',cx=450,cy=300;
const edits={};
const RM=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
const ABORT=new Error('run-abort');
const chk=g=>{if(g!==gen||cur!=='run')throw ABORT};
async function tk(ms,g,lv=true){await new Promise(r=>setTimeout(r,ms/speed));chk(g);while(lv&&status==='paused'){await new Promise(r=>{wake=r});chk(g)}}
function bump(){gen++;looping=false;const w=wake;wake=null;if(w)w()}
const pad=n=>String(n).padStart(2,'0');
const fmt=ms=>{const s=Math.floor(ms/1000);return pad(Math.floor(s/60))+':'+pad(s%60)};
const clock=sec=>{const t=9*3600+41*60+4+Math.round(sec);return pad(Math.floor(t/3600))+':'+pad(Math.floor(t/60)%60)+':'+pad(t%60)};

const init=()=>({app:'EHR',ehr:'search',ehrRes:false,ehrSel:false,ehrTab:'summary',rxPt:false,rxTab:'current',rxSaved:false,bedPt:false,bedDd:false,bedClinic:'',bedGrid:false,bedSel:false,gpDd:false,gate:false,submitted:false,f:{},focus:null,boxes:[],cur:null});
const mkBox=o=>({t:val(o.t),l:val(o.l)||'',k:o.k||'',p:o.p||''});
function inst(s,o){
 if(o.a==='app'){s.app=o.v;s.focus=null}
 else if(o.a==='click'){s.cur={t:val(o.t),m:'click'};s.focus=null;if(o.fx)o.fx(s)}
 else if(o.a==='type'){s.cur={t:'f-'+o.k,m:'type'};s.focus=o.k;if(edits[o.k]===undefined)s.f[o.k]=val(o.v)}
 else if(o.a==='read'){s.cur={t:val(o.t),m:'read',p:o.p};s.boxes.push(mkBox(o))}
 else if(o.a==='fx')o.fx(s)}
function build(n){const s=init();for(let i=0;i<n&&i<STEPS.length;i++){s.boxes=[];ops(i).forEach(o=>inst(s,o))}for(const k in edits)s.f[k]=edits[k];return s}
const START=()=>({you:true,did:'Started the run',sub:'Discharge S. Greco, Bed 15, in the patient record, pharmacy and scheduler. Model MedGemma 2 · agent prompt v3.2 · locked desktop VD-07.',t:clock(0)});
const entry=(i,sec)=>{const s=STEPS[i];return {i,app:s.app,did:val(s.did),saw:val(s.saw),why:val(s.why),tag:s.tag||'',t:clock(sec)}};
function setTo(n){done=n;logs=[START(),...STEPS.slice(0,Math.min(n,GATE)).map((s,i)=>entry(i,NOMC[i+1]))];el=NOMC[Math.min(n,GATE)]*1000;
 status=n>GATE?'done':n>=GATE?'gate':'paused';
 if(n>GATE){logs.push({you:true,did:'Approved the submission with PIN',sub:'Signed as Dr. L. Ferri. The agent may press Submit once.',t:clock(NOMC[GATE]+24)});el=(NOMC[GATE+1]+24)*1000;logs.push(entry(GATE,el/1000));submitAt=clock(el/1000)}}
function boot(){if(booted)return;booted=true;const q=new URLSearchParams(location.search).get('runstep');
 if(q===null){status='running';done=0;el=0;logs=[START()];return}
 setTo(q==='done'?GATE+1:Math.max(0,Math.min(GATE,parseInt(q,10)||0)))}

/* ───────── legacy program drawing (flat grey enterprise style, nothing like Corsia) ───────── */
const GL={
 find:'<svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><circle cx="5.6" cy="5.6" r="3.9" fill="#d7e6f6" stroke="#2b4f7c" stroke-width="1.4"/><path d="m8.4 8.4 4.2 4.2" stroke="#2b4f7c" stroke-width="2.2" stroke-linecap="round"/></svg>',
 save:'<svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><path d="M1.5 1.5h9l2 2v9h-11z" fill="#3a6db5"/><path d="M3.5 1.5h6v4h-6z" fill="#fff"/><path d="M3.5 8h7v4.5h-7z" fill="#dbe6f3"/></svg>',
 print:'<svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><rect x="3.5" y="1.5" width="7" height="4" fill="#fff" stroke="#666"/><rect x="1" y="5.5" width="12" height="5" fill="#9a9a9a"/><rect x="3.5" y="8.5" width="7" height="4.5" fill="#fff" stroke="#666"/></svg>',
 add:'<svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><path d="M2 1.5h6l3 3v8.5H2z" fill="#fff" stroke="#777"/><circle cx="10" cy="10" r="3.4" fill="#2f9a4a"/><path d="M10 8v4M8 10h4" stroke="#fff" stroke-width="1.4"/></svg>',
 doc:'<svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><path d="M2.5 1.5h6l3 3v8.5h-9z" fill="#fff" stroke="#777"/><path d="M4.5 7h5M4.5 9.5h5" stroke="#3a6db5"/></svg>',
 cal:'<svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><rect x="1.5" y="2.5" width="11" height="10" fill="#fff" stroke="#777"/><rect x="1.5" y="2.5" width="11" height="3" fill="#b8402f"/><path d="M4 8h2M8 8h2M4 10.5h2" stroke="#777"/></svg>',
 pill:'<svg width="13" height="13" viewBox="0 0 14 14" aria-hidden="true"><rect x="1.5" y="4.5" width="11" height="5" rx="2.5" fill="#fff" stroke="#777"/><path d="M7 4.5h3.5a2.5 2.5 0 0 1 0 5H7z" fill="#e67e22"/></svg>',
 info:'<svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="14" fill="#2c6fd1"/><circle cx="16" cy="9.5" r="2" fill="#fff"/><path d="M16 14v10" stroke="#fff" stroke-width="3.2" stroke-linecap="round"/></svg>'
};
const AGL={EHR:GL.doc,RX:GL.pill,BED:GL.cal};
const WC='<span class="run-wc" aria-hidden="true"><i><svg width="8" height="8" viewBox="0 0 8 8"><path d="M1 6.5h6" stroke="#111" stroke-width="1.6"/></svg></i><i><svg width="8" height="8" viewBox="0 0 8 8"><rect x="1" y="1" width="6" height="6" fill="none" stroke="#111" stroke-width="1.3"/></svg></i><i><svg width="8" height="8" viewBox="0 0 8 8"><path d="m1.2 1.2 5.6 5.6M6.8 1.2 1.2 6.8" stroke="#111" stroke-width="1.5"/></svg></i></span>';
const ctl=()=>status==='control';
const LB=(t,label,gl='',cls='')=>`<span class="run-lb ${cls}"${t?` data-run-t="${t}"`:''}>${gl}${label}</span>`;
const SEP='<span class="run-sep"></span>',TSP='<span class="run-tsp"></span>';
const F=(k,lbl)=>{const v=S.f[k]||'';if(ctl())return `<input class="run-in" data-run-f="${k}" data-run-t="f-${k}" value="${esc(v)}" aria-label="${esc(lbl||FL[k]||k)}" autocomplete="off">`;
 return `<span class="run-in${S.focus===k?' run-foc':''}" data-run-t="f-${k}"><span class="run-v" data-run-v="${k}">${esc(v)}</span>${S.focus===k?'<i class="run-caret"></i>':''}</span>`};
const HID=()=>`<span class="run-in run-hid">${lockG}Hidden from agent</span>`;
const DD=(v,t,ph)=>`<span class="run-in run-dd"${t?` data-run-t="${t}"`:''}><span class="run-v${ph?' run-ph':''}">${esc(v)}</span><i></i></span>`;
const FR=(l,c)=>`<div class="run-fr"><label>${l}</label><div class="run-frc">${c}</div></div>`;
const TABS=(list,on)=>`<div class="run-tabs">${list.map(([k,l,t])=>`<span class="run-tab${k===on?' on':''}"${t?` data-run-t="${t}"`:''}>${l}</span>`).join('')}</div>`;
const fill=(n,c)=>`<tr>${'<td></td>'.repeat(c)}</tr>`.repeat(n);
function frame(app,title,menus,tools,body,sb,extra=''){return `<div class="run-app run-a-${app}">
 <div class="run-tb"><span class="run-tbi">${AGL[app]}</span><span class="run-tbt">${esc(title)}</span>${WC}</div>
 <div class="run-menu">${menus.map(m=>`<span><u>${m[0]}</u>${m.slice(1)}</span>`).join('')}</div>
 <div class="run-tool">${tools}</div><div class="run-wb">${body}</div>
 <div class="run-sb">${sb.map(x=>`<span>${x}</span>`).join('')}</div>${extra}</div>`}

function ehrHtml(){
 const tools=LB('','Find',GL.find)+LB('','Save',GL.save)+LB('','Print',GL.print)+SEP+LB('','New note',GL.add)+LB('','Letters',GL.doc)+TSP+'<span class="run-tsm">Ward IM2 · Internal Medicine 2</span>';
 let body,title;
 if(S.ehr==='search'){title=APPS.EHR.name+' – Patient search';
  body=`<div class="run-pad"><fieldset class="run-fs"><legend>Find patient</legend><div class="run-row"><label>Name or MRN</label><span style="width:230px">${F('q')}</span>${LB('ehr-find','Search',GL.find)}${TSP}<label>Ward</label><span style="width:200px">${DD('IM2 · Internal Medicine 2')}</span></div></fieldset>
  <table class="run-grid" style="margin-top:10px"><colgroup><col style="width:22%"><col style="width:12%"><col style="width:15%"><col style="width:14%"><col style="width:15%"><col></colgroup>
  <thead><tr><th>Name</th><th>MRN</th><th>Date of birth</th><th>Ward / bed</th><th>Admitted</th><th>Consultant</th></tr></thead>
  <tbody>${S.ehrRes?`<tr class="${S.ehrSel?'sel':''}" data-run-t="ehr-row"><td>GRECO, S.</td><td>512907</td><td>09/02/1968</td><td>IM2 / 15</td><td>05/12/2026</td><td>FERRI L</td></tr>`:'<tr><td colspan="6" class="run-mut">Enter a name or MRN and press Search.</td></tr>'}${fill(9,6)}</tbody></table>
  <div class="run-brow"><span class="run-mut">${S.ehrRes?'1 patient found · search limited to your wards':'Search is limited to your wards'}</span>${TSP}${LB('ehr-open','Open record','','def')}${LB('','Close')}</div></div>`;
 }else{const dis=S.ehrTab==='discharge';title=`${APPS.EHR.name} – ${dis?'Discharge':'Summary'} – GRECO, S. (512907)`;
  const ban=`<div class="run-pb"><b>GRECO, S.</b><span>F, 58 y</span><span>DOB 09/02/1968</span><span>MRN 512907</span><span>IM2 bed 15</span><span>Adm 05/12/2026</span><span data-run-t="ehr-gp">GP: Dr. E. Marchetti</span><span>NKDA</span></div>`;
  const tabs=TABS([['sum','Summary'],['notes','Notes'],['res','Results'],['med','Medication'],['dis','Discharge','ehr-tab-dis'],['demo','Demographics']],dis?'dis':'sum');
  const gpl=S.gpDd?`<span class="run-ddl"><span class="hot" data-run-t="ehr-gp-o1">Dr. E. Marchetti · Borgo Nuovo practice</span><span data-run-t="ehr-gp-o2">Dr. F. Marchetti · Porta Sud practice</span></span>`:'';
  const inner=dis?`<div class="run-dis"><div class="run-col">
    <fieldset class="run-fs run-grow"><legend>Discharge summary · draft, FERRI L 10/12 17:20</legend><div class="run-ta" data-run-t="ehr-sum">
     <p><b>Diagnosis:</b> cellulitis, left lower leg.</p>
     <p><b>Course:</b> IV antibiotics from 05/12, then oral amoxicillin/clavulanic acid 875/125 mg every 8 h from 09/12. Afebrile for 48 h. CRP 142 → 38 mg/L. Redness receding inside the marked border.</p>
     <p><b>Background:</b> no regular home medicines recorded. No known drug allergies.</p>
     <p data-run-t="ehr-plan"><b>Plan:</b> finish amoxicillin/clavulanic acid on 14/12. Wound check in 5 days. Letter to GP.</p></div></fieldset>
    <fieldset class="run-fs"><legend>Patient contact</legend>${FR('Phone',HID())}${FR('Next of kin',HID())}</fieldset></div>
   <div class="run-col">
    <fieldset class="run-fs"><legend>Discharge medicines</legend>${FR('Prescription',F('rxref'))}${FR('Stopped',F('stopped'))}</fieldset>
    <fieldset class="run-fs"><legend>Follow-up</legend>${FR('Appointment',F('fu'))}</fieldset>
    <fieldset class="run-fs"><legend>GP letter</legend>${FR('Recipient',`<span class="run-rel">${F('gp')}${gpl}</span>${LB('','…')}`)}${FR('Send by',DD('Secure e-mail'))}</fieldset>
    <fieldset class="run-fs"><legend>Home address</legend>${HID()}</fieldset></div></div>
   <div class="run-brow"><span class="run-mut" data-run-t="ehr-dstat">${S.submitted?'Status: submitted 11/12/2026':'Status: draft · not submitted'}</span>${TSP}${LB('','Save draft',GL.save)}${LB('','Print',GL.print)}${LB('ehr-submit','Submit discharge','','def')}</div>`
   :`<div class="run-g2"><fieldset class="run-fs"><legend>Active problems</legend><div class="run-list"><div>Cellulitis, left lower leg · 05/12/2026</div></div></fieldset>
    <fieldset class="run-fs"><legend>Latest observations · 11/12 08:00</legend><div class="run-list"><div>Temp 36.7 °C · HR 76 · BP 126/76</div><div>RR 16 · SpO2 97% on air · NEWS2 0</div></div></fieldset>
    <fieldset class="run-fs"><legend>Social history</legend>${HID()}</fieldset><fieldset class="run-fs"><legend>Insurance</legend>${HID()}</fieldset>
    <fieldset class="run-fs run-span"><legend>Encounter</legend><div class="run-list"><div>Admitted 05/12/2026 via ER · consultant FERRI L · expected discharge 11/12/2026</div></div></fieldset></div>`;
  body=`${ban}${tabs}<div class="run-tc">${inner}</div>`}
 const modal=S.submitted?`<div class="run-modal" data-run-t="ehr-ok"><div class="run-tb"><span class="run-tbt">${APPS.EHR.name}</span></div><div class="run-mb">${GL.info}<div><b>Discharge submitted</b><p>Reference DSC-88213 · 11/12/2026 ${esc(submitAt||'09:43')}</p>
   <ul><li>Prescription D-20431 sent to pharmacy for verification</li><li>Wound clinic booked: ${esc(slot().sh)}, room W2</li><li>Letter queued to Dr. E. Marchetti</li><li>Bed 15 marked ready for cleaning</li></ul></div></div><div class="run-brow">${TSP}${LB('','OK','','def')}</div></div>`:'';
 return frame('EHR',title,['File','Edit','View','Patient','Orders','Reports','Tools','Help'],tools,body,[S.submitted?'Saved':'Ready','User: FERRI L (IM2)','Server WR-PRD-02','11/12/2026'],modal)}

function rxHtml(){
 const tools=LB('rx-new','New discharge Rx',GL.add)+LB('','Reconcile',GL.pill)+LB('','Print',GL.print)+SEP+LB('','Interactions')+TSP+'<span class="run-tsm">Prescriber: FERRI L</span>';
 let body,title=APPS.RX.name;
 if(!S.rxPt){title+=' – Select patient';
  body=`<div class="run-pad"><fieldset class="run-fs"><legend>Select patient</legend><div class="run-row"><label>MRN</label><span style="width:150px">${F('rxmrn')}</span>${LB('rx-go','Go','','def')}<span class="run-mut">Enter the MRN or scan the wristband.</span></div></fieldset><div class="run-blank">No patient selected</div></div>`;
 }else{title+=' – GRECO, S.';
  const ban=`<div class="run-pb" data-run-t="rx-ban"><b>GRECO, S.</b><span>DOB 09/02/1968</span><span>MRN 512907</span><span>Weight 68 kg</span><span data-run-t="rx-egfr">eGFR: no result in 48 h</span><span>Allergies: none known</span><span>Location IM2-15</span></div>`;
  const tabs=TABS([['current','Current','rx-tab-cur'],['adm','Admission list','rx-tab-adm'],['dis','Discharge Rx','rx-tab-dis'],['hist','History']],S.rxTab);
  let inner;
  if(S.rxTab==='current'){const rows=[['Amoxicillin/clavulanic acid','875/125 mg','Oral','Every 8 hours','09/12','—','Active']];
   inner=`<table class="run-grid"><colgroup><col style="width:17%"><col style="width:10%"><col style="width:8%"><col style="width:27%"><col style="width:9%"><col style="width:11%"><col></colgroup><thead><tr><th>Medicine</th><th>Dose</th><th>Route</th><th>Frequency</th><th>Start</th><th>End</th><th>Status</th></tr></thead>
    <tbody>${rows.map((r,i)=>`<tr>${r.map((c,j)=>`<td${j===0?` data-run-t="rx-r${i+1}-m"`:j===3?` data-run-t="rx-r${i+1}-f"`:''}>${c}</td>`).join('')}</tr>`).join('')}${fill(6,7)}</tbody></table>
    <fieldset class="run-fs" style="margin-top:8px"><legend>Dispensing notes</legend>${HID()}</fieldset>`;
  }else if(S.rxTab==='adm'){const rows=[['None recorded','—','—','Patient','—','No regular medicines reported on admission. FERRI L']];
   inner=`<table class="run-grid"><colgroup><col style="width:15%"><col style="width:9%"><col style="width:14%"><col style="width:11%"><col style="width:14%"><col></colgroup><thead><tr><th>Medicine</th><th>Dose</th><th>Frequency</th><th>Source</th><th>Decision</th><th>Note</th></tr></thead>
    <tbody>${rows.map((r,i)=>`<tr>${r.map((c,j)=>`<td${j===0?` data-run-t="rx-a${i+1}-m"`:j===5?` data-run-t="rx-a${i+1}-n"`:''}>${c}</td>`).join('')}</tr>`).join('')}${fill(8,6)}</tbody></table>
    <div class="run-brow"><span class="run-mut">Reconciled on admission by FERRI L, 05/12/2026 18:10</span></div>`;
  }else{const L=n=>`<tr><td class="run-num">${n}</td>${['m','d','r','f','u'].map(x=>`<td class="run-tdi">${F('d'+n+x)}</td>`).join('')}</tr>`;
   inner=`<div class="run-row" style="margin-bottom:8px"><b data-run-t="rx-ref">Discharge prescription · D-20431 · draft · not sent</b>${TSP}<span class="run-mut">Prescriber: FERRI L · supply: 14 days max</span></div>
    <table class="run-grid"><colgroup><col style="width:4%"><col style="width:17%"><col style="width:10%"><col style="width:9%"><col style="width:32%"><col></colgroup><thead><tr><th>#</th><th>Medicine</th><th>Dose</th><th>Route</th><th>Frequency</th><th>Duration</th></tr></thead>
    <tbody>${L(1)}${L(2)}${L(3)}${fill(5,6)}</tbody></table>
    <div class="run-brow"><span class="run-mut" data-run-t="rx-dstat">${S.rxSaved?'Draft D-20431 saved · not sent':'Not saved'}</span>${TSP}${LB('rx-save','Save draft',GL.save)}${LB('','Send to pharmacy','','def')}</div>`}
  body=`${ban}${tabs}<div class="run-tc">${inner}</div>`}
 return frame('RX',title,['File','Edit','Patient','Prescribe','Verify','Stock','Window','Help'],tools,body,[S.rxSaved?'Draft D-20431 saved':'Ready','Prescriber: FERRI L','Pharmacy: central','11/12/2026'])}

function bedHtml(){
 const tools=LB('','Book',GL.cal)+LB('','Cancel booking')+LB('','Print list',GL.print)+SEP+LB('','Day')+LB('','Week')+TSP+'<span class="run-tsm">Site: main outpatients</span>';
 let body,title=APPS.BED.name;
 if(!S.bedPt){title+=' – Find patient';
  body=`<div class="run-pad"><fieldset class="run-fs"><legend>Find patient</legend><div class="run-row"><label>MRN</label><span style="width:150px">${F('bmrn')}</span>${LB('bed-go','Find','','def')}</div></fieldset><div class="run-blank">No patient selected</div></div>`;
 }else{title+=' – GRECO, S.';const sl=slot();
  const ban=`<div class="run-pb"><b>GRECO, S.</b><span>MRN 512907</span><span>DOB 09/02/1968</span><span>Tel</span><span class="run-hidi">${lockG}hidden from agent</span><span>Referrer: FERRI L, IM2</span></div>`;
  const ddl=S.bedDd?`<span class="run-ddl"><span>Dermatology follow-up</span><span class="hot" data-run-t="bed-dd-wound">Wound check · nurse-led</span><span>Diabetes foot clinic</span><span>Vascular clinic</span></span>`:'';
  const cell=(d,i)=>{const sel=S.bedSel&&d===sl.d&&i===sl.i;const b=BOOK[d][i]==='B';return `<td class="${sel?'sl':b?'bk':'fr'}" data-run-t="${sk(d,i)}">${sel?'Selected':b?'Booked':'Free'}</td>`};
  const grid=S.bedGrid?`<div class="run-row" style="margin-bottom:6px"><b>Wound check · nurse-led · week of 15/12/2026</b>${TSP}${LB('','‹ Prev')}${LB('','Next ›')}</div>
    <table class="run-grid run-cal"><colgroup><col style="width:58px"><col><col><col><col><col></colgroup><thead><tr><th></th>${DAYS.map(([d,l])=>`<th data-run-t="bed-h-${d}">${l}</th>`).join('')}</tr></thead>
    <tbody>${TIMES.map((t,i)=>`<tr><td class="run-tm">${t}</td>${DAYS.map(([d])=>cell(d,i)).join('')}</tr>`).join('')}</tbody></table>
    <div class="run-mut" style="margin-top:6px">Patient names of other bookings are not shown in this view.</div>`
   :'<div class="run-blank">Select a clinic to show free slots</div>';
  const bk=S.bedSel?`<fieldset class="run-fs"><legend>Booking</legend><div class="run-list"><div><b>${sl.sh}–${sl.to}</b></div><div>Room W2 · 20 min · nurse-led</div></div>
    <div class="run-stk"><label>Reason</label>${F('breason')}</div><div class="run-brow"><span class="run-mut" data-run-t="bed-bstat">Not saved</span>${TSP}${LB('','Book','','def')}</div></fieldset>`:'';
  body=`${ban}<div class="run-tc run-bedg"><div class="run-col"><fieldset class="run-fs"><legend>Search</legend>
    <div class="run-stk"><label>Clinic</label><span class="run-rel">${DD(S.bedClinic||'Select clinic…','bed-clinic',!S.bedClinic)}${ddl}</span></div>
    <div class="run-stk"><label>From</label>${DD('15/12/2026')}</div><div class="run-stk"><label>Slot length</label>${DD('20 min')}</div></fieldset>${bk}</div><div class="run-col">${grid}</div></div>`}
 return frame('BED',title,['File','Edit','View','Book','Clinics','Reports','Help'],tools,body,['Ready','User: FERRI L','Site: main outpatients','11/12/2026'])}

function deskHtml(){const tabs=['EHR','RX','BED'].map(m=>`<span class="run-tt${S.app===m?' on':''}" data-run-t="task-${m}">${smono(m,18)}${APPS[m].short}</span>`).join('');
 return `<div class="run-task"><span class="run-tvd">${ic('runscreen',14)}VD-07</span>${tabs}<span class="run-tr"><span class="run-tlk">${lockG}Locked desktop · Dr. L. Ferri</span><span class="run-trec"><i></i>Rec <span id="runRecT">${fmt(el)}</span></span></span></div>${S.app==='EHR'?ehrHtml():S.app==='RX'?rxHtml():bedHtml()}`}

/* ───────── overlay: read boxes, cursor, ripples ───────── */
function rect(t){const st=$('#runStage');if(!st)return null;const sr=st.getBoundingClientRect(),k=sr.width/RW||1;let x1=1e9,y1=1e9,x2=-1e9,y2=-1e9,f=0;
 for(const key of [].concat(t)){const e=st.querySelector(`[data-run-t="${key}"]`);if(!e)continue;const r=e.getBoundingClientRect();f=1;x1=Math.min(x1,r.left);y1=Math.min(y1,r.top);x2=Math.max(x2,r.right);y2=Math.max(y2,r.bottom)}
 return f?{x:(x1-sr.left)/k,y:(y1-sr.top)/k,w:(x2-x1)/k,h:(y2-y1)/k}:null}
function pt(t,m,p){const r=rect(t);if(!r)return null;
 if(m==='type')return {x:r.x+Math.min(16,r.w/2),y:r.y+r.h/2+2};
 if(m==='read'){if(p==='r')return {x:r.x+Math.min(r.w*.45,110),y:r.y+r.h/2+2};
  if(p==='b')return {x:r.w>480?r.x+r.w*.78:r.x+r.w-8,y:r.y+Math.min(r.h/2+2,r.h-4)};
  return {x:Math.min(r.x+r.w-6,r.x+300),y:r.y+r.h-3}}
 return {x:r.x+Math.min(r.w/2,46),y:r.y+r.h/2+1}}
function paintBoxes(nw=-1){const ov=$('#runOv');if(!ov)return;
 ov.innerHTML=S.boxes.map((b,i)=>{const r=rect(b.t);if(!r)return '';
  let pc=b.p||'';if(!pc||pc==='b'){if(r.x+r.w/2>RW*.55)pc+=' ra';if(!b.p&&r.y<96)pc='b'+(pc.includes('ra')?' ra':'')}
  if(b.p==='r'&&r.x+r.w>RW-260)pc='b';
  return `<div class="run-box${b.k?' run-'+b.k:''}${i===nw?' run-new':''}" style="left:${(r.x-3).toFixed(1)}px;top:${(r.y-3).toFixed(1)}px;width:${(r.w+6).toFixed(1)}px;height:${(r.h+6).toFixed(1)}px">${b.l?`<span class="run-bl ${pc}">${b.k==='lock'?lockG:''}${esc(b.l)}</span>`:''}</div>`}).join('')}
function setTag(m){const t=$('#runCtag');if(t)t.textContent=m==='type'?'Typing':m==='read'?'Reading':'Agent'}
function place(p){const c=$('#runCur');if(!c||!p)return;c.style.transition='none';c.style.transform=`translate(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px)`;c.classList.toggle('run-cl',p.x>RW-110);cx=p.x;cy=p.y}
function placeCur(){place(S.cur&&pt(S.cur.t,S.cur.m,S.cur.p)||{x:450,y:300});setTag(S.cur&&S.cur.m)}
function rip(){const l=$('#runFx');if(!l||RM())return;const r=document.createElement('span');r.className='run-rip';r.style.left=cx+'px';r.style.top=cy+'px';l.append(r);setTimeout(()=>r.remove(),650)}
function paint(){const d=$('#runDesk');if(!d)return;d.innerHTML=deskHtml();paintBoxes()}
async function moveTo(t,m,g,lv,pl){S.cur={t,m,p:pl};const p=pt(t,m,pl);if(!p)return;const c=$('#runCur');if(!c)return;setTag(m);
 const d=Math.hypot(p.x-cx,p.y-cy);if(RM()||d<3){place(p);return}
 const ms=Math.round(Math.min(950,260+d*.9));c.style.transition=`transform ${Math.round(ms/speed)}ms cubic-bezier(.45,.05,.25,1)`;
 c.style.transform=`translate(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px)`;c.classList.toggle('run-cl',p.x>RW-110);cx=p.x;cy=p.y;await tk(ms+30,g,lv)}
async function anim(o,g,lv){
 if(o.a==='app'){if(S.app!==o.v){await moveTo('task-'+o.v,'click',g,lv);rip();await tk(160,g,lv);S.app=o.v;S.focus=null;paint();await tk(440,g,lv)}return}
 if(o.a==='click'){await moveTo(val(o.t),'click',g,lv);rip();await tk(170,g,lv);S.focus=null;if(o.fx)o.fx(S);paint();await tk(340,g,lv);return}
 if(o.a==='type'){const k=o.k;await moveTo('f-'+k,'type',g,lv);rip();S.focus=k;
  if(edits[k]!==undefined){paint();await tk(320,g,lv);return}
  S.f[k]='';paint();await tk(150,g,lv);const v=String(val(o.v));
  for(let i=0;i<v.length;i++){S.f[k]+=v[i];const e=document.querySelector(`[data-run-v="${k}"]`);if(e)e.textContent=S.f[k];await tk(22+(v.charCodeAt(i)*13)%30,g,lv)}
  await tk(220,g,lv);return}
 if(o.a==='read'){await moveTo(val(o.t),'read',g,lv,o.p);S.boxes.push(mkBox(o));paintBoxes(S.boxes.length-1);await tk(o.l?1000:420,g,lv);return}
 if(o.a==='fx'){o.fx(S);paint();await tk(300,g,lv)}}
async function playStep(i,g,lv=true){S.boxes=[];paintBoxes();await tk(380,g,lv);
 if(RM()){await tk(900,g,lv);S=build(i+1);paint();placeCur();return}
 for(const o of ops(i))await anim(o,g,lv)}

/* ───────── run control ───────── */
async function loop(){if(looping)return;looping=true;const g=gen;
 try{S=build(done);paint();placeCur();
  while(done<GATE){refresh();await playStep(done,g);commit(done);if(stepMode&&done<GATE){status='paused';refresh();break}}
  if(done>=GATE&&g===gen&&status==='running'){status='gate';refresh();$('#runGate .btn.pri')?.focus({preventScroll:true})}
 }catch(e){if(e!==ABORT)throw e}finally{if(g===gen)looping=false}}
function commit(i){done=i+1;const e=entry(i,el/1000);logs.push(e);appendLog(e);refresh()}
function addYou(did,sub){const e={you:true,did,sub,t:clock(el/1000)};logs.push(e);appendLog(e)}
function resume(){if(replay!==null){resumeAfter=true;backLive();return}if(status!=='paused')return;status='running';refresh();if(looping){const w=wake;wake=null;if(w)w()}else loop()}
function takeover(){if(['done','stopped','submitting','control'].includes(status))return;if(replay!==null){replay=null;hlLog(-1)}
 bump();status='control';changed=new Set();S=build(Math.min(done,GATE));S.focus=null;S.boxes=[];paint();
 addYou('Took over the screen',`The agent stopped at step ${Math.min(done+1,GATE)} and is not acting until you hand back.`);refresh()}
function handback(){if(status!=='control')return;const list=[...changed].map(k=>FL[k]||k);
 addYou('Handed control back',list.length?`You changed: ${list.join(', ')}. The agent keeps your values and re-read the screen.`:'No fields changed. The agent re-read the screen and carries on.');
 status=done>=GATE?'gate':'running';S=build(done);paint();placeCur();refresh();if(status==='running')loop()}
function stop(){if(['done','stopped','submitting'].includes(status))return;if(replay!==null){replay=null;hlLog(-1)}bump();status='stopped';
 addYou('Stopped the run',done>=10?'Nothing was submitted. Prescription draft D-20431 stays unsent and can be deleted.':'Nothing was submitted or saved.');S=build(Math.min(done,GATE));paint();placeCur();refresh()}
function restart(){bump();for(const k in edits)delete edits[k];cfg.late=false;replay=null;setTo(0);logs=[START()];el=0;status='running';S=build(0);paint();placeCur();const l=$('#runLog');if(l)l.innerHTML=logs.map(leHtml).join('');refresh();loop()}
async function replayStep(i){if(['control','submitting'].includes(status)||i>=done)return;
 if(replay===null){resumeAfter=status==='running';if(status==='running')status='paused'}
 bump();replay=i;const g=gen;refresh();hlLog(i);S=build(i);S.boxes=[];paint();placeCur();
 try{await tk(300,g,false);if(RM()){S=build(i+1);paint();placeCur()}else for(const o of ops(i))await anim(o,g,false)}catch(e){if(e!==ABORT)throw e}}
function backLive(){bump();replay=null;hlLog(-1);S=build(done);paint();placeCur();if(resumeAfter){resumeAfter=false;status='running';refresh();loop()}else refresh()}
async function submit(){bump();status='submitting';const g=gen;addYou('Approved the submission with PIN','Signed as Dr. L. Ferri. The agent may press Submit once.');refresh();
 try{S=build(GATE);paint();placeCur();await playStep(GATE,g,false);submitAt=clock(el/1000);commit(GATE);status='done';S.submitted=true;paint();refresh();
  toast('Discharge submitted · prescription sent to pharmacy for verification · logged')}catch(e){if(e!==ABORT)throw e}}

/* ───────── page parts ───────── */
const ST={running:['run-st-run','Running'],submitting:['run-st-run','Submitting'],paused:['warn','Paused'],gate:['warn','Waiting for you'],control:['ok','You are in control'],done:['ok','Done'],stopped:['bad','Stopped'],idle:['','Ready']};
function statHtml(){const m=ST[status];const n=Math.min(done,GATE);
 return `<span class="chip ${m[0]}"><span class="d"></span>${m[1]}</span><span class="run-el" aria-label="Elapsed time">${ic('runclock',15)}<b id="runEl">${fmt(el)}</b></span><span class="run-stn">${status==='done'?'Submitted':n>=GATE?`${GATE} of ${GATE} steps`:`Step ${n+1} of ${GATE}`}</span>`}
function btnsHtml(){const s=status,off=['done','stopped','submitting'].includes(s);
 const main=s==='paused'||replay!==null?`<button class="btn" id="runMain" data-run-act="resume">${ic(stepMode&&replay===null?'runstep':'runplay',16)}${replay!==null?'Back to live':stepMode?'Next step':'Resume'}</button>`
  :s==='done'||s==='stopped'?`<button class="btn" id="runMain" data-run-act="restart">${ic('runreplay',16)}Run again</button>`
  :`<button class="btn" id="runMain" data-run-act="pause"${s==='running'?'':' disabled'}>${ic('runpause',16)}Pause</button>`;
 return `${main}<button class="btn run-tog" id="runStepMode" data-run-act="stepmode" aria-pressed="${stepMode}">${ic('runstep',16)}Step mode</button>
  <div class="seg sm run-speed" role="radiogroup" aria-label="Speed">${[1,2].map(v=>`<button role="radio" aria-checked="${speed===v}" data-run-speed="${v}">${v}×</button>`).join('')}</div>
  ${s==='control'?`<button class="btn pri" id="runTake" data-run-act="handback">${ic('runhand',16)}Hand back</button>`:`<button class="btn" id="runTake" data-run-act="takeover"${off?' disabled':''}>${ic('runhand',16)}Take over</button>`}
  <button class="btn run-stop" id="runStop" data-run-act="stop"${off?' disabled':''}>${ic('runstop',15)}Stop</button>`}
function banHtml(){
 if(status==='control')return `<div class="run-ban ctl" role="status">${ic('runhand',16)}<span><b>You are in control.</b> The agent has stopped. Edit any field, then hand back.</span><button class="btn pri run-mini" data-run-act="handback">Hand back</button></div>`;
 if(replay!==null){const e=[...logs].reverse().find(x=>x.i===replay);return `<div class="run-ban" role="status">${ic('runreplay',16)}<span><b>Replay of step ${replay+1}</b> · ${esc(STEPS[replay].plan)}${e?' · recorded '+e.t:''}</span><button class="btn run-mini" data-run-act="live">Back to live</button></div>`}
 if(status==='stopped')return `<div class="run-ban" role="status">${ic('runstop',15)}<span><b>Stopped.</b> Nothing was submitted.</span></div>`;
 return ''}
function tlHtml(){const segs=[];STEPS.forEach((s,i)=>{if(i>GATE)return;const l=segs[segs.length-1];if(l&&l.a===s.app)l.n++;else segs.push({a:s.app,n:1})});
 const N=STEPS.length,f=Math.min(done,N-1)/(N-1);
 return `<header class="ch"><span class="cat">${ic('runrec',17)}Recording</span><span class="run-tlsub">${replay!==null?`Replaying step ${replay+1}`:`${Math.min(done,GATE)} of ${GATE} steps · ${NACT} actions, each with a reason`}</span><span class="time">Select a completed step to replay it</span></header>
 <div class="run-track" role="group" aria-label="Run timeline"><span class="run-fill" style="width:calc((100% - 16px) * ${f.toFixed(3)})"></span>
 ${STEPS.map((s,i)=>{const isS=i===GATE,dn=i<done,nw=i===done&&['running','paused','submitting'].includes(status);const can=dn&&!['control','submitting'].includes(status);
  return `<button class="run-dot${dn?' done':''}${nw?' now':''}${isS?' lock':''}${replay===i?' sel':''}"${can?'':' disabled'} data-run-tl="${i}" aria-label="Step ${i+1}: ${esc(s.plan)}${dn?', completed. Replay':isS?', needs your approval':', not run yet'}" title="${i+1}. ${esc(s.plan)}">${isS&&!dn?ic('runlock',10):''}</button>`}).join('')}</div>
 <div class="run-apps" aria-hidden="true">${segs.map(g=>`<span style="flex:${g.n}"><i style="background:${appC(g.a)}"></i>${APPS[g.a].short}</span>`).join('')}<span style="flex:1"><i style="background:var(--warn)"></i>You</span></div>`}
function planHtml(){const n=Math.min(done,GATE),end=done>=GATE&&status!=='running';
 const row=(s,i)=>{const isS=i===GATE;let c='run-td',k='<span class="run-o"></span>';
  if(i<done){c='done';k=ic('check',15)}
  else if(isS){c=status==='gate'||status==='submitting'?'wait':'lock';k=ic('runlock',14)}
  else if(i===done&&['running','paused','control'].includes(status)){c='now';k=status==='running'?'<span class="run-spin"></span>':'<span class="run-o on"></span>'}
  return `<li class="run-pi ${c}"${c==='now'?' aria-current="step"':''}><span class="run-pk">${k}</span>${smono(s.app,18)}<span class="run-plt">${esc(s.plan)}</span>${c==='wait'?'<span class="run-pw">Waiting for you</span>':''}</li>`};
 return `<header class="ch"><span class="cat">${ic('check',17)}Plan</span><span class="time">${n} of ${GATE} done</span>${end?`<button class="btn run-mini" data-run-act="plantog" aria-expanded="${planOpen}">${planOpen?'Hide steps':'Show steps'}</button>`:''}</header>
 <div class="run-prog" role="progressbar" aria-label="Plan progress" aria-valuemin="0" aria-valuemax="${GATE}" aria-valuenow="${n}"><span style="width:${(n/GATE*100).toFixed(1)}%"></span></div>
 ${!end||planOpen?`<ol class="run-pl" id="runPlan">${STEPS.map(row).join('')}</ol>`:''}`}
function nowHtml(){
 if(replay!==null)return `<span>${ic('runreplay',14)}Viewing a replay from the recording. The live run is paused.</span>`;
 if(status==='running'&&done<GATE)return `<span class="typing">${esc(STEPS[done].now)} <i></i><i></i><i></i></span>`;
 if(status==='submitting')return '<span class="typing">Pressing Submit discharge <i></i><i></i><i></i></span>';
 if(status==='paused')return `<span>${ic('runpause',14)}Paused at step ${done+1}${stepMode?' · step mode: one step per click':''}</span>`;
 if(status==='gate')return `<span>${ic('runlock',14)}Stopped before Submit. Waiting for your approval.</span>`;
 if(status==='control')return `<span>${ic('runhand',14)}The agent is stopped while you are in control.</span>`;
 if(status==='done')return `<span>${ic('check',14)}Finished. Recording and log saved to the audit trail.</span>`;
 if(status==='stopped')return `<span>${ic('runstop',14)}Stopped by you.</span>`;
 return ''}
const ed=k=>edits[k]!==undefined?'<span class="run-edt">Edited by you</span>':'';
function gateHtml(){
 if(status==='control'&&done>=GATE)return `<section class="card run-gate ctl"><span class="ailbl">${ic('runhand',14)}You are in control</span><h3>Edit any field in the window</h3><p class="run-gp">The agent has stopped and does nothing until you hand back. It will then re-read the screen and keep your values.</p><div class="run-gacts"><button class="btn pri" data-run-act="handback">${ic('runhand',16)}Hand back</button></div></section>`;
 if(status==='done')return `<section class="card run-gate run-ok"><span class="ailbl">${ic('check',14)}Submitted after your approval</span><h3>Discharge submitted at ${esc(submitAt)}</h3>
  <ul class="run-dl"><li>Discharge DSC-88213 saved to the record</li><li>Prescription D-20431 sent to pharmacy for verification</li><li>Wound check booked: ${esc(slot().lab)}, room W2</li><li>Letter queued to Dr. E. Marchetti</li></ul>
  <span class="note">Approved by Dr. L. Ferri with PIN. Recording (${fmt(el)}) and ${NACT} logged actions saved to the audit trail · model MedGemma 2 · agent prompt v3.2.</span>
  <div class="run-gacts"><button class="btn" data-launch="the run recording">${ic('runrec',16)}Open recording</button><button class="btn" data-run-act="restart">${ic('runreplay',16)}Run again</button></div></section>`;
 if(done<GATE||status==='stopped')return '';
 const f=S.f,line=n=>['m','d','r','f','u'].map(x=>f['d'+n+x]).filter(Boolean);
 const medTxt=n=>{const g=x=>f['d'+n+x]||'';const r=g('r')&&g('r')!=='Oral'?' '+g('r'):'';return `<b>${esc(g('m'))}</b> ${esc(g('d')+r)}, ${esc(g('f').toLowerCase())}${g('u')?' · '+esc(g('u').charAt(0).toLowerCase()+g('u').slice(1)):''}`};
 const meds=[[1,ct(2,3)],[2,ct(3)],[3,ct(3)]].filter(([n])=>line(n).length).map(([n,c])=>`<li>${medTxt(n)} ${c}</li>`).join('');
 return `<section class="card run-gate" aria-labelledby="runGateH"><span class="ailbl">${ic('runlock',14)}Approval gate · nothing sent yet</span><h3 id="runGateH">Ready to submit. Waiting for you</h3>
  <p class="run-gp">Filled in 3 programs, then stopped before Submit. One Submit in the record releases all of this.</p>
  <dl class="run-gdl"><dt>Patient</dt><dd>S. Greco · 58 F · MRN 512907 · Bed 15 ${ct(1)}</dd>
   <dt>Diagnosis</dt><dd>Cellulitis, left lower leg, improving ${ct(2)}</dd>
   <dt>Medicines</dt><dd><ul class="run-gm">${meds}</ul><small>Draft D-20431 · dose checked by rule · kidney check not done: no creatinine in 48 h</small>${rv('med','I checked the medicine, dose and course length')}</dd>
   <dt>Home medicines</dt><dd>${esc(f.stopped||'—')} ${ct(4)}${ed('stopped')}${rv('home','I confirmed with the patient: no regular medicines')}</dd>
   <dt>Follow-up</dt><dd>${esc(f.fu||'—')} ${ct(5)}${ed('fu')}<small>Booked only when you approve</small>${rv('fu','I checked the follow-up')}</dd>
   <dt>GP letter</dt><dd>${esc(f.gp||'—')} · secure e-mail ${ct(6)}${ed('gp')}${rv('gp','I checked the GP letter recipient')}</dd></dl>
  ${aiDisHtml('run-dc')}
  <div class="run-gacts"><button class="btn pri" data-run-act="approve" ${rvLeft()?'disabled':''}>${ic('runlock',16)}${rvLeft()?`Review ${rvLeft()} more`:'Approve with PIN'}</button><button class="btn" data-run-act="change">Change something</button><button class="btn" data-run-act="reject">${ic('x',15)}Reject</button><button class="btn" data-run-act="takeover">${ic('runhand',16)}Take over</button><button class="link" data-ai-dis="run-dc" style="all:unset;cursor:pointer;font-size:13px;color:var(--accent-ink);padding:4px 6px">I disagree — why?</button></div>
  <span class="note">A discharge is high risk. Tick each part once you have checked it; then the agent presses Submit once, only after your PIN. Rejecting needs a reason and your PIN, the same effort. Everything is logged with the recording.</span></section>`}
const RV={};const RVK=['med','home','fu','gp'];const rvLeft=()=>RVK.filter(k=>!RV[k]).length;
const rv=(k,l)=>`<button type="button" class="btn run-mini" role="checkbox" aria-checked="${!!RV[k]}" data-run-rv="${k}" style="margin-top:4px">${RV[k]?ic('check',13):''}${esc(l)}</button>`;
function leHtml(e){
 if(e.you)return `<li class="run-le you"><div class="run-leh">${av('me')}<b>${esc(e.did)}</b><time>${e.t}</time></div>${e.sub?`<p>${esc(e.sub)}</p>`:''}</li>`;
 const tg=e.tag==='Rule'?`<span class="run-tag">${ic('check',12)}Checked by rule, not by the model</span>`:e.tag==='Flag'?`<span class="run-tag w">${ic('flag',12)}Flag carried to the GP letter</span>`:e.tag==='Wait'?`<span class="run-tag w">${ic('runlock',12)}Needs your approval</span>`:'';
 return `<li class="run-le${e.tag==='Flag'||e.tag==='Wait'?' warn':''}" data-run-li="${e.i}"><div class="run-leh">${smono(e.app,22)}<b>${e.did}</b><time>${e.t}</time></div><dl><dt>Saw</dt><dd>${e.saw}</dd><dt>Why</dt><dd>${e.why}</dd></dl>${tg}</li>`}
function appendLog(e){const l=$('#runLog');if(!l)return;l.insertAdjacentHTML('beforeend',leHtml(e));l.scrollTop=l.scrollHeight}
function hlLog(i){const l=$('#runLog');if(!l)return;l.querySelectorAll('.hl').forEach(x=>x.classList.remove('hl'));if(i<0)return;const all=l.querySelectorAll(`[data-run-li="${i}"]`);const e=all[all.length-1];if(e){e.classList.add('hl');l.scrollTop=e.offsetTop-l.clientHeight/2+e.offsetHeight/2}}
function scrollPlan(){const ol=$('#runPlan');const n=ol&&ol.querySelector('.now,.wait');if(n)ol.scrollTop=n.offsetTop-ol.clientHeight/2+n.offsetHeight/2}
function refresh(){if(cur!=='run')return;const a=document.activeElement;let key=null;
 if(a&&a.closest&&a.closest('#view')){key=a.id?'#'+a.id:a.dataset.runAct?`[data-run-act="${a.dataset.runAct}"]`:a.dataset.runSpeed?`[data-run-speed="${a.dataset.runSpeed}"]`:a.dataset.runTl?`[data-run-tl="${a.dataset.runTl}"]`:null}
 const set=(s,h)=>{const e=$(s);if(e)e.innerHTML=h};
 set('#runStat',statHtml());set('#runBtns',btnsHtml());set('#runGate',gateHtml());set('#runPlanC',planHtml());set('#runTL',tlHtml());set('#runNow',nowHtml());set('#runBan',banHtml());
 const sc=$('#runScreen');if(sc)sc.classList.toggle('ctl',status==='control');const rc=$('#runRecChip');if(rc){const sv=['done','stopped'].includes(status);rc.classList.toggle('run-saved',sv);rc.innerHTML='<span class="d"></span>'+(sv?'Recording saved':'Recording')}const dk=$('#runDesk');if(dk)dk.setAttribute('aria-hidden',String(status!=='control'));
 if(key){const n=document.querySelector('#view '+key);if(n&&!n.disabled)n.focus({preventScroll:true})}
 scrollPlan()}
function fit(){const b=$('#runScreen'),st=$('#runStage');if(!b||!st)return;const k=b.clientWidth/RW;st.style.transform=`scale(${k})`;b.style.height=(RH*k).toFixed(1)+'px'}

const CURSVG='<svg width="22" height="26" viewBox="0 0 22 26" aria-hidden="true"><path d="M2 2v18.5l4.9-4.6 3.3 7.4 3.2-1.4-3.2-7.2h6.9z" fill="#fff" stroke="#0b0b0d" stroke-width="1.5" stroke-linejoin="round"/></svg>';
const WHY=[['runplug','Works with programs that have no API','It uses the same screens and fields you do. Nothing in the hospital has to be rebuilt or connected first.'],
 ['runrec','Every action recorded as video and log','Each click and keystroke has a time, what the agent saw, why it acted and the source it used.'],
 ['shield','Locked virtual desktop, your own sign-in','Runs under Dr. Ferri’s sign-in in an isolated desktop. It sees what Dr. Ferri can see, never more, and cannot press Submit without approval.']];

V.run=()=>{boot();if(replay!==null){replay=null;if(resumeAfter){resumeAfter=false;status='running'}}
 if(status==='submitting'){setTo(GATE+1)}
 S=build(done);
 return `<div class="run">
 <section class="run-head">
  <div class="run-hl"><span class="ailbl">${ic('runscreen',15)}Computer-use agent · works in the programs you already use</span>
   <h2>Prepare S. Greco’s discharge, Bed 15</h2>
   <div class="run-chips"><span class="run-pt"><span class="av" style="background:linear-gradient(140deg,#d9a13b,#a8741c)" aria-hidden="true">SG</span>S. Greco · 58 F · Bed 15 · cellulitis</span><span class="chip">${ic('shield',13)}Runs as Dr. L. Ferri</span><span class="chip run-rec" id="runRecChip"><span class="d"></span>Recording</span></div></div>
  <div class="run-hr"><div class="run-stat" id="runStat" role="status">${statHtml()}</div><div class="run-btns" id="runBtns">${btnsHtml()}</div></div>
 </section>
 <div class="run-body">
  <div class="run-left">
   <section class="card run-scard" aria-label="Agent screen">
    <div class="run-screen${status==='control'?' ctl':''}" id="runScreen">
     <div class="run-stage" id="runStage">
      <div class="run-wall" aria-hidden="true"><span class="run-wlab">${lockG}Outside the app window · masked from the agent</span></div>
      <div class="run-desk" id="runDesk" aria-hidden="${status!=='control'}">${deskHtml()}</div>
      <div class="run-ov" id="runOv" aria-hidden="true"></div><div class="run-fxl" id="runFx" aria-hidden="true"></div>
      <div class="run-cur" id="runCur" aria-hidden="true">${CURSVG}<span class="run-ctag" id="runCtag">Agent</span></div>
     </div>
     <div class="run-banw" id="runBan">${banHtml()}</div>
    </div>
    <div class="run-mask">${ic('runmask',16)}<span><b>Masking on.</b> The agent sees only the app window. Everything outside it is blurred, and 5 patient fields this task does not need are hidden: phone, home address, next of kin, social history, insurance.</span>
     <span class="run-leg" aria-hidden="true"><span><i></i>Read</span><span><i class="w"></i>Flag</span><span><i class="l"></i>Needs you</span></span></div>
   </section>
   <section class="card run-tl" id="runTL">${tlHtml()}</section>
   <section class="card run-why"><header class="ch"><span class="cat">${ic('runscreen',17)}Why a screen agent</span><span class="time">MedGemma 2 · hospital servers</span></header>
    <div class="run-whyg">${WHY.map(([i,t,d])=>`<div class="run-whyi"><span class="run-wic">${ic(i,17)}</span><b>${t}</b><span>${d}</span></div>`).join('')}</div></section>
  </div>
  <div class="run-right">
   <div class="run-gatew" id="runGate">${gateHtml()}</div>
   <section class="card run-planc" id="runPlanC">${planHtml()}</section>
   <section class="card run-logc"><header class="ch"><span class="cat">${ic('note',17)}Action log</span><span class="time">What it saw, did and why</span></header>
    <ol class="run-log" id="runLog" role="log" aria-live="polite" aria-label="Agent action log">${logs.map(leHtml).join('')}</ol>
    <div class="run-now" id="runNow">${nowHtml()}</div></section>
  </div>
 </div>
 <p class="sample">Sample run on invented programs and data. Program names are generic on purpose.</p></div>`};

HOOKS.run=()=>{bump();fit();if(!rro)rro=new ResizeObserver(()=>{if(cur==='run')fit()});rro.disconnect();const sc=$('#runScreen');if(sc)rro.observe(sc);
 paintBoxes();placeCur();scrollPlan();const lg=$('#runLog');if(lg)lg.scrollTop=lg.scrollHeight;
 clearInterval(tick);tick=setInterval(()=>{if(cur!=='run'){clearInterval(tick);return}
  if(status==='running'||status==='submitting'){el+=250;const e=$('#runEl');if(e)e.textContent=fmt(el);const r=$('#runRecT');if(r)r.textContent=fmt(el)}},250);
 if(status==='running')loop()};

/* ───────── dialogs ───────── */
function approveDlg(){const sl=slot();
 openDialog(`<span class="ailbl">${ic('runlock',15)}Approval · discharge S. Greco, Bed 15</span><h2>Approve and let the agent press Submit</h2>
  <p>Submit discharges S. Greco, sends prescription D-20431 to pharmacy for verification, books the wound check on ${esc(sl.lab)} and queues the letter to Dr. E. Marchetti.</p>
  <div class="orderline">${ic('check',18)}<span>1 discharge medicine: amoxicillin/clavulanic acid 875/125 mg every 8 h to 14 Dec; no home medicines, confirmed by you <span class="cite">3</span> <span class="cite">4</span></span></div>
  <div class="orderline">${ic('check',18)}<span>Wound check ${esc(sl.lab)}, room W2 <span class="cite">5</span></span></div>
  <label class="field">Sign with your PIN<input type="password" inputmode="numeric" autocomplete="off" placeholder="4–6 digits" id="runpin" maxlength="6" aria-describedby="runpinerr"></label><span id="runpinerr" role="alert" class="run-err"></span>
  <div class="dacts"><button class="btn" data-close>Cancel</button><button class="btn pri" data-run-act="pin">Approve and submit</button></div>`,'Approve the discharge');
 const p=$('#runpin');if(p)p.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();doPin()}})}
function rejectDlg(){decideDialog({mode:'reject',risk:'high',lbl:'Discharge planner · Bed 15 · S. Greco',title:'Discharge S. Greco today',ev:'Filled in 3 programs and stopped before Submit. Rejecting stops the run: nothing is submitted, draft D-20431 stays unsent and nothing is booked.',srcs:SRC,
  onDone:x=>{bump();status='stopped';addYou('Rejected the discharge with PIN',`Reason, shown to the next reader: ${x.why}. Nothing was submitted; draft D-20431 stays unsent.`);S=build(GATE);paint();placeCur();refresh();toast('Rejected · nothing submitted · your reason is logged')}})}
function doPin(){const pin=$('#runpin');if(!pin)return;
 if(!/^\d{4,6}$/.test(pin.value)){pin.setAttribute('aria-invalid','true');pin.style.boxShadow='0 0 0 2px var(--bad)';$('#runpinerr').textContent='Enter your 4 to 6 digit PIN.';pin.focus();
  pin.oninput=()=>{pin.removeAttribute('aria-invalid');pin.style.boxShadow='';$('#runpinerr').textContent=''};return}
 closeDialog(false);submit()}
function changeDlg(){const alt=cfg.late?'Go back to the first free slot, Tue 16 Dec 10:00':'Use a later wound-check slot';
 openDialog(`<span class="ailbl">${ic('spark',15)}Tell the agent what to change</span><h2>Change something before submitting</h2>
  <p>The agent redoes only the affected steps and comes back to this gate. Nothing is sent in the meantime.</p>
  <div class="run-opts" role="radiogroup" aria-label="What to change">
   <button role="radio" aria-checked="true" data-run-opt="slot"><b>${alt}</b><small>Redo steps 12 to 16 in the scheduler and the record</small></button>
   <button role="radio" aria-checked="false" data-run-opt="self"><b>I will change a field myself</b><small>Take over the screen, edit any field, then hand back</small></button></div>
  <div class="dacts"><button class="btn" data-close>Cancel</button><button class="btn pri" data-run-act="applychange">Continue</button></div>`,'Change something')}
function applyChange(){const o=document.querySelector('[data-run-opt][aria-checked="true"]');const v=o?o.dataset.runOpt:'slot';closeDialog(false);
 if(v==='self'){takeover();return}
 cfg.late=!cfg.late;delete edits.fu;delete edits.breason;bump();
 addYou(cfg.late?'Asked for a later wound-check slot':'Asked for the first free wound-check slot','The agent redoes steps 12 to 16 and comes back to the gate. Nothing was sent.');
 done=11;status='running';S=build(done);paint();placeCur();refresh();loop()}

/* ───────── events ───────── */
document.addEventListener('click',e=>{const t=e.target.closest('[data-run-act],[data-run-speed],[data-run-tl],[data-run-opt]');if(!t||t.disabled)return;
 if(t.dataset.runSpeed){speed=+t.dataset.runSpeed;refresh();return}
 if(t.dataset.runTl!==undefined){replayStep(+t.dataset.runTl);return}
 if(t.dataset.runOpt){t.parentNode.querySelectorAll('[data-run-opt]').forEach(b=>b.setAttribute('aria-checked',String(b===t)));return}
 const a=t.dataset.runAct;
 if(a==='pause'){if(status==='running'){status='paused';refresh()}}
 else if(a==='resume')resume();
 else if(a==='stepmode'){stepMode=!stepMode;refresh()}
 else if(a==='takeover')takeover();
 else if(a==='handback')handback();
 else if(a==='stop')stop();
 else if(a==='restart')restart();
 else if(a==='live'){resumeAfter=resumeAfter&&true;backLive()}
 else if(a==='plantog'){planOpen=!planOpen;refresh()}
 else if(a==='approve'){if(!rvLeft())approveDlg()}
 else if(a==='reject')rejectDlg();
 else if(a==='pin')doPin();
 else if(a==='change')changeDlg();
 else if(a==='applychange')applyChange()});
document.addEventListener('corsia:dis',e=>{if(e.detail==='run-dc'&&cur==='run')refresh()});
document.addEventListener('click',e=>{const b=e.target.closest('[data-run-rv]');if(!b)return;const k=b.dataset.runRv;RV[k]=!RV[k];refresh();setTimeout(()=>document.querySelector(`[data-run-rv="${k}"]`)?.focus(),0)});
document.addEventListener('input',e=>{const t=e.target;if(!t.dataset||!t.dataset.runF||status!=='control')return;const k=t.dataset.runF;edits[k]=t.value;S.f[k]=t.value;changed.add(k)});
document.addEventListener('keydown',e=>{if(e.target.closest&&e.target.closest('[data-run-opt]')&&(e.key==='ArrowDown'||e.key==='ArrowUp')){e.preventDefault();const all=[...e.target.parentNode.querySelectorAll('[data-run-opt]')];const n=all[(all.indexOf(e.target)+(e.key==='ArrowDown'?1:all.length-1))%all.length];n.focus();n.click()}});
}
