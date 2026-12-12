{
/* ───────── AI agents hub: the doctor's AI team ───────── */
Object.assign(I,{
 eye:'<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
 pause:'<path d="M9 6.5v11M15 6.5v11"/>',
 play:'<path d="M8.5 6.2v11.6L18 12z"/>',
 moon:'<path d="M19.5 14.6A7.8 7.8 0 0 1 9.4 4.5a7.8 7.8 0 1 0 10.1 10.1z"/>',
 home:'<path d="M4 11.2 12 4.5l8 6.7M6.5 9.3v10.2h11V9.3"/><path d="M10 19.5v-4.8h4v4.8"/>',
 tag:'<path d="M3.5 12.6V4.5h8.1l8.9 8.9-8 8z"/><circle cx="8" cy="9" r="1.4"/>',
 route:'<circle cx="6" cy="18" r="2"/><circle cx="18" cy="6" r="2"/><path d="M8 18h7.5a3.5 3.5 0 0 0 0-7h-7a3.5 3.5 0 0 1 0-7H16"/>',
 lock:'<rect x="5" y="10.5" width="14" height="10" rx="2.6"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
 trace:'<circle cx="6.5" cy="5.5" r="2"/><circle cx="17.5" cy="12" r="2"/><circle cx="6.5" cy="18.5" r="2"/><path d="m8.3 6.6 7.4 4.3M15.7 13.1l-7.4 4.3"/>',
 arrowr:'<path d="M4.5 12h15M14 6.5l5.5 5.5-5.5 5.5"/>',
 clock:'<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
 ladder:'<path d="M5 19.5h4v-4h4v-4h4v-4h3"/>',
 search2:'<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5M8.5 11h5"/>'
});

const hm=m=>m<60?`${m} min`:`${Math.floor(m/60)} h${m%60?` ${m%60} min`:''}`;
const nf=n=>n.toLocaleString('en-GB');
const hsh=s=>{let h=2166136261;for(const ch of s)h=Math.imul(h^ch.charCodeAt(0),16777619);const x=(h>>>0).toString(16).padStart(8,'0');return 'sha256 '+x.slice(0,4)+'…'+x.slice(4)};
const sysName=m=>(SYSTEMS.find(s=>s.m===m)||{name:m}).name;
const reduce=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;

/* ───────── the team ───────── */
const AG=[
 {id:'sepsis',n:'Sepsis sentinel',icon:'pulse',c:'var(--s5)',m:'Watches vital signs and results on your 8 patients for early signs of sepsis.',st:'run',lvl:'Suggest',sys:['MON','LAB','EHR'],last:['09:40','Bed 7 lactate 2.3, falling. No new alert'],cnt:288,unit:'checks today',sp:[12,14,31,26,18,16,15,17,22,24],rule:'NEWS2 computed by rules for 8 beds: none at 7 or more',v:14},
 {id:'results',n:'Results reader',icon:'flask',c:'var(--s3)',m:'Reads every new result and explains what changed against each patient’s own baseline.',st:'run',lvl:'Suggest',sys:['LAB','EHR'],last:['09:41','12 new results read. 2 need you'],cnt:46,unit:'results today',sp:[1,0,2,3,2,1,9,14,8,6],rule:'Lab flags and delta checks computed by rules',v:9},
 {id:'night',n:'Night watch',icon:'moon',c:'var(--s7)',m:'Overnight watch for the patients you flag at handover, with your own limits.',st:'idle',next:'20:00',lvl:'Observe',sys:['MON','EHR','MSG'],last:['08:00','Night ended. 2 pages sent, summary added to handover'],cnt:3,unit:'pages overnight',sp:[4,6,9,8,5,4,3,2,1,0],rule:'Your handover limits for beds 7 and 2: 2 crossed overnight',v:6},
 {id:'discharge',n:'Discharge planner',icon:'home',c:'var(--s1)',m:'Prepares discharge letters, prescriptions and bed release for patients going home.',st:'run',lvl:'Draft',sys:['EHR','RX','BED'],last:['09:15','Drafted S. Greco’s letter with 8 sources'],cnt:2,unit:'letters today',sp:[0,0,0,0,0,0,0,1,2,1],rule:'Medically-ready criteria computed by rules',v:11},
 {id:'med',n:'Medicine safety',icon:'pill',c:'var(--s2)',m:'Checks every order for allergies, interactions and kidney doses before pharmacy sees it.',st:'run',lvl:'Suggest',sys:['RX','LAB','EHR'],last:['09:40','Stopped a duplicate paracetamol order, Bed 7'],cnt:61,unit:'orders checked',sp:[3,2,6,9,4,2,3,8,12,11],rule:'Allergy, interaction and kidney-dose tables: 1 match',v:21},
 {id:'imaging',n:'Imaging follow-up',icon:'image',c:'var(--s7)',m:'Keeps a list of imaging findings that need follow-up, so none are lost after discharge.',st:'run',lvl:'Suggest',sys:['IMG','EHR'],last:['08:58','Bed 3 chest X-ray: no new follow-up needed'],cnt:7,unit:'reports read',sp:[0,0,1,0,0,0,1,2,2,1],rule:'Follow-up phrases matched in reports: none new today',v:5},
 {id:'scribe',n:'Ambient scribe',icon:'mic',c:'var(--s1)',m:'Writes the ward-round note from the conversation, only with the patient’s consent.',st:'run',lvl:'Draft',sys:['DIC','EHR'],last:['09:20','Bed 4 note drafted. 1 dose to confirm'],cnt:4,unit:'notes today',sp:[0,0,0,0,0,0,0,0,2,2],rule:'Doses in the note checked against the medicine list',v:8},
 {id:'coding',n:'Coding',icon:'tag',c:'var(--agent-grey)',m:'Suggests diagnosis codes for discharge summaries. Coders confirm them.',st:'idle',next:'14:00',lvl:'Suggest',sys:['EHR'],last:['09:16','3 codes suggested for Bed 15'],cnt:3,unit:'codes today',sp:[0,0,0,0,0,0,0,0,1,2],rule:'Code rules (ICD-10) checked: 3 valid',v:4},
 {id:'bedflow',n:'Bed flow',icon:'bed',c:'var(--s3)',m:'Predicts tomorrow’s discharges and what is holding each one up.',st:'run',lvl:'Suggest',sys:['BED','EHR'],last:['09:30','2 likely discharges tomorrow: beds 3 and 8'],cnt:12,unit:'beds reviewed',sp:[0,0,0,0,0,0,1,4,4,3],rule:'Discharge criteria computed by rules for 11 beds',v:7},
 {id:'trial',n:'Trial matcher',icon:'search2',c:'var(--s5)',m:'Screens your patients against the hospital’s open trials. Not shown to staff yet.',st:'shadow',lvl:'Observe',sys:['EHR','LAB'],last:['07:00','1 possible match logged for validation, not shown'],cnt:9,unit:'screened today',sp:[0,0,0,0,0,0,0,9,0,0],rule:'Inclusion criteria checked by rules for 3 trials',v:3},
 {id:'handover',n:'Handover writer',icon:'handover',c:'var(--s2)',m:'Drafts the evening handover from the day’s notes, results and open tasks.',st:'idle',next:'19:30',lvl:'Draft',sys:['EHR','MSG'],last:['08:02','Night handover signed by Dr. R. Monti'],cnt:1,unit:'handover today',sp:[0,0,0,0,0,0,0,0,1,0],rule:'Open tasks and pending results collected by rules',v:6}
];
const agent=id=>AG.find(a=>a.id===id);

/* ───────── the human gate ───────── */
const INBOX=[
 {id:'deesc',agent:'sepsis',pt:'Bed 7 · Maria Rossi',at:'09:12',title:'Switch meropenem to ceftriaxone',risk:'med',conf:.81,mins:6,
  diff:['Meropenem 500 mg IV every 12 h','Ceftriaxone 2 g IV every 24 h'],
  ev:'The emergency department blood culture (10 Dec 08:15) grew <b>E. coli</b>, not ESBL, sensitive to ceftriaxone (MIC ≤1) <span class="cite">1</span>. Her penicillin allergy is a rash, not anaphylaxis, and the hospital guideline allows ceftriaxone <span class="cite">2</span>. Ceftriaxone needs no kidney dose change at eGFR 21 <span class="cite">3</span>. The 03:20 set shows no growth at 6 h <span class="cite">4</span>.',
  gate:['You sign','Pharmacy verifies · Dr. S. Colombo','First dose at 16:00 replaces meropenem'],ok:'Sign and send to pharmacy',
  draft:'Stop meropenem 500 mg IV every 12 h after the 04:10 dose. Start ceftriaxone 2 g IV every 24 h from 16:00. Review at 10:00 tomorrow with the 03:20 culture set.'},
 {id:'note4',agent:'scribe',pt:'Bed 4 · Paolo Ricci',at:'09:20',title:'Ward-round note ready to sign',risk:'med',conf:.74,mins:9,confirm:true,
  ev:'Written from the 09:05 ward-round conversation; the patient gave consent to recording <span class="cite">1</span>. pCO₂ 6.1 kPa, down from 7.4 <span class="cite">2</span>. Inhaler switch agreed with the patient <span class="cite">3</span>.',
  gate:['You confirm the dose and sign','Saved to the record as signed by you'],ok:'Sign note',
  draft:'S: Breathing easier, sleeping better. O: pCO₂ 6.1 kPa (7.4 two days ago). A: COPD exacerbation improving. P: Switch to tiotropium; stop ibuprofen pending kidney review.'},
 {id:'ibu',agent:'med',pt:'Bed 4 · Paolo Ricci',at:'09:22',title:'Stop ibuprofen',risk:'low',conf:.95,mins:4,
  diff:['Ibuprofen 400 mg oral every 8 h','Stopped · paracetamol 1 g every 6 h as needed continues'],
  ev:'Creatinine 1.5 mg/dL, 1.5 × his baseline of 1.0: KDIGO stage 1, computed by rules <span class="cite">1</span>. NSAIDs are on the hospital stop list for kidney injury <span class="cite">2</span>. Paracetamol is already prescribed for pain <span class="cite">3</span>.',
  gate:['You approve','Pharmacy is told the order stopped'],ok:'Approve',
  draft:'Stop ibuprofen 400 mg every 8 h. Reason: acute kidney injury, KDIGO stage 1. Continue paracetamol 1 g every 6 h as needed.'},
 {id:'dc15',agent:'discharge',pt:'Bed 15 · S. Greco',at:'09:15',title:'Discharge letter and prescriptions',risk:'low',conf:.9,mins:22,
  pack:['Letter with 8 sources and a plain-language summary','3 prescriptions checked against the admission list','Bed 15 released for cleaning when you sign'],
  ev:'Cellulitis improving: CRP 142 → 38 mg/L over 4 days <span class="cite">1</span>, no fever for 48 h <span class="cite">2</span>. Oral cefalexin 500 mg 4 times daily to finish the course on 14 Dec <span class="cite">3</span>. Wound check at the clinic on 16 Dec is held for you <span class="cite">4</span>.',
  gate:['You sign the letter and prescriptions','Bed management frees Bed 15 for the ER patient waiting'],ok:'Approve',
  draft:'Dear colleague, S. Greco, 47, was admitted with cellulitis of the left leg and treated with IV antibiotics. CRP fell from 142 to 38 mg/L. She goes home on oral cefalexin 500 mg 4 times daily until 14 Dec. Ibuprofen was stopped on admission and should not restart.'},
 {id:'k12',agent:'results',pt:'Bed 12 · Giorgio Bianchi · another team',at:'07:34',title:'Repeat potassium at 14:00',risk:'low',conf:.93,mins:3,route:true,
  diff:['Order a repeat potassium at 14:00','Send the trend to the Bed 12 team instead'],
  ev:'Potassium 4.6 → 4.8 → 5.1 → 5.6 mmol/L over 3 days <span class="cite">1</span>. Bed 12 is not in your care, so the agent cannot draft orders for him <span class="cite">2</span>. Their doctor sees the result already; this adds the trend and the 14:00 repeat as a suggestion <span class="cite">3</span>.',
  gate:['You approve','Message goes to the Bed 12 team, logged'],ok:'Send to their team',
  draft:'Bed 12, G. Bianchi: potassium rising 4.6 → 5.6 mmol/L over 3 days. Suggest repeat at 14:00 and an ECG. From Dr. L. Ferri, team A.'}
];
INBOX.forEach(i=>i.st='open');
const RISK={low:['','Low risk'],med:['warn','Medium risk'],high:['bad','High risk']};
const confLbl=c=>c>=.85?'High':c>=.7?'Moderate':'Low';

/* ───────── traces ───────── */
const KIND={perceive:['Perceive','eye','var(--s1)'],rule:['Rule check','gauge','var(--s3)'],reason:['Reason','spark','var(--s7)'],draft:['Draft','doc','var(--s2)'],gate:['Human gate','lock','var(--ok)'],verify:['Verify','check','var(--s1)'],start:['Started','play','var(--accent-ink)']};
const TR={
 sepsis:{run:'Run 0211',pt:'Bed 7 · Maria Rossi',win:'Thu 11 Dec · 02:00–03:45',out:['Closed · signed and verified','ok'],
  steps:[
   {t:'02:00:04',k:'perceive',sys:['MON','LAB','EHR'],h:'Read new vital signs for 8 beds, the latest results and allergies.',in:['MON · HL7 v2 ORU^R01 · Bed 7: RR 24, SpO₂ 91%, HR 116, BP 98/56, 38.9 °C','EHR · FHIR Observation · ACVPU: new confusion, charted 01:00','LAB · HL7 v2 ORU · lactate 1.4 mmol/L, 10 Dec 22:00','EHR · FHIR AllergyIntolerance · penicillin, rash (2019)'],st:['Done','']},
   {t:'02:00:05',k:'rule',sys:['EHR'],h:'<b>NEWS2 13</b> computed by rules. Ward threshold of 7 crossed.',in:['Respiratory rate 24 → 2','SpO₂ 91% on scale 1 → 3','Temperature 38.9 °C → 1','Systolic BP 98 → 2','Heart rate 116 → 2','New confusion → 3','Total 13 · threshold 7 · rule set NEWS2 v2.1'],st:['Crossed','bad'],tag:'Rules, not the model'},
   {t:'02:00:07',k:'reason',sys:['EHR'],h:'Explained why in 3 lines and matched the sepsis pathway: fever, new confusion, falling blood pressure, creatinine 1.1 → 1.6 <span class="cite">1</span> <span class="cite">2</span>.',in:['MedGemma 2 27B · prompt sepsis-sentinel v14 · temperature 0','43 chart items: 14 vital-sign sets, 9 results, 11 notes, 6 medicines, 3 allergies and problems','1.8 s · output check passed: every claim has a source'],st:['1.8 s',''],tag:'MedGemma 2 27B'},
   {t:'02:00:09',k:'draft',sys:['EHR','RX'],h:'Drafted the sepsis order set: blood cultures before antibiotics, lactate, 1,860 mL fluid (30 mL/kg), meropenem 500 mg for the penicillin allergy and eGFR 21.',in:['Dose rule: meropenem, eGFR 10–25 → 500 mg every 12 h (pharmacy table v7)','Fluid rule: 30 mL/kg × 62 kg = 1,860 mL','Allergy rule: penicillin rash → avoid piperacillin-tazobactam'],st:['Draft','']},
   {t:'02:00:10',k:'gate',sys:['MSG'],h:'Paged Dr. L. Ferri (P2) with the summary and waited. Signed at 03:12 with PIN after a bedside review.',in:['Page 02:00:10 · bleep 4402 · acknowledged 02:03','Draft opened 03:04 · nothing changed','Signed 03:12 · PIN · 4 orders'],st:['Signed 03:12','ok']},
   {t:'03:30:00',k:'verify',sys:['RX','LAB'],h:'Pharmacy verified meropenem. Lactate 4.1 at 03:41 went to the critical-call rule and was phoned to you at 03:43.',in:['RX · FHIR MedicationRequest · verified 03:30','LAB · critical rule lactate ≥ 4.0 → phone call · 03:43','Run closed 03:45 · handed to Results reader'],st:['Verified','ok']}
  ],foot:{model:'MedGemma 2 27B · hospital servers',prompt:'sepsis-sentinel v14',rules:'NEWS2 v2.1 · pharmacy dose table v7',hash:'sha256 7f3a…e21b',access:'As Dr. L. Ferri · team A, beds 1–8',appr:'Dr. L. Ferri · 03:12 · PIN'}},
 med:{run:'Run 0917',pt:'Bed 4 · Paolo Ricci',win:'Thu 11 Dec · 09:21–09:22',item:'ibu',
  steps:[
   {t:'09:21:40',k:'perceive',sys:['LAB','RX'],h:'Read the new creatinine and Bed 4’s active medicines.',in:['LAB · creatinine 1.5 mg/dL · 07:30 · baseline 1.0 (October)','RX · active: ibuprofen 400 mg every 8 h, paracetamol 1 g as needed, salbutamol inhaler'],st:['Done','']},
   {t:'09:21:41',k:'rule',sys:['LAB'],h:'Creatinine 1.5 × baseline: <b>KDIGO stage 1</b>. NSAID with kidney injury matches the stop list.',in:['KDIGO rule: 1.5–1.9 × baseline → stage 1','Stop list v3: NSAIDs in acute kidney injury'],st:['Matched','warn'],tag:'Rules, not the model'},
   {t:'09:21:42',k:'reason',sys:['EHR'],h:'Checked pain cover before proposing the stop: paracetamol is already prescribed <span class="cite">3</span>.',in:['MedGemma 2 27B · prompt medicine-safety v21','17 chart items · 0.9 s'],st:['0.9 s',''],tag:'MedGemma 2 27B'},
   {t:'09:21:43',k:'draft',sys:['RX'],h:'Drafted the stop order with the reason attached.',in:['FHIR MedicationRequest · status: draft · intent: order'],st:['Draft','']},
   {t:'09:22:00',k:'gate',sys:['EHR'],h:'Put in your inbox. Nothing changes until you approve.',in:['Waiting for Dr. L. Ferri'],st:['Waiting','wait'],item:'ibu'}
  ]},
 results:{run:'Run 0734',pt:'Bed 12 · Giorgio Bianchi',win:'Thu 11 Dec · 07:30–07:34',item:'k12',
  steps:[
   {t:'07:30:12',k:'perceive',sys:['LAB'],h:'Read potassium 5.6 mmol/L for Bed 12 with the last 3 results.',in:['LAB · HL7 v2 ORU · potassium 5.6 mmol/L · 07:30','Previous: 4.6, 4.8, 5.1 mmol/L'],st:['Done','']},
   {t:'07:30:13',k:'rule',sys:['LAB','ID'],h:'Above 5.5 and rising for 3 results. Access check: <b>not in your care</b>, read-only.',in:['Lab flag rule: potassium > 5.5 → high','Trend rule: 3 rises in a row','Access: Bed 12 belongs to team B · Dr. L. Ferri may read, not order'],st:['Crossed','warn'],tag:'Rules, not the model'},
   {t:'07:30:15',k:'reason',sys:['EHR'],h:'Wrote a 2-line summary with the trend and the planned repeat.',in:['MedGemma 2 27B · prompt results-reader v9 · 11 chart items · 1.1 s'],st:['1.1 s',''],tag:'MedGemma 2 27B'},
   {t:'07:30:16',k:'draft',sys:['MSG'],h:'Drafted a message to the Bed 12 team instead of an order.',in:['Recipient: Internal Medicine 2, team B, doctor on duty'],st:['Draft','']},
   {t:'07:34:00',k:'gate',sys:['EHR'],h:'Put in your inbox. It sends only when you approve.',in:['Waiting for Dr. L. Ferri'],st:['Waiting','wait'],item:'k12'}
  ]},
 discharge:{run:'Run 0902',pt:'Bed 15 · S. Greco',win:'Thu 11 Dec · 09:02–09:15',item:'dc15',
  steps:[
   {t:'09:02:00',k:'perceive',sys:['EHR','RX','LAB','BED'],h:'Read the admission, 4 days of notes, results, medicines and the bed booking.',in:['EHR · 22 notes · RX · 9 medicine orders','LAB · CRP 142, 96, 61, 38 mg/L','BED · ER patient waiting for a medicine bed'],st:['Done','']},
   {t:'09:02:02',k:'rule',sys:['LAB'],h:'Medically-ready criteria met: no fever for 48 h, CRP falling for 3 results.',in:['Ready rule v2: afebrile ≥ 48 h, CRP falling ≥ 3 results, oral route possible'],st:['Met','ok'],tag:'Rules, not the model'},
   {t:'09:02:09',k:'reason',sys:['EHR'],h:'Wrote the letter and a plain-language summary for the patient, with 8 sources.',in:['MedGemma 2 27B · prompt discharge-letter v11 · 64 chart items · 6.2 s'],st:['6.2 s',''],tag:'MedGemma 2 27B'},
   {t:'09:14:50',k:'draft',sys:['EHR','RX','BED'],h:'Drafted the letter, 3 prescriptions and the bed release.',in:['Prescriptions checked against the admission list: no gaps'],st:['Draft','']},
   {t:'09:15:00',k:'gate',sys:['EHR'],h:'Put in your inbox. Nothing is sent until you sign.',in:['Waiting for Dr. L. Ferri'],st:['Waiting','wait'],item:'dc15'}
  ]},
 scribe:{run:'Run 0905',pt:'Bed 4 · Paolo Ricci',win:'Thu 11 Dec · 09:05–09:20',item:'note4',
  steps:[
   {t:'09:05:00',k:'perceive',sys:['DIC'],h:'Listened to the ward round at Bed 4 for 7 minutes. Consent recorded at the start.',in:['Consent: verbal, recorded 09:05 · audio kept 24 h, then deleted'],st:['Done','']},
   {t:'09:12:30',k:'reason',sys:['EHR'],h:'Wrote the note in SOAP form from the conversation and the chart.',in:['MedGemma 2 27B · prompt ambient-scribe v8 · transcript + 19 chart items · 4.1 s'],st:['4.1 s',''],tag:'MedGemma 2 27B'},
   {t:'09:12:35',k:'rule',sys:['RX'],h:'Dose check: “two puffs once a day” fits tiotropium Respimat, not HandiHaler. <b>1 dose to confirm.</b>',in:['Formulary rule: tiotropium Respimat 2.5 µg × 2 puffs once daily; HandiHaler 18 µg × 1 capsule once daily'],st:['Unclear','warn'],tag:'Rules, not the model'},
   {t:'09:20:00',k:'gate',sys:['EHR'],h:'Put in your inbox with the dose question.',in:['Waiting for Dr. L. Ferri'],st:['Waiting','wait'],item:'note4'}
  ]}
};
function genTrace(a){const t0=a.last[0];const steps=[];let s=1;const ts=()=>`${t0}:${String(s++).padStart(2,'0')}`;
 if(a.mine)steps.push({t:a.started+':00',k:'start',sys:['ID'],h:`Started by Dr. L. Ferri from the request “${esc(a.q)}”. Permissions checked against her access.`,in:['Access: team A, beds 1–8 · read-only for beds 9–12','Autonomy: '+a.lvl],st:['Started','']});
 steps.push({t:ts(),k:'perceive',sys:a.sys,h:'Read '+a.sys.map(m=>sysName(m).toLowerCase()).join(', ')+'.',in:a.sys.map(m=>`${m} · ${(SYSTEMS.find(x=>x.m===m)||{}).std||''}`),st:['Done','']});
 steps.push({t:ts(),k:'rule',sys:a.sys.slice(0,1),h:esc(a.rule),in:a.rules?a.rules.map(r=>r.replace(/<[^>]+>/g,'').replace(/&lt;/g,'<').replace(/&gt;/g,'>')):['Rule set versioned and logged'],st:[a.mine?'Nothing crossed':'Checked',''],tag:'Rules, not the model'});
 if(a.lvl!=='Observe')steps.push({t:ts(),k:'reason',sys:['EHR'],h:'Summarised what changed, with sources.',in:[`MedGemma 2 27B · prompt ${a.id.replace(/^u\d+$/,'custom')}-v${a.v||1}`],st:['0.8 s',''],tag:'MedGemma 2 27B'});
 steps.push({t:ts(),k:a.st==='shadow'?'verify':'draft',sys:a.mine?['EHR']:a.sys.slice(-1),h:esc(a.last[1])+'.',in:[a.st==='shadow'?'Shadow mode: logged for validation, not shown to staff':'Nothing written to the record'],st:[a.st==='shadow'?'Logged':'Done','']});
 return {run:'Run '+(a.mine?'0001':String(900+a.cnt%97).padStart(4,'0')),pt:a.mine?a.pt||'Your patients':'Your 8 patients',win:'Thu 11 Dec · '+(a.mine?a.started:t0),steps,
  foot:{model:'MedGemma 2 27B · hospital servers',prompt:`${a.mine?'custom':a.id}-v${a.v||1}`,rules:a.mine?'Rules compiled from your request':'Rule set v'+(a.v%4+1)+'.0',hash:hsh(a.id+a.last[1]),access:'As Dr. L. Ferri · team A, beds 1–8',appr:'No approvals in this run'}}}

/* ───────── state ───────── */
let pausedAll=false,pausedAt='',rfilter='all',savedToday=160,readToday=1204,drafted=23,pending=null,tickT=0,tickI=0,newN=0;
const GROUP={scribe:0,discharge:1,handover:1,coding:1,results:2,med:2,sepsis:3,night:3,bedflow:4,imaging:4};
const DAYS=['Fri 5','Sat 6','Sun 7','Mon 8','Tue 9','Wed 10','Today'];
const SAVED=[
 {name:'Ward-round notes',color:'var(--s1)',values:[52,10,8,56,60,58,34]},
 {name:'Letters, handover, coding',color:'var(--s2)',values:[44,12,10,48,52,46,38]},
 {name:'Results and medicines',color:'var(--s3)',values:[38,18,16,40,44,42,40]},
 {name:'Monitoring',color:'var(--s5)',values:[26,16,16,28,30,32,34]},
 {name:'Flow and follow-up',color:'var(--s7)',values:[22,8,8,24,28,27,14]}];
const openItems=()=>INBOX.filter(i=>i.st==='open');
const waitN=id=>INBOX.filter(i=>i.agent===id&&i.st==='open').length;
const stOf=a=>a.paused?'paused':a.st==='shadow'?'shadow':waitN(a.id)?'wait':a.st;
const lowOpen=()=>openItems().filter(i=>i.risk==='low'&&!(i.confirm&&!i.confirmed));

/* stacked bars in minutes (the base stack type reads percentages) */
T.hubstack=(s,w,h)=>{s.band=true;const f=frame(s,w,h);let g=f.g;s._pts=[];const step=(w-f.L-f.R)/f.n,bw=Math.min(step*.54,46);
 s.labels.forEach((l,i)=>{let acc=0;const top=s.series.length-1;
  s.series.forEach((se,j)=>{const v=se.values[i],y0=f.y(acc),y1=f.y(acc+v)+(j<top?1.5:0);
   g+=j===top?`<path d="${barPath(f.x(i)-bw/2,y0,bw,y1,5)}" fill="${se.color}"${s.ghost&&s.ghost(i)?' opacity=".78"':''}/>`:`<rect x="${f.x(i)-bw/2}" y="${y1}" width="${bw}" height="${Math.max(0,y0-y1)}" fill="${se.color}"${s.ghost&&s.ghost(i)?' opacity=".78"':''}/>`;acc+=v});
  g+=`<text class="tick hub-tot" x="${f.x(i)}" y="${f.y(acc)-7}" text-anchor="middle">${hm(acc).replace(' min','m').replace(' h','h')}</text>`;
  s._pts.push({x:f.x(i),y:f.y(acc),html:`<b>${esc(l)}</b> · ${hm(acc)} saved${i===s.labels.length-1?' so far':''}<br>`+s.series.slice().reverse().map(se=>`<span style="color:${se.color}">●</span> ${esc(se.name)} ${se.values[i]} min`).join('<br>')})});
 return g};

/* ───────── pieces ───────── */
const tile=(a,z=19,cls='')=>`<span class="hub-ico ${cls}" style="--c:${a.c}" aria-hidden="true">${ic(a.icon,z)}</span>`;
const lvlChip=l=>`<span class="chip hub-lvl" title="Autonomy level"><span class="hub-steps3" data-l="${['Observe','Suggest','Draft'].indexOf(l)+1}" aria-hidden="true"><i></i><i></i><i></i></span>${l}</span>`;
function stChip(a){const s=stOf(a),n=waitN(a.id);
 return s==='paused'?`<span class="chip hub-st-paused">${ic('pause',12)}Paused</span>`
  :s==='shadow'?`<span class="chip warn"><span class="d"></span>Shadow mode</span>`
  :s==='wait'?`<span class="chip hub-st-wait"><span class="d"></span>Waiting for you${n>1?' · '+n:''}</span>`
  :s==='run'?`<span class="chip ok"><span class="d hub-beat"></span>Running</span>`
  :`<span class="chip">${ic('clock',12)}Idle${a.next?' · next '+a.next:''}</span>`}
const subLine=()=>{const open=openItems().length;
 return pausedAll?`<b>All ${AG.length} agents paused</b> by you at ${pausedAt} · ${open} item${open===1?'':'s'} still waiting for you · saved you <b>${hm(savedToday)}</b> today`
  :`<b>${AG.filter(a=>!a.paused).length} agents</b> working for you on Internal Medicine 2 · <b>${open} waiting</b> for you · saved you <b>${hm(savedToday)}</b> today`};
const statsHtml=()=>[[nf(readToday),'chart items read'],[drafted,'drafts prepared'],[openItems().length,'waiting for you'],['0','acted without you']].map(([v,l],i)=>`<div class="hub-stat${i===3?' zero':''}"><b>${v}</b><small>${l}</small></div>`).join('');

function itemHtml(it){const a=agent(it.agent);const ro=role!=='doctor';
 if(it.st!=='open'){const ok=it.st!=='rej';
  return `<article class="hub-item hub-closed ${it.st}" data-hub-item="${it.id}" tabindex="-1" aria-label="${esc(it.title)}, ${ok?'approved':'rejected'}">
   <span class="hub-res" aria-hidden="true">${ic(ok?'check':'x',16)}</span>
   <div class="hub-cm"><b>${esc(it.title)} <span>· ${esc(it.pt.split(' · ').slice(0,1)[0])}</span></b><small>${it.done}</small></div>
   ${it.st==='pharm'?`<span class="chip warn"><span class="d hub-beat"></span>Waiting for pharmacy</span>`:it.st==='rej'?`<span class="chip">Rejected</span>`:`<span class="chip ok"><span class="d"></span>Logged</span>`}
   <button class="btn hub-sm" data-hub-trace="${a.id}" aria-label="Trace for ${esc(it.title)}">${ic('trace',14)}Trace</button></article>`}
 const [rc,rl]=RISK[it.risk];const need=it.confirm&&!it.confirmed;
 return `<article class="hub-item" data-hub-item="${it.id}" aria-labelledby="hubIt-${it.id}">
  ${tile(a,20)}
  <div class="hub-main">
   <div class="hub-meta"><b>${esc(a.n)}</b><span aria-hidden="true">·</span><span>${esc(it.pt)}</span><span aria-hidden="true">·</span><time>${it.at}</time>${it.edited?'<span class="chip hub-ed">Edited by you</span>':''}</div>
   <h4 id="hubIt-${it.id}">${it.route?`<span class="hub-rt">${ic('route',15)}</span>`:''}${esc(it.title)}</h4>
   ${it.diff?`<div class="hub-diff" aria-label="Proposed change"><span class="was"><i aria-hidden="true">−</i><span class="sr">Now: </span>${esc(it.diff[0])}</span><span class="hub-to" aria-hidden="true">${ic('arrowr',16)}</span><span class="now"><i aria-hidden="true">+</i><span class="sr">Proposed: </span>${esc(it.diff[1])}</span></div>`:''}
   ${it.confirm?(need?`<div class="hub-ask">${ic('flag',16)}<span>Tiotropium: you said “two puffs once a day”. That matches <b>Respimat 2.5 micrograms</b> per puff, not HandiHaler 18 micrograms. Confirm the device before signing <span class="cite">4</span>.</span></div>`
     :`<div class="hub-diff"><span class="now"><i aria-hidden="true">+</i>Dose confirmed: ${esc(it.dose)}</span></div>`):''}
   ${it.pack?`<ul class="hub-pack">${it.pack.map(p=>`<li>${ic('check',14)}${esc(p)}</li>`).join('')}</ul>`:''}
   <p class="hub-ev"><span class="hub-evl">Evidence</span>${it.ev}</p>
   <div class="hub-acts">
    <button class="btn pri hub-sm" data-hub-ok="${it.id}" ${ro?'disabled':''}>${ic('check',15)}${need?'Confirm dose and sign':esc(it.ok)}</button>
    <button class="btn hub-sm" data-hub-edit="${it.id}" ${ro?'disabled':''}>Edit</button>
    <button class="btn hub-sm hub-rej" data-hub-rej="${it.id}" aria-haspopup="menu" aria-expanded="false" ${ro?'disabled':''}>Reject</button>
    <button class="btn hub-sm hub-ghost" data-hub-trace="${a.id}">${ic('trace',14)}Trace</button>
   </div>
  </div>
  <aside class="hub-side" aria-label="Risk and confidence">
   <div class="hub-sr"><span class="chip ${rc}">${rc?'<span class="d"></span>':''}${rl}</span></div>
   <div class="hub-conf"><span class="hub-cl"><span>Confidence</span><b>${confLbl(it.conf)} · ${it.conf.toFixed(2)}</b></span><span class="hub-ct" role="meter" aria-valuemin="0" aria-valuemax="1" aria-valuenow="${it.conf}" aria-label="Confidence ${confLbl(it.conf)}, ${it.conf.toFixed(2)}"><span style="width:${it.conf*100}%"></span></span></div>
   <div class="hub-gate"><span class="hub-gl">${ic('lock',13)}After you approve</span><ol>${it.gate.map(g=>`<li>${esc(g)}</li>`).join('')}</ol></div>
  </aside>
 </article>`}
const inboxHtml=()=>{const open=openItems(),closed=INBOX.filter(i=>i.st!=='open');
 return (open.length?open.map(itemHtml).join(''):`<div class="card hub-empty">${ic('check',20)}<span><b>Nothing waiting for you</b><small>Agents put new proposals here. Nothing reaches the record without you.</small></span></div>`)+
  (closed.length?`<div class="hub-closedlist">${closed.map(itemHtml).join('')}</div>`:'')};
const batchBtn=()=>{const n=lowOpen().length;if(!n)return '';return `<button class="btn hub-batch" data-hub-batch ${n&&role==='doctor'?'':'disabled'}>${ic('lock',15)}Sign ${n} low-risk item${n===1?'':'s'} with PIN</button>`};

function agentCard(a){const dis=pausedAll?'disabled title="All agents are paused. Use Resume all."':'';
 return `<article class="card hub-agent${a.paused?' is-paused':''}${a.fresh?' hub-fresh':''}" data-hub-card="${a.id}" aria-labelledby="hubA-${a.id}">
  <div class="hub-ah">${tile(a,19)}<div class="hub-an"><b id="hubA-${a.id}">${esc(a.n)}</b><p>${esc(a.m)}</p></div></div>
  <div class="hub-chips">${stChip(a)}${lvlChip(a.lvl)}<span class="monos hub-monos" title="Reads ${a.sys.map(sysName).join(', ')}">${a.sys.map(m=>smono(m,20)).join('')}</span></div>
  <p class="hub-last"><time>${a.last[0]}</time><span>${esc(a.last[1])}</span></p>
  <div class="hub-af"><span class="hub-cnt"><b>${nf(a.cnt)}</b><small>${esc(a.unit)}</small></span>${sparkSvg(a.sp,a.c,58,24)}
   <span class="hub-btns"><button class="btn hub-sm" data-hub-pause="${a.id}" aria-label="${a.paused?'Resume':'Pause'} ${esc(a.n)}" ${dis}>${a.paused?ic('play',14)+'Resume':ic('pause',14)+'Pause'}</button><button class="btn hub-sm" data-hub-trace="${a.id}" aria-label="Trace for ${esc(a.n)}">${ic('trace',14)}Trace</button></span></div>
 </article>`}
const FILT=[['all','All'],['wait','Waiting for you'],['run','Running'],['idle','Idle'],['paused','Paused']];
const fOk=(a,f)=>f==='all'||stOf(a)===f||(f==='run'&&stOf(a)==='shadow');
const rosterHtml=()=>{const list=AG.filter(a=>fOk(a,rfilter));return list.length?list.map(agentCard).join(''):`<div class="card hub-empty">${ic('bot',20)}<span><b>No agents here</b><small>Try another filter.</small></span></div>`};
const filterHtml=()=>FILT.map(([k,l])=>{const n=AG.filter(a=>fOk(a,k)).length;return `<button role="radio" aria-checked="${rfilter===k}" data-hub-filter="${k}">${l}<span class="hub-fn">${n}</span></button>`}).join('');
const bannerHtml=()=>pausedAll?`<div class="hub-banner" role="status">${ic('pause',20)}<div><b>All agents are paused</b><span>Paused by you at ${pausedAt}. Nothing is being read, checked or drafted. Ward alarms and lab critical calls work as usual, and items already waiting stay in your inbox.</span></div><button class="btn" data-hub-resumeall>${ic('play',15)}Resume all</button></div>`:'';

const LADDER=[['Observe','Reads and logs. Shows nothing to staff.'],['Suggest','Shows alerts and ideas. You decide what happens.'],['Draft','Prepares notes, orders and letters. You sign, then the record system sends them.'],['Act with approval','Carries out an action after you approve it. Not enabled at this hospital.']];
const NEVER=[['Sign anything','A signature is always a person with a PIN or card'],['Prescribe or order','Agents draft orders; they never place them'],['Discharge a patient','They prepare the discharge; you decide it'],['Send to the patient record','Only signed work is saved to the record'],['See patients outside your care','Agents work with your access, never more']];
const guardHtml=()=>`<ol class="hub-ladder" aria-label="Autonomy ladder">${LADDER.map(([n,d],i)=>`<li class="${i===2?'on':i===3?'off':''}"><span class="hub-rung">${i+1}</span><span class="hub-lt"><b>${n}</b><small>${d}</small></span>${i===2?'<span class="chip hub-st-wait">Hospital limit</span>':''}</li>`).join('')}</ol>
 <span class="note">Set by the hospital AI committee on 3 Nov · each agent can be set lower, never higher.</span>
 <div class="hub-never"><span class="hub-nl">Never allowed for any agent</span><ul>${NEVER.map(([n,d])=>`<li><span class="hub-x" aria-hidden="true">${ic('x',12)}</span><span><b>${n}</b><small>${d}</small></span></li>`).join('')}</ul></div>
 <div class="hub-pa"><span class="grow"><b>Pause all agents</b><small>Stops every agent at once. Ward alarms keep working.</small></span><button class="sw hub-sw" role="switch" id="hubPauseAll" aria-checked="${pausedAll}" data-hub-pauseall aria-label="Pause all agents"></button></div>
 <div class="hub-see">${ic('shield',18)}<span><b>Agents see only what you can see.</b> They use your sign-in and your access. If you lose access to a patient, so do they.</span></div>`;

const CAUGHT=[
 ['med','Duplicate paracetamol order stopped','Bed 7 · 1 g already given at 03:30','Today 09:40','ok','Prevented'],
 ['sepsis','NEWS2 13 caught between observation rounds','Bed 7 · paged you 10 s after the monitor values','Today 02:00','ok','Early'],
 ['results','Potassium trend flagged 6 h before the alert threshold','Bed 12 · 4.8 → 5.1 at 01:30, crossed 5.5 at 07:30 · sent to team B','Wed 10','warn','6 h early'],
 ['imaging','Missed follow-up of a 9 mm lung nodule','Bed 8 · CT in October advised a repeat at 3 months · now booked 13 Jan','Tue 9','ok','Booked'],
 ['med','Enoxaparin dose too high for eGFR 21','Bed 7 · reduced to 20 mg by pharmacy','Today 03:25','ok','Corrected']];

/* ───────── view ───────── */
const SUGG=[
 {l:'Watch Bed 7 until 08:00 tomorrow · page me if urine stays under 30 mL/h for 2 hours or lactate goes above 2',q:'Watch Bed 7 until 08:00 tomorrow. Page me if urine stays under 30 mL/h for 2 hours or lactate goes above 2'},
 {l:'Page me if Bed 12 potassium goes above 6',q:'Page me if Bed 12 potassium goes above 6'},
 {l:'Every morning, read new results for my patients and draft the ward-round list',q:'Every morning, read new results for my patients and draft the ward-round list'},
 {l:'Prepare S. Greco’s discharge',q:'Prepare S. Greco’s discharge'}];

V.agents=()=>{
 C.hubSaved={type:'hubstack',labels:DAYS,series:SAVED,min:0,max:240,ticks:[0,60,120,180,240],h:236,unit:'min',L:34,ghost:i=>i===6,
  aria:'Doctor time saved by agents per day over the last 7 days, in minutes, stacked by agent group. Weekdays 182 to 214 minutes, weekends about 60, today 160 so far'};
 const tot=SAVED.reduce((a,s)=>a+s.values.reduce((x,y)=>x+y,0),0);
 return `<section class="hub-hero" aria-labelledby="hubH">
  <div class="hub-top"><span class="hub-orb" aria-hidden="true">${ic('bot',28)}</span>
   <div class="hub-tt"><h2 id="hubH">${role==='doctor'?'Your AI team':'Dr. Ferri’s AI team'}</h2><p id="hubSub">${subLine()}</p></div>
   <div class="hub-stats" id="hubStats" aria-label="Today">${statsHtml()}</div></div>
  <form class="composer hub-composer" id="hubForm" autocomplete="off"><span class="ailbl hub-dl">${ic('spark',16)}Delegate</span>
   <textarea id="hubAsk" rows="1" placeholder="Give an agent a task" aria-label="Delegate a task to an agent"></textarea>
   <button type="button" class="icon-btn ghost" aria-label="Dictate" data-launch="dictation">${ic('mic',17)}</button>
   <button class="btn pri hub-go">${ic('send',16)}<span>Delegate</span></button></form>
  <div class="hub-comp" id="hubComp" aria-live="polite"></div>
  <div class="hub-suggs">${SUGG.map((s,i)=>`<button type="button" class="sugg" data-hub-sugg="${i}">${ic('spark',14)}<span>${esc(s.l)}</span></button>`).join('')}</div>
  <div class="hub-foot"><span class="hub-live" id="hubLive"><span class="hub-dot" aria-hidden="true"></span><span id="hubLiveT">Live · Results reader read 12 new results at 09:41</span></span><span class="hub-fn2">${ic('lock',13)}Agents read and draft with your access. Anything that writes waits for you.</span></div>
 </section>
 <div id="hubBanner">${bannerHtml()}</div>

 <div class="hub-sec"><h3 class="sec" id="hubInboxH" tabindex="-1">Waiting for you<span class="hub-n" id="hubWaitN">${openItems().length}</span></h3><span class="note">The human gate · agents stop here until you decide</span><span id="hubBatchW">${batchBtn()}</span></div>
 ${role==='doctor'?'':`<p class="note" style="margin:0 2px 10px">Previewing as ${esc(ROLES[role].name)}: these items are addressed to Dr. L. Ferri and are read-only for you.</p>`}
 <div class="hub-inbox" id="hubInbox" aria-live="polite">${inboxHtml()}</div>

 <div class="hub-sec"><h3 class="sec">Roster</h3><span class="note" id="hubRN">${AG.length} agents · each one reads only what you can</span><div class="seg sm hub-filter" role="radiogroup" aria-label="Filter agents" id="hubFilter">${filterHtml()}</div></div>
 <div class="hub-roster" id="hubRoster">${rosterHtml()}</div>

 <div class="hub-sec"><h3 class="sec">Guardrails and impact</h3></div>
 <div class="grid hub-gi">
  ${card({id:'hubGuard',icon:'shield',cat:'Guardrails',time:'Hospital policy',body:`<div id="hubGuard">${guardHtml()}</div>`})}
  ${card({id:'hubImpact',cls:'w2',icon:'chart',cat:'Impact',time:'Last 7 days',body:`
   <div class="hub-kpis"><div><div class="big"><b id="hubWeek">${hm(tot)}</b><span>doctor time saved this week</span></div></div>
    <div class="hub-k2"><b>71%</b><small>drafts accepted as written</small></div><div class="hub-k2"><b>22%</b><small>edited before signing</small></div><div class="hub-k2"><b>7%</b><small>rejected and reviewed</small></div></div>
   <div class="legend">${SAVED.map(s=>`<span><i style="background:${s.color}"></i>${esc(s.name)}</span>`).join('')}</div>
   ${chartDiv('hubSaved')}
   <span class="note">Minutes per day. Estimated from how long each task took before agents (time-and-motion study, October) minus your review time. Rejected drafts count as zero.</span>
   <div class="hub-caught"><div class="hub-ch2"><b>Caught this week</b><span class="note">${CAUGHT.length} catches · each confirmed by a clinician</span></div>
   <div class="rows">${CAUGHT.map(([id,t,s,w,c,l])=>{const a=agent(id);return `<div class="row">${tile(a,16,'sm')}<span class="grow">${esc(t)}<small>${esc(s)}</small></span><span class="hub-when">${esc(w)}<small>${esc(a.n)}</small></span><span class="chip ${c}"><span class="d"></span>${l}</span></div>`}).join('')}</div></div>`})}
 </div>
 <p class="sample">Sample agents, patients and figures for a mock-up. Agents shown here only read and draft; every write is signed by a person.</p>`};

/* ───────── refreshers ───────── */
function setBadge(){const b=document.querySelector('[data-go="agents"] .badge');if(!b)return;const n=openItems().length;b.textContent=n;b.setAttribute('aria-label',n+' waiting for you');b.hidden=!n}
function refresh(parts='all'){if(cur!=='agents')return;const all=parts==='all';
 const set=(id,h)=>{const el=document.getElementById(id);if(el)el.innerHTML=h};
 set('hubSub',subLine());set('hubStats',statsHtml());set('hubWaitN',String(openItems().length));set('hubBatchW',batchBtn());
 if(all||parts.includes('inbox'))set('hubInbox',inboxHtml());
 if(all||parts.includes('roster')){set('hubRoster',rosterHtml());set('hubFilter',filterHtml());set('hubRN',`${AG.length} agents · each one reads only what you can`)}
 if(all||parts.includes('guard')){set('hubBanner',bannerHtml());const sw=$('#hubPauseAll');if(sw)sw.setAttribute('aria-checked',pausedAll)}
 setBadge()}
function addSaved(it){const a=agent(it.agent);const g=GROUP[a.id]??0;SAVED[g].values[6]+=it.mins;savedToday+=it.mins;
 const el=document.querySelector('[data-c="hubSaved"]');if(el&&specs.get(el))draw(el);
 const wk=$('#hubWeek');if(wk)wk.textContent=hm(SAVED.reduce((x,s)=>x+s.values.reduce((p,q)=>p+q,0),0))}
function focusNext(){setTimeout(()=>{const b=document.querySelector('#hubInbox .hub-item:not(.hub-closed) [data-hub-ok]');(b||$('#hubInboxH'))?.focus({preventScroll:false})},30)}

function approve(it,how){const t=nowT();
 if(it.id==='deesc'){it.st='pharm';it.done=`Signed by Dr. L. Ferri ${t}${how?' · '+how:''} · sent to pharmacy`;
  setTimeout(()=>{it.st='done';it.done=`Signed by Dr. L. Ferri ${t} · verified by Dr. S. Colombo ${nowT()} · ceftriaxone from 16:00 · logged`;refresh('inbox');if(cur==='agents')toast('Pharmacy verified ceftriaxone for Bed 7 · logged')},3400)}
 else{it.st='done';it.done=it.route?`Sent to the Bed 12 team by Dr. L. Ferri ${t} · logged`:`Signed by Dr. L. Ferri ${t}${how?' · '+how:''} · logged`}
 drafted++;addSaved(it);
 const a=agent(it.agent);if(!a.paused&&!waitN(a.id))a.last=[t,it.route?'Message sent to the Bed 12 team after your approval':`Your approval applied: ${it.title.toLowerCase()}`]}

/* ───────── delegate: compile a plain request into an agent ───────── */
const WORD={one:1,two:2,three:3,four:4,six:6};
const AN=[['potassium|\\bk\\b','potassium','mmol/L'],['creatinine','creatinine','mg/dL'],['lactate','lactate','mmol/L'],['news2?','NEWS2',''],['heart rate|pulse','heart rate','bpm'],['temperature|fever','temperature','°C'],['spo2|oxygen|saturation','SpO₂','%'],['glucose|sugar','glucose','mg/dL'],['crp','CRP','mg/L']];
const PTS={rossi:'7',ricci:'4',conti:'3',bianchi:'12',greco:'15',fontana:'1',gallo:'2',bruno:'6',moretti:'8',marino:'9',barbieri:'10',lombardi:'11'};
function compile(q){const s=q.toLowerCase();let bed=(s.match(/bed\s*(\d{1,2})/)||[])[1];if(!bed)for(const k in PTS)if(s.includes(k)){bed=PTS[k];break}
 const p=bed?ward.find(w=>w.bed===bed):null;const other=p&&!p.mine;const page=/page|bleep|call me|wake me/.test(s);
 const act=other?'message the Bed '+bed+' team':page?'page Dr. Ferri':'notify you in Corsia';
 const rules=[];
 const um=s.match(/urine[^.;]*?(?:under|below|less than|<)\s*(\d+)/);
 if(um){const hm2=s.match(/for\s+(\d+|one|two|three|four|six)\s*(?:h\b|hours?)/);const hh=hm2?(WORD[hm2[1]]||+hm2[1]):2;rules.push(`urine output <b>&lt; ${um[1]} mL/h</b> for ${hh} consecutive hour${hh>1?'s':''} <span class="hub-arr">→</span> ${act}`)}
 AN.forEach(([k,n,u])=>{const m=s.match(new RegExp('(?:'+k+')[^.;]*?(above|over|more than|higher than|greater than|below|under|less than|lower than|>|<)\\s*(\\d+(?:[.,]\\d+)?)'));
  if(m){const up=/above|over|more|higher|greater|>/.test(m[1]);let v=m[2].replace(',','.');if(n==='lactate'||n==='potassium')v=(+v).toFixed(1);rules.push(`${n} <b>${up?'&gt;':'&lt;'} ${v}${u?' '+u:''}</b> <span class="hub-arr">→</span> ${act}`)}});
 const um2=s.match(/until\s+(\d{1,2})[:.](\d{2})/);const tomorrow=/tomorrow|tonight|overnight/.test(s);
 const name=p?`Bed ${bed} watch · ${p.name}`:'Custom agent';
 const base={q,perms:[['Read',1],['Draft',1],['Page you',page?1:0],['Order',0],['Sign',0]],audit:'Every reading, rule check and message is logged with the model, prompt version and an input hash. You can open the trace at any time.',lvl:'Suggest',c:'var(--accent-ink)'};
 if(other){const r=rules.length?rules:[`potassium <b>&gt; 6.0 mmol/L</b> <span class="hub-arr">→</span> ${act}`];
  return {...base,kind:'other',n:name,icon:'eye',pt:`Bed ${bed} · ${p.name}`,goal:`Watch ${p.name} (Bed ${bed}) and pass anything that crosses your limits to his own team.`,
   warn:['Not in your care',`Bed ${bed} belongs to team B. You can read his chart, so the agent can too, but it cannot page you as his doctor or draft anything for him. Findings go to the Bed ${bed} team as a suggestion, signed with your name.`],
   reads:[['LAB','Results as they arrive'],['EHR','Chart, read-only'],['MSG','Who is on duty for team B']],rules:r,ruleNote:bed==='12'?'Latest potassium 5.6 mmol/L at 07:30; repeat due at 14:00.':'',
   model:'Writes a 2-line message with the trend and sources. It does not decide when to send it; the rule does.',
   perms:[['Read',1],['Draft',0],['Message their team',1],['Page you',0],['Order',0],['Sign',0]],until:um2?`${um2[1].padStart(2,'0')}:${um2[2]}${tomorrow?' tomorrow':' today'}`:'20:00 today, when team B hands over',sys:['LAB','EHR','MSG']}}
 if(/discharge|letter|going home/.test(s)){const g=p||{bed:'15',name:'S. Greco'};
  return {...base,kind:'dis',n:`Discharge · ${g.name}`,icon:'home',pt:`Bed ${g.bed} · ${g.name}`,lvl:'Draft',goal:`Prepare ${g.name}’s discharge today: letter, prescriptions, follow-up and bed release.`,
   reads:[['EHR','Notes, problems, plan'],['RX','Medicines on admission and now'],['LAB','Recent results'],['BED','Bed booking and ER queue']],
   rules:[`afebrile ≥ 48 h <b>and</b> CRP falling for 3 results <span class="hub-arr">→</span> mark medically ready`,`discharge medicines ≠ admission list <span class="hub-arr">→</span> flag each difference for you`],
   ruleNote:'Discharge planner already drafted a letter at 09:15 with 8 sources. This agent adds to it instead of starting again.',
   model:'Writes the letter and a plain-language summary for the patient, every claim with a source. It does not decide the discharge.',
   perms:[['Read',1],['Draft',1],['Page you',0],['Release the bed',0],['Order',0],['Sign',0]],until:'Today 14:00, or when you sign the letter',sys:['EHR','RX','LAB','BED']}}
 if(/every (morning|day)|each morning|ward.?round|new results/.test(s)){
  return {...base,kind:'am',n:'Morning ward-round list',icon:'note',pt:'Your 8 patients',goal:'Every day at 06:30, read new results for your 8 patients and draft the ward-round list, sickest first.',
   reads:[['LAB','Results since the last list'],['EHR','Notes, plans and open tasks'],['MON','Overnight vital signs']],
   rules:rules.length?rules:[`creatinine <b>≥ 1.5 × baseline</b> <span class="hub-arr">→</span> mark KDIGO stage, move up the list`,`potassium <b>&gt; 5.5 or &lt; 3.0 mmol/L</b> <span class="hub-arr">→</span> put at the top`,`NEWS2 <b>≥ 5</b> overnight <span class="hub-arr">→</span> put at the top`],
   ruleNote:'The order of the list comes from these rules. The model only writes the one-line summaries.',
   model:'Writes one line per patient about what changed overnight, with sources. Patients outside your care are left out.',
   perms:[['Read',1],['Draft',1],['Notify you',1],['Page you',0],['Order',0],['Sign',0]],until:'Every day at 06:30 · review in 30 days',sys:['LAB','EHR','MON'],idle:'06:30'}}
 if(p||rules.length||/watch|monitor|keep an eye/.test(s)){const g=p||{bed:'',name:'your patients'};
  const r=rules.length?rules:[`NEWS2 <b>≥ 5</b> <span class="hub-arr">→</span> ${act}`];
  const lacNow=bed==='7'&&rules.some(x=>x.startsWith('lactate'));
  return {...base,kind:'watch',n:p?name:'Watch · your patients',icon:'eye',pt:p?`Bed ${bed} · ${p.name}`:'Your 8 patients',
   goal:`Watch ${p?`${p.name} (Bed ${bed})`:'your 8 patients'}${um2?` until ${um2[1].padStart(2,'0')}:${um2[2]}${tomorrow?' tomorrow':''}`:''} and ${page?'page you':'tell you'} the moment a limit you set is crossed.`,
   reads:[['MON','Vital signs every minute'],['EHR','Urine output, charted hourly by nurses'],['LAB','Results as they arrive'],['MSG','Your bleep and the on-call rota']],
   rules:r.concat(page?[`NEWS2 <b>≥ 7</b> <span class="hub-arr">→</span> page the on-call doctor <span class="hub-pol">Ward policy · always on</span>`]:[]),
   ruleNote:lacNow?'Lactate is 2.3 mmol/L now (09:40), already above 2.0. I will page you only for a <b>new</b> result above 2.0; the next lactate is due at 13:40.':'',
   model:'Writes the page text and a 3-line summary with sources. It never decides when to page: only the rules do.',
   until:um2?`${um2[1].padStart(2,'0')}:${um2[2]} ${tomorrow?'tomorrow, Fri 12 Dec':'today'} · then it stops and sends you a summary`:'08:00 tomorrow · then it stops and sends you a summary',sys:['MON','EHR','LAB','MSG']}}
 return {...base,kind:'gen',n:'Custom agent',icon:'bot',pt:'Your patients',goal:q.replace(/\.$/,'')+'.',lvl:'Observe',
  reads:[['EHR','Chart, with your access'],['LAB','Results']],rules:[`no number in your request <span class="hub-arr">→</span> no alerts, a daily summary only`],
  ruleNote:'Add a limit to make a rule, for example “tell me if potassium is above 5.5”.',model:'Summarises what it finds once a day, with sources.',
  perms:[['Read',1],['Draft',1],['Page you',0],['Order',0],['Sign',0]],until:'7 days · then it asks whether to continue',sys:['EHR','LAB']}}

function planHtml(p){const forb=/\b(order|prescribe|sign|give|administer|discharge him|discharge her)\b/.test(p.q.toLowerCase())&&p.kind!=='dis';
 return `<span class="ailbl">${ic('spark',15)}Compiled from your request · checked against your access</span>
 <h2>Here is how I will do it</h2>
 <blockquote class="hub-q">“${esc(p.q)}”</blockquote>
 <div class="hub-ph">${tile({c:p.c,icon:p.icon},22,'lg')}<div class="hub-an"><b>${esc(p.n)}</b><p>${esc(p.goal)}</p></div>${lvlChip(p.lvl)}</div>
 ${p.warn?`<div class="aiwarn"><span class="ailbl">${ic('shield',15)}${esc(p.warn[0])}</span><div>${esc(p.warn[1])}</div></div>`:''}
 ${forb?`<div class="aiwarn"><span class="ailbl">${ic('lock',15)}Agents cannot do that by themselves</span><div>Your request asks for an order or a signature. The agent will prepare a draft and stop at your approval gate.</div></div>`:''}
 <dl class="hub-spec">
  <dt>Reads</dt><dd><div class="hub-reads">${p.reads.map(([m,t])=>`<span class="hub-read">${smono(m,22)}<span><b>${m}</b> ${esc(t)}</span></span>`).join('')}</div></dd>
  <dt>Triggers<small>Computed by rules, not by the model</small></dt><dd><div class="hub-rules">${p.rules.map(r=>`<code class="hub-rule">${r}</code>`).join('')}</div>${p.ruleNote?`<p class="hub-rnote">${ic('gauge',14)}<span>${p.ruleNote}</span></p>`:''}</dd>
  <dt>The model</dt><dd>${esc(p.model)}<span class="hub-mm">MedGemma 2 27B · on the hospital’s servers</span></dd>
  <dt>May do</dt><dd><div class="hub-perms">${p.perms.map(([n,y])=>`<span class="hub-perm ${y?'y':'n'}">${ic(y?'check':'x',13)}${esc(n)}<span class="sr">${y?' allowed':' not allowed'}</span></span>`).join('')}</div></dd>
  <dt>Runs until</dt><dd>${esc(p.until)}</dd>
  <dt>Audit</dt><dd>${esc(p.audit)}</dd>
 </dl>
 <div class="dacts"><button class="btn" data-hub-editplan>Edit</button><button class="btn pri" data-hub-start>${ic('play',15)}Start agent</button></div>`}

let compT=0;
function delegate(q){q=q.trim();if(!q)return;if(role!=='doctor'){toast('Delegating is for the doctor in this preview');return}
 pending=compile(q);const comp=$('#hubComp');const steps=['Reading your request','Turning limits into rules','Checking your access','Choosing systems and permissions'];
 const done=()=>{if(comp)comp.innerHTML='';const d=openDialog(planHtml(pending),'Here is how I will do it');d.classList.add('hub-wide');d.querySelector('[data-hub-start]')?.focus({preventScroll:true});d.scrollTop=0};
 if(reduce()||!comp){done();return}
 clearTimeout(compT);let i=0;const stepF=()=>{comp.innerHTML=`<div class="hub-cp">${steps.map((s,j)=>`<span class="${j<i?'ok':j===i?'on':''}">${j<i?ic('check',13):'<i></i>'}${s}</span>`).join('')}</div>`;
  if(i++<steps.length)compT=setTimeout(stepF,240);else compT=setTimeout(done,160)};stepF()}

function startAgent(){const p=pending;if(!p)return;const t=nowT();const id='u'+(++newN);
 const a={id,n:p.n,icon:p.icon,c:'var(--accent-ink)',m:p.goal,st:p.idle?'idle':'run',next:p.idle,lvl:p.lvl,sys:p.sys,mine:true,fresh:true,started:t,q:p.q,pt:p.pt,rules:p.rules,
  last:[t,p.idle?'Scheduled by you. First list at 06:30 tomorrow':p.kind==='other'?'Started by you. Watching, findings go to team B':'Started by you. First check done: no limit crossed'],
  cnt:p.idle?0:1,unit:p.idle?'lists so far':'checks today',sp:[0,0,0,0,0,0,0,0,0,p.idle?0:1],rule:p.rules.length+' rule'+(p.rules.length>1?'s':'')+' from your request checked: none crossed',v:1};
 if(pausedAll){a.paused=true;a.wasPaused=false}
 AG.unshift(a);AG.forEach(x=>{if(x!==a)x.fresh=false});pending=null;closeDialog(false);
 const ta=$('#hubAsk');if(ta){ta.value='';ta.style.height='auto';$('#hubForm').classList.remove('multi')}
 rfilter='all';refresh('roster');setTimeout(()=>{a.fresh=false},2600);
 toast(pausedAll?`${a.n} created · it starts when you resume all agents`:`${a.n} started · runs until ${p.until.split(' · ')[0]} · logged`);
 setTimeout(()=>{const c=document.querySelector(`[data-hub-card="${id}"]`);if(c){c.scrollIntoView({block:'center',behavior:reduce()?'auto':'smooth'});c.querySelector('[data-hub-trace]')?.focus({preventScroll:true})}},60)}

/* ───────── dialogs ───────── */
function traceHtml(id){const a=agent(id);const tr=TR[id]||genTrace(a);const f=tr.foot||{model:'MedGemma 2 27B · hospital servers',prompt:`${id}-v${a.v||1}`,rules:'Versioned rule set · logged with each run',hash:hsh(id+tr.run),access:'As Dr. L. Ferri · team A, beds 1–8'};
 const it=tr.item?INBOX.find(x=>x.id===tr.item):null;
 const out=tr.out||(it?(it.st==='open'?['Waiting for you','wait']:it.st==='rej'?['Rejected by you','']:['Approved by you','ok']):a.paused?['Paused','']:['Completed','ok']);
 const appr=it&&it.st!=='open'?it.done.split(' · ').slice(0,1)[0]:f.appr||(it?'Waiting for Dr. L. Ferri':'No approvals in this run');
 const nRule=tr.steps.filter(s=>s.k==='rule').length,nModel=tr.steps.filter(s=>s.k==='reason').length,nGate=tr.steps.filter(s=>s.k==='gate').length;
 const stc=c=>c==='wait'?'hub-st-wait':c;
 return `<div class="hub-th">${tile(a,22,'lg')}<div class="hub-an"><span class="ailbl">${ic('trace',14)}Trace · ${esc(tr.run)}</span><h2>${esc(a.n)}</h2><p>${esc(tr.pt)} · ${esc(tr.win)}</p></div><span class="chip ${stc(out[1])}">${out[1]?'<span class="d"></span>':''}${esc(out[0])}</span></div>
 <div class="hub-tsum"><span><b>${tr.steps.length}</b> steps</span><span><b>${nRule}</b> rule check${nRule===1?'':'s'}</span><span><b>${nModel}</b> model call${nModel===1?'':'s'}</span><span><b>${nGate}</b> human gate${nGate===1?'':'s'}</span><span class="hub-legend">${['perceive','rule','reason','draft','gate'].map(k=>`<span><i style="background:${KIND[k][2]}"></i>${KIND[k][0]}</span>`).join('')}</span></div>
 <ol class="hub-steps">${tr.steps.map(s=>{const [kn,ki,kc]=KIND[s.k];let st=s.st;
  if(s.item){const x=INBOX.find(y=>y.id===s.item);if(x&&x.st!=='open')st=x.st==='rej'?['Rejected','']:x.st==='pharm'?['Signed · pharmacy','wait']:['Approved','ok']}
  return `<li class="hub-step"><time>${esc(s.t)}</time><span class="hub-node" style="--c:${kc}" aria-hidden="true">${ic(ki,14)}</span>
  <div class="hub-sb"><div class="hub-sh"><b>${kn}</b><span class="monos">${s.sys.map(m=>smono(m,18)).join('')}</span>${s.tag?`<span class="hub-tag ${s.k}">${esc(s.tag)}</span>`:''}<span class="chip ${stc(st[1])}">${st[1]?'<span class="d"></span>':''}${esc(st[0])}</span></div>
   <p>${s.h}</p>
   <details class="hub-in"><summary>${ic('chev',13)}Inputs · ${s.in.length}</summary><ul>${s.in.map(x=>`<li>${esc(x)}</li>`).join('')}</ul></details></div></li>`}).join('')}</ol>
 <dl class="hub-tf"><dt>Model</dt><dd>${esc(f.model)}</dd><dt>Prompt</dt><dd>${esc(f.prompt)}</dd><dt>Rules</dt><dd>${esc(f.rules)}</dd><dt>Input hash</dt><dd class="hub-mono">${esc(f.hash)}</dd><dt>Access</dt><dd>${esc(f.access)}</dd><dt>Approved by</dt><dd>${esc(appr)}</dd></dl>
 <div class="dacts"><button class="btn" data-launch="the full audit log for ${esc(a.n)}, ${esc(tr.run)}">${ic('ext',15)}Full audit log</button><button class="btn pri" data-close>Close</button></div>`}
function openTrace(id){const d=openDialog(traceHtml(id),'Trace for '+agent(id).n);d.classList.add('hub-wide');d.querySelector('[data-close]')?.focus({preventScroll:true});d.scrollTop=0}

function batchDialog(){const items=lowOpen();if(!items.length)return;
 openDialog(`<span class="ailbl">${ic('lock',15)}Human approval gate</span><h2>Sign ${items.length} low-risk item${items.length===1?'':'s'}</h2>
 <p>Each one passed its rule checks and has a confidence of 0.90 or more. Signing applies exactly what is shown here, nothing else.</p>
 ${items.map(it=>{const a=agent(it.agent);return `<div class="orderline">${tile(a,15,'sm')}<span><b>${esc(it.title)}</b> · ${esc(it.pt)}<br><span class="note">${esc(a.n)} · ${RISK[it.risk][1]} · confidence ${it.conf.toFixed(2)}</span></span></div>`}).join('')}
 <label class="field">Sign with your PIN<input type="password" inputmode="numeric" autocomplete="off" placeholder="4–6 digits" id="hubPin" maxlength="6" aria-describedby="hubPinErr"></label><span id="hubPinErr" role="alert" class="hub-err"></span>
 <div class="dacts"><button class="btn" data-close>Cancel</button><button class="btn pri" data-hub-batchsign>Sign ${items.length} item${items.length===1?'':'s'}</button></div>`,'Sign low-risk items with PIN');
 $('#hubPin').addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();batchSign()}})}
function batchSign(){const pin=$('#hubPin');if(!pin)return;
 if(!/^\d{4,6}$/.test(pin.value)){pin.setAttribute('aria-invalid','true');pin.style.boxShadow='0 0 0 2px var(--bad)';$('#hubPinErr').textContent='Enter your 4 to 6 digit PIN.';pin.focus();pin.oninput=()=>{pin.removeAttribute('aria-invalid');pin.style.boxShadow='';$('#hubPinErr').textContent=''};return}
 const items=lowOpen();items.forEach(it=>approve(it,'PIN'));closeDialog(false);refresh('inbox roster');toast(`${items.length} item${items.length===1?'':'s'} signed with your PIN · logged`);focusNext()}

let editId=null,devSel=null;
function editDialog(id){const it=INBOX.find(x=>x.id===id);editId=id;devSel=it.dose||null;
 const body=it.confirm?`<p>The note is complete except for one dose. Choose the device the patient will use.</p>
  <div class="seg hub-devs" role="radiogroup" aria-label="Tiotropium device">${[['Respimat 2.5 micrograms, 2 puffs once daily','Respimat · 2 puffs'],['HandiHaler 18 micrograms, 1 capsule once daily','HandiHaler · 1 capsule']].map(([v,l])=>`<button type="button" role="radio" aria-checked="${devSel===v}" data-hub-dev="${esc(v)}">${l}</button>`).join('')}</div>
  <span class="note" id="hubDevN" aria-live="polite">${devSel?'Selected: '+esc(devSel):'The conversation matches Respimat.'}</span>
  <div class="orderline"><b style="width:18px">S</b><span>Breathing easier, sleeping better <span class="cite">1</span></span></div>
  <div class="orderline"><b style="width:18px">O</b><span>pCO₂ 6.1 kPa, down from 7.4 <span class="cite">2</span></span></div>
  <div class="orderline"><b style="width:18px">P</b><span>Switch to tiotropium, <b id="hubDevP">${devSel?esc(devSel):'device to confirm'}</b>. Stop ibuprofen pending kidney review <span class="cite">3</span></span></div>`
  :`<p>Change the wording before you approve. The agent keeps your version and logs the difference.</p>
  <label class="field">Draft<textarea id="hubEditTa" class="hub-ta" rows="5">${esc(it.draftEd||it.draft)}</textarea></label>`;
 const d=openDialog(`<span class="ailbl">${ic('spark',15)}${esc(agent(it.agent).n)} · ${esc(it.pt)}</span><h2>Edit: ${esc(it.title)}</h2>${body}
  <div class="dacts"><button class="btn" data-close>Cancel</button><button class="btn pri" data-hub-saveedit>${it.confirm?'Confirm dose':'Save changes'}</button></div>`,'Edit '+it.title);
 const ta=d.querySelector('textarea');if(ta){ta.focus();ta.setSelectionRange(ta.value.length,ta.value.length)}}
function saveEdit(){const it=INBOX.find(x=>x.id===editId);if(!it)return;
 if(it.confirm){if(!devSel){const n=$('#hubDevN');if(n){n.textContent='Choose a device to confirm the dose.';n.style.color='var(--bad-ink)'}return}
  it.dose=devSel;it.confirmed=true;it.risk='low';it.conf=.93;it.edited=true;closeDialog(false);refresh('inbox');toast('Dose confirmed · the note is ready to sign');}
 else{const v=$('#hubEditTa').value.trim();if(v&&v!==(it.draftEd||it.draft)){it.draftEd=v;it.edited=true}closeDialog(false);refresh('inbox');toast(it.edited?'Your edit is saved · the difference is logged':'No changes')}
 setTimeout(()=>document.querySelector(`[data-hub-ok="${it.id}"]`)?.focus(),30)}

/* ───────── pause ───────── */
function setPauseAll(on){pausedAll=on;if(on){pausedAt=nowT();AG.forEach(a=>{a.wasPaused=!!a.paused;a.paused=true})}else AG.forEach(a=>{a.paused=!!a.wasPaused});
 refresh('roster guard');toast(on?`All ${AG.length} agents paused · logged`:'Agents resumed · each one catches up on what it missed');setLive()}

/* ───────── live line ───────── */
const TICKS=[['sepsis','Checked vital signs on 8 beds. NEWS2 unchanged, no alert'],['results','Read 2 new results: Bed 3 CRP 64, Bed 6 glucose 168'],['med','Checked 2 new orders: no allergy or kidney-dose issues'],['bedflow','Updated tomorrow’s discharge forecast: beds 3 and 8'],['sepsis','Bed 7 urine 30 mL this hour, logged against your limit'],['imaging','Checked 1 new report: no follow-up needed'],['trial','Screened 1 admission against 3 trials, logged in shadow mode']];
function setLive(txt){const el=$('#hubLiveT'),w=$('#hubLive');if(!el)return;w.classList.toggle('off',pausedAll);el.innerHTML=pausedAll?'All agents paused · ward alarms still on':txt||el.innerHTML}
function tick(){const live=[...AG.filter(a=>a.mine&&!a.paused&&a.st==='run').map(a=>[a.id,a.kind==='other'?'Read 1 new result: no limit crossed':'Checked again: no limit crossed']),...TICKS];
 for(let k=0;k<live.length;k++){const [id,txt]=live[(tickI++)%live.length];const a=agent(id);if(!a||a.paused||a.st==='idle')continue;
  a.last=['09:41',txt];a.cnt++;readToday+=3+(tickI%5);
  const c=document.querySelector(`[data-hub-card="${id}"]`);if(c){c.querySelector('.hub-last span').textContent=txt;c.querySelector('.hub-last time').textContent='09:41';c.querySelector('.hub-cnt b').textContent=nf(a.cnt);c.classList.remove('hub-flash');void c.offsetWidth;c.classList.add('hub-flash')}
  const st=$('#hubStats');if(st)st.innerHTML=statsHtml();
  setLive(`Live · <b>${esc(a.n)}</b> · ${esc(txt)}`);return}}

HOOKS.agents=()=>{setBadge();setLive();clearInterval(tickT);
 tickT=setInterval(()=>{if(cur!=='agents'){clearInterval(tickT);return}if(!pausedAll&&!document.hidden)tick()},4200);
 const f=$('#hubForm'),ta=$('#hubAsk');if(!f)return;
 ta.addEventListener('input',()=>{ta.style.height='auto';ta.style.height=Math.min(132,ta.scrollHeight)+'px';f.classList.toggle('multi',ta.scrollHeight>40)});
 ta.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();f.requestSubmit()}});
 f.addEventListener('submit',e=>{e.preventDefault();delegate(ta.value)});
 setTimeout(()=>{AG.forEach(a=>a.fresh=false)},2600)};

/* ───────── events ───────── */
document.addEventListener('click',e=>{const t=e.target.closest('button');if(!t)return;const d=t.dataset;
 if(d.hubSugg!==undefined){const s=SUGG[+d.hubSugg];const ta=$('#hubAsk');if(ta){ta.value=s.q;ta.dispatchEvent(new Event('input'))}delegate(s.q);return}
 if(d.hubTrace){openTrace(d.hubTrace);return}
 if(d.hubOk){const it=INBOX.find(x=>x.id===d.hubOk);if(!it||it.st!=='open')return;if(it.confirm&&!it.confirmed){editDialog(it.id);return}
  approve(it);refresh('inbox roster');toast(it.id==='deesc'?'Signed · sent to pharmacy for verification · logged':it.route?'Sent to the Bed 12 team · logged':`${it.title} · signed and logged`);focusNext();return}
 if(d.hubEdit){editDialog(d.hubEdit);return}
 if(d.hubRej){e.stopImmediatePropagation();if(pop&&opener===t){closePop();return}openPop(`<div class="mhead">Why reject this?</div>${['Clinically wrong','Not needed now','Wrong data or patient','I will do it myself'].map((r,i)=>mi(r,`hubrej:${d.hubRej}:${i}`)).join('')}<div class="msep"></div><div class="mhead" style="font-weight:400;max-width:240px;white-space:normal">Your reason goes to the AI safety team. The agent will not propose this again today.</div>`,t,{label:'Reason for rejecting',width:'270px'});return}
 if(d.act&&d.act.startsWith('hubrej:')){const [,id,ri]=d.act.split(':');const it=INBOX.find(x=>x.id===id);if(!it)return;const r=['Clinically wrong','Not needed now','Wrong data or patient','I will do it myself'][+ri];
  it.st='rej';it.done=`Rejected by Dr. L. Ferri ${nowT()} · ${r.toLowerCase()} · sent to the AI safety team`;closePop(false);refresh('inbox roster');toast('Rejected · reason logged');focusNext();return}
 if(d.hubBatch!==undefined){batchDialog();return}
 if(d.hubBatchsign!==undefined){batchSign();return}
 if(d.hubDev){devSel=d.hubDev;t.parentNode.querySelectorAll('[data-hub-dev]').forEach(b=>b.setAttribute('aria-checked',b===t));const n=$('#hubDevN');if(n){n.textContent='Selected: '+devSel;n.style.color=''}const p=$('#hubDevP');if(p)p.textContent=devSel;return}
 if(d.hubSaveedit!==undefined){saveEdit();return}
 if(d.hubEditplan!==undefined){closeDialog(false);const ta=$('#hubAsk');if(ta&&pending){ta.value=pending.q;ta.dispatchEvent(new Event('input'));ta.focus();ta.setSelectionRange(ta.value.length,ta.value.length)}return}
 if(d.hubStart!==undefined){startAgent();return}
 if(d.hubPause){const a=agent(d.hubPause);if(!a||pausedAll)return;a.paused=!a.paused;const tm=nowT();
  if(a.paused){a.prevLast=a.last;a.last=[tm,'Paused by you. Nothing is read or drafted']}else a.last=[tm,'Resumed by you. Caught up, nothing new crossed a rule'];
  refresh('roster');toast(`${a.n} ${a.paused?'paused':'resumed'} · logged`);setTimeout(()=>document.querySelector(`[data-hub-pause="${a.id}"]`)?.focus(),20);return}
 if(d.hubFilter){rfilter=d.hubFilter;refresh('roster');document.querySelector(`[data-hub-filter="${rfilter}"]`)?.focus();return}
 if(d.hubPauseall!==undefined){setPauseAll(t.getAttribute('aria-checked')!=='true');return}
 if(d.hubResumeall!==undefined){setPauseAll(false);setTimeout(()=>$('#hubPauseAll')?.focus({preventScroll:true}),20);return}
});
/* arrow keys move between the roster filters */
document.addEventListener('keydown',e=>{const b=e.target.closest&&e.target.closest('[data-hub-filter]');if(!b||!['ArrowRight','ArrowLeft'].includes(e.key))return;e.preventDefault();
 const all=[...document.querySelectorAll('[data-hub-filter]')];const n=all[(all.indexOf(b)+(e.key==='ArrowRight'?1:all.length-1))%all.length];n.click()});
}
