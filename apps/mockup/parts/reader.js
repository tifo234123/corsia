{
/* ───────── Results reader: reads every result and document, extracts, explains, drafts ───────── */
Object.assign(I,{
 microbe:'<circle cx="12" cy="12" r="5.2"/><path d="M12 3.5v3.3M12 17.2v3.3M3.5 12h3.3M17.2 12h3.3M6 6l2.3 2.3M15.7 15.7 18 18M6 18l2.3-2.3M15.7 8.3 18 6"/><circle cx="10.4" cy="11" r=".9"/><circle cx="13.6" cy="13.2" r=".9"/>',
 scan:'<path d="M4 8.5v-3A1.5 1.5 0 0 1 5.5 4h3M15.5 4h3A1.5 1.5 0 0 1 20 5.5v3M20 15.5v3a1.5 1.5 0 0 1-1.5 1.5h-3M8.5 20h-3A1.5 1.5 0 0 1 4 18.5v-3"/><path d="M8 9h8M8 12h8M8 15h5"/>',
 xray:'<rect x="4" y="3.5" width="16" height="17" rx="3"/><path d="M12 6.5v11M12 9c-1.8-1-3.8-.7-4.8.4M12 9c1.8-1 3.8-.7 4.8.4M12 12c-1.8-1-3.8-.7-4.8.4M12 12c1.8-1 3.8-.7 4.8.4M12 15c-1.5-.8-3.2-.5-4 .3M12 15c1.5-.8 3.2-.5 4 .3"/>',
 syringe:'<path d="m14.5 4.5 5 5M17 7l-8.6 8.6-3 .4.4-3L14.4 4.4"/><path d="m11 9.5 1.5 1.5M9 11.5l1.5 1.5M5.8 18.2 3.5 20.5"/>',
 pen:'<path d="M4.5 19.5h4l10-10a2.1 2.1 0 0 0-3-3l-10 10z"/><path d="m14 8 2 2"/>',
 lock:'<rect x="5" y="10.5" width="14" height="10" rx="2.5"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
 filed:'<path d="M6.5 3.5h7.5l4.5 4.5v12.5h-12z"/><path d="M14 3.5V8h4.5M9 14.5l2 2 4-4.5"/>',
 ruler:'<path d="M3.8 16.7 16.7 3.8l3.5 3.5L7.3 20.2z"/><path d="m8 12.5 1.6 1.6M10.5 10l2.2 2.2M13 7.5l1.6 1.6"/>',
 eye:'<path d="M2.8 12S6.2 5.5 12 5.5 21.2 12 21.2 12 17.8 18.5 12 18.5 2.8 12 2.8 12z"/><circle cx="12" cy="12" r="2.8"/>',
 inbox:'<path d="M4 13.5 6.5 5.5h11l2.5 8v5a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 18.5z"/><path d="M4 13.5h4.5l1.2 2h4.6l1.2-2H20"/>'
});

/* ── highlight helpers: every extracted value in the source carries its number ── */
let rdSel=0,rdFilt='all',rdHow=false,rdEdit=null,rdHot=null;
const rdS=[];
const rdCk=n=>{const s=rdS[rdSel].chk[n];return s?' done':''};
const hl=(n,t,o={})=>`<mark class="rd-hl${o.chk?' chk'+rdCk(n):''}${o.cls?' '+o.cls:''}" data-rd-hl="${n}" tabindex="0" aria-label="Extracted value ${n}${o.chk?', needs a check':''}">${t}${o.after||''}</mark>`;
const hlb=(n,inner,o={})=>`<div class="rd-hl rd-hlb${o.chk?' chk'+rdCk(n):''}${o.cls?' '+o.cls:''}" data-rd-hl="${n}" tabindex="0" aria-label="Extracted value ${n}"${o.style?` style="${o.style}"`:''}>${inner}</div>`;

/* ── ECG: 12-lead + rhythm strip, drawn once in millimetres on pink grid paper ── */
let ecgCache='';
function ecgSvg(){if(ecgCache)return ecgCache;
 const P={I:[.10,-.05,.70,-.12,.22],II:[.15,-.08,1.15,-.20,.30],III:[.06,-.05,.50,-.15,.10],aVR:[-.12,.04,.12,-.85,-.25],aVL:[.03,-.04,.35,-.10,.08],aVF:[.10,-.06,.80,-.18,.20],
  V1:[.06,0,.25,-.95,-.08],V2:[.08,0,.55,-1.2,.32],V3:[.08,0,.85,-.7,.38],V4:[.09,-.05,1.35,-.4,.38],V5:[.09,-.08,1.25,-.25,.32],V6:[.09,-.08,1.0,-.18,.25]};
 const RR=60/104,g=(t,c,s)=>Math.exp(-((t-c)*(t-c))/(2*s*s));
 const v=(t,p)=>{let x=0;const k=Math.floor(t/RR);for(let j=k-1;j<=k+1;j++){const b=t-(.06+j*RR);if(b<-.12||b>.64)continue;
   x+=p[0]*g(b,.05,.022)+p[1]*g(b,.158,.0065)+p[2]*g(b,.176,.0085)+p[3]*g(b,.197,.0085)+p[4]*g(b,.40,.042)}
  return x+.025*Math.sin(t*1.7+p[2]*3)+.006*Math.sin(t*61.3+p[3]*9)};
 const X0=10,rows=[20,48,76],RY=110;
 const trace=(p,t0,t1,y)=>{let d='';for(let t=t0;t<=t1+1e-9;t+=.005){d+=(d?'L':'M')+(X0+t*25).toFixed(2)+','+(y-v(t,p)*10).toFixed(2)}return d};
 const cols=[['I','II','III'],['aVR','aVL','aVF'],['V1','V2','V3'],['V4','V5','V6']];
 let paths='',labels='',ticks='';
 cols.forEach((col,c)=>col.forEach((l,r)=>{const t0=c*2.5,t1=t0+2.5;paths+=trace(P[l],t0+(c?.005:0),t1,rows[r]);labels+=`<text x="${X0+t0*25+1.6}" y="${rows[r]-9}">${l}</text>`;if(c)ticks+=`M${X0+t0*25},${rows[r]-3}v6`}));
 paths+=trace(P.II,0,10,RY);labels+=`<text x="${X0+1.6}" y="${RY-9}">II</text>`;
 const cal=y=>`M2,${y}H4V${y-10}H9V${y}H10`;
 ecgCache=`<svg class="rd-ecg" viewBox="0 0 262 126" role="img" aria-label="12-lead ECG tracing with a 10 second lead II rhythm strip, 25 millimetres per second">
  <defs><pattern id="rdEs" width="1" height="1" patternUnits="userSpaceOnUse"><path d="M1 0V1H0" fill="none" stroke="#f1bcc4" stroke-width=".09"/></pattern>
  <pattern id="rdEb" width="5" height="5" patternUnits="userSpaceOnUse"><rect width="5" height="5" fill="url(#rdEs)"/><path d="M5 0V5H0" fill="none" stroke="#e58b9a" stroke-width=".22"/></pattern></defs>
  <rect x="0" y="0" width="262" height="126" fill="url(#rdEb)"/>
  <g fill="none" stroke="#1b1b1d" stroke-width=".36" stroke-linejoin="round"><path d="${rows.map(cal).join('')}${cal(RY)}"/><path d="${paths}"/><path d="${ticks}" stroke-width=".3"/></g>
  <g font-family="Arial,sans-serif" font-size="4.2" fill="#222">${labels}</g></svg>`;
 return ecgCache}

/* ── torn edge for the blood-gas thermal printout ── */
const zig=(()=>{let p='0% 6px';for(let i=0;i<=40;i++)p+=`,${(i*2.5).toFixed(1)}% ${i%2?0:6}px`;p+=',100% 6px';let q='';for(let i=40;i>=0;i--)q+=`,${(i*2.5).toFixed(1)}% calc(100% - ${i%2?0:6}px)`;return `polygon(${p}${q})`})();

/* ── the queue: six documents since 06:00 ── */
const RQ=[
 {type:'Blood culture',icon:'microbe',who:'Maria Rossi',bed:'7',mine:true,sys:'LAB',t:'08:30',
  title:'Blood cultures · preliminary report, 6 h',src:'Lab system · HL7 ORU, coded · received 08:30',open:'the lab system at this report',pt:'Maria Rossi · 74 F · Bed 7 · MRN 448210',
  inputs:'this report, the medicine record, urine culture status, antimicrobial policy',read:'08:30:41 · 2.2 s',conf:'none',confWhy:'too early to say anything about the organism or the antibiotic',
  doc:()=>`<article class="rd-sheet" aria-label="Microbiology report as received">
   <header class="rd-sh"><div><b>Microbiology laboratory</b><span>Department of Laboratory Medicine</span></div><div class="rd-shr"><b>PRELIMINARY REPORT</b><span>Accession MB-26-118204</span></div></header>
   <dl class="rd-sm"><dt>Patient</dt><dd>ROSSI, Maria · F · 74 y · MRN 448210</dd><dt>Location</dt><dd>Internal Medicine 2 · Bed 7</dd><dt>Specimen</dt><dd>Blood culture, 2 sets (aerobic + anaerobic) · peripheral venepuncture</dd><dt>Reported</dt><dd>11 Dec 2026 08:30 · preliminary, final to follow</dd></dl>
   <h4>Culture</h4>
   <dl class="rd-sm"><dt>Set 1</dt><dd>Collected ${hl(1,'11 Dec 02:30')} · ${hl(2,'no growth at 6 h')}</dd><dt>Set 2</dt><dd>Collected ${hl(3,'11 Dec 02:35')} · ${hl(4,'no growth at 6 h')}</dd><dt>Incubation</dt><dd>${hl(5,'Continues for 5 days')} · automated system</dd></dl>
   <p class="rd-cmt"><b>Comment.</b> No growth to date. Bottles continue to incubate; any positive result is phoned to the ward. Urine culture (catheter sample, 11 Dec 02:40): ${hl(6,'received, in progress')}.</p>
   <footer class="rd-sf">Validated by A. Fabbri, biomedical scientist, 08:28 · page 1 of 1</footer></article>`,
  fields:[{n:1,f:'Set 1 collected',src:'Coded',v:'02:30',nv:'11 Dec 2026',c:1},{n:2,f:'Set 1 result',src:'Coded · LOINC 600-7',v:'No growth',nv:'At 6 h · SNOMED 264868006',c:1},
   {n:3,f:'Set 2 collected',src:'Coded',v:'02:35',nv:'11 Dec 2026',c:1},{n:4,f:'Set 2 result',src:'Coded · LOINC 600-7',v:'No growth',nv:'At 6 h · SNOMED 264868006',c:1},
   {n:5,f:'Incubation',src:'Report text',v:'5 days',nv:'Final about 16 Dec',c:.97},{n:6,f:'Urine culture',src:'Report text',v:'In progress',nv:'Catheter sample 02:40 · no result',c:.98}],
  derived:()=>[{f:'Cultures before antibiotic',v:'Yes',note:'Rule: blood 02:30 and 02:35, urine 02:40, all before meropenem 1 g at 02:55 in the medicine record'}],
  cmp:()=>`<p class="rd-p">Nothing to compare yet: these are her first cultures this admission.</p>
   <div class="rd-trs"><div class="rd-tr"><span>CRP</span>${sparkSvg([24,88,186],'var(--warn)',84,26)}<span class="rd-tv"><b>24 → 88 → 186</b><small>mg/L · 9 Dec to 02:30 today</small></span></div>
   <div class="rd-tr"><span>Temperature</span>${sparkSvg(temp.slice(-12),'var(--s2)',84,26)}<span class="rd-tv"><b>38.9 → 38.1</b><small>°C · 02:00 to 08:00 · meropenem from 02:55</small></span></div></div>`,
  mean:[`No growth in either set at 6 hours <span class="cite">1</span>. That is too early to rule out a bloodstream infection; most positive cultures are found within the first 24 to 48 hours.`,
   `Both sets and the urine sample were taken before the first antibiotic, meropenem at 02:55, so later results can be trusted <span class="cite">1</span> <span class="cite">2</span>.`,
   `The source is still not clear and the urine culture has no result yet <span class="cite">3</span>. Not enough to say whether meropenem can be narrowed: that waits for the cultures, and it is your decision.`,
   `The antimicrobial policy asks for a review at 48 hours, about 03:00 on 13 Dec <span class="cite">4</span>.`],
  srcs:['This report · microbiology, preliminary 08:30','Medicine record · meropenem 1 g given 02:55','Urine culture · catheter sample 02:40, in progress','Antimicrobial policy · 4.3 review at 48 h'],
  drafts:[{icon:'note',risk:'med',txt:'Add to today’s ward-round note: blood cultures no growth at 6 h (preliminary); urine culture pending; review the antibiotic at 48 h (13 Dec) or sooner if a culture turns positive',gate:'Draft note · approved with your PIN, then signed from the chart',done:'Added to the draft note',toast:'Added to the ward-round note as a draft · logged'},
   {icon:'chat',risk:'med',txt:'Post in the Bed 7 care team thread: blood cultures no growth at 6 h, still incubating; no antibiotic change yet',gate:'Message · sent only when you approve with your PIN',done:'Posted in the Bed 7 thread',toast:'Posted to the Bed 7 care team in Messages · logged'}],
  fileN:'6 structured values'},

 {type:'Scanned letter',icon:'scan',who:'Giorgio Bianchi',bed:'12',mine:false,sys:'EHR',t:'08:30',
  title:'Nephrology letter · 14 Mar 2023',src:'Patient record · fax scan, page 2 of 3 · received 08:27',open:'the patient record at this scan',pt:'Giorgio Bianchi · 81 M · Bed 12 · another team',
  inputs:'this scan (3 pages), current medicine list, potassium and creatinine 9 to 11 Dec, interaction rules',read:'08:30:12 · 6.8 s',
  doc:()=>`<article class="rd-paper" aria-label="Scanned letter in Italian, page 2 of 3, as received by fax">
   <div class="rd-fax">11/12/2026 08:27&nbsp;&nbsp;DA: +39 0461 ••• 210&nbsp;&nbsp;NEFROLOGIA V.SERENA&nbsp;&nbsp;&nbsp;P.002/003</div>
   <header class="rd-lh"><div class="rd-logo">PRESIDIO OSPEDALIERO<br>VALLE SERENA</div><div class="rd-dept">U.O. di Nefrologia e Dialisi<br>Ambulatorio di Nefrologia<br>Tel. 0461 ••• 214</div></header>
   <p class="rd-r">Trento, ${hl(1,'14 marzo 2023')}</p>
   <p>Egr. Collega,</p>
   <p><b>Oggetto:</b> Sig. BIANCHI Giorgio, nato il 02/08/1945 — visita nefrologica di controllo.</p>
   <p>Il paziente, affetto da ${hl(8,'malattia renale cronica stadio 3b')} e scompenso cardiaco a frazione d’eiezione ridotta (FE 35%), è stato rivalutato in data odierna. Clinicamente stabile, non edemi declivi.</p>
   <p>Esami del 10/03/2023: creatinina ${hl(3,'1,68 mg/dL')}, eGFR (CKD-EPI) ${hl(4,'38 mL/min/1,73m²',{chk:true,after:'<span class="rd-stamp" aria-hidden="true">RICEVUTO<br>11 DIC 2026<br>MED. INT. 2</span>'})}, potassiemia ${hl(2,'4,6 mEq/L')}, sodiemia 138 mEq/L.</p>
   <p><b>Terapia consigliata:</b></p>
   <div class="rd-rx"><span>– Bisoprololo</span><span>${hl(7,'2,5 mg')}</span><span>1 cp al mattino</span>
    <span>– Furosemide</span><span>${hl(6,'25 mg')}</span><span>1 cp al mattino</span>
    <span>– Ramipril</span><span>${hl(9,'2,5 mg')}</span><span>1 cp la sera</span>
    <span>– Spironolattone</span><span><s>50 mg</s> ${hl(5,'25 mg',{chk:true,cls:'rd-hand'})}</span><span>1 cp/die</span></div>
   <p>Controllo di potassiemia e creatinina tra 2 settimane. Evitare FANS.</p>
   <footer class="rd-sig"><div><span>Il Dirigente Medico</span>
    <svg viewBox="0 0 120 34" aria-hidden="true"><path d="M4 24c6-14 10-18 12-12s-2 14 2 10 8-16 12-14-4 16 0 14 6-10 10-10 2 8 6 7 6-6 10-6 4 4 8 3 10-4 14-5 10 0 18-2" fill="none" stroke="#24357a" stroke-width="1.3" stroke-linecap="round"/></svg>
    <span>Dott.ssa C. Ferrara</span></div>
    <svg class="rd-seal" viewBox="0 0 80 80" aria-hidden="true"><defs><path id="rdSealP" d="M40 40m-28 0a28 28 0 1 1 56 0a28 28 0 1 1-56 0"/></defs><circle cx="40" cy="40" r="37" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="40" cy="40" r="21" fill="none" stroke="currentColor" stroke-width="1"/><text font-size="7.4" font-family="Arial,sans-serif" font-weight="700" letter-spacing="1" fill="currentColor"><textPath href="#rdSealP">P.O. VALLE SERENA · NEFROLOGIA ·</textPath></text><text x="40" y="43" text-anchor="middle" font-size="7" font-family="Arial,sans-serif" font-weight="700" fill="currentColor">U.O.</text></svg></footer></article>`,
  fields:[{n:1,f:'Letter date',src:'OCR',v:'14 marzo 2023',nv:'14 Mar 2023',c:.98},{n:2,f:'Potassium, 2023',src:'OCR · LOINC 2823-3',v:'4,6 mEq/L',nv:'4.6 mmol/L',c:.97},
   {n:3,f:'Creatinine, 2023',src:'OCR · LOINC 2160-0',v:'1,68 mg/dL',nv:'1.68 mg/dL · 149 µmol/L',c:.95},
   {n:4,f:'eGFR, 2023',src:'OCR · under a stamp',v:'38',nv:'38 mL/min/1.73 m²',c:.84,why:'Partly covered by the “Ricevuto” stamp. Second reading: 36.',alt:'36'},
   {n:5,f:'Spironolactone',src:'Handwriting',v:'25 mg',nv:'25 mg once daily',c:.71,why:'Handwritten over a typed 50 mg, ink smudged. Second reading: 75 mg.',alt:'75 mg'},
   {n:6,f:'Furosemide',src:'OCR',v:'25 mg',nv:'25 mg every morning',c:.96},{n:7,f:'Bisoprolol',src:'OCR',v:'2,5 mg',nv:'2.5 mg every morning',c:.97},
   {n:8,f:'Diagnosis',src:'OCR · translated',v:'CKD 3b',nv:'Chronic kidney disease stage 3b',c:.93},{n:9,f:'Ramipril',src:'OCR',v:'2,5 mg',nv:'2.5 mg every evening',c:.96}],
  chart:()=>({type:'line',labels:['Mar 2023','9 Dec','10 Dec','11 Dec'],series:[{name:'Potassium',color:'var(--s2)',values:[4.6,4.8,5.1,5.6]}],min:4,max:6.2,ticks:[4,5,6],h:150,unit:'mmol/L',dots:true,every:1,L:30,
   bands:[{from:5,to:6.2,fill:'rgb(255 90 82/.12)',label:'Above 5.0'}],aria:'Potassium for Giorgio Bianchi: 4.6 in March 2023 from the letter, then 4.8, 5.1 and 5.6 mmol/L on 9, 10 and 11 December'}),
  cmp:()=>`<div class="big rd-bigs"><b>5.6</b><span>mmol/L today · was 4.6 in the 2023 letter</span></div>${chartDiv('rdcmp')}
   <div class="rd-trs"><div class="rd-tr"><span>Creatinine</span>${sparkSvg([1.68,1.4,1.5],'var(--s1)',84,26)}<span class="rd-tv"><b>1.68 → 1.4 → 1.5</b><small>mg/dL · 2023 letter, 9 Dec, today</small></span></div></div>`,
  mean:[`The 2023 letter recommended spironolactone 25 mg and ramipril 2.5 mg <span class="cite">1</span>. He now takes spironolactone 25 mg and ramipril 10 mg, with furosemide 40 mg IV twice daily <span class="cite">2</span>.`,
   `Potassium is rising: 4.6 → 4.8 → 5.1 → 5.6 mmol/L since 9 Dec, creatinine 1.4 → 1.5 mg/dL <span class="cite">3</span>. Spironolactone with ramipril raises potassium (interaction rule, not the model) <span class="cite">4</span>. The letter also advised a potassium check 2 weeks after any change.`,
   `He is another team’s patient. The reader can tell his team; it does not act on his chart <span class="cite">5</span>.`],
  srcs:['Scanned letter · Nefrologia Valle Serena, 14 Mar 2023 · fax 08:27','Current medicine list · Team B','Lab system · potassium and creatinine 9 to 11 Dec (5.6 sampled 07:30, result 08:20)','Interaction rules · potassium-raising combinations','Access policy · beds 9 to 12 are read-only for you'],
  drafts:[{icon:'chat',risk:'med',txt:'Message his team (Team B, beds 9 to 12): potassium 5.6 and rising on spironolactone 25 mg with ramipril 10 mg; the 2023 nephrology letter had ramipril 2.5 mg. For your review.',gate:'Notify only · sent in Messages when you approve with your PIN',done:'Sent to Team B in Messages',toast:'Message sent to Team B in Messages · logged'},
   {icon:'pill',risk:'low',txt:'Ask pharmacy to compare his current medicines with the 2023 letter',gate:'Task in Dr. S. Colombo’s review queue',done:'In pharmacy’s queue',toast:'Sent to pharmacy for review · logged'}],
  fileN:'9 values from the letter',other:true},

 {type:'ECG strip',icon:'pulse',who:'Maria Rossi',bed:'7',mine:true,sys:'MON',sys2:'EHR',t:'07:55',
  title:'12-lead ECG · 07:52',src:'Bedside ECG · device measurements (aECG XML) and image · received 07:55',open:'the ECG viewer at this tracing',pt:'Maria Rossi · 74 F · Bed 7 · MRN 448210',
  inputs:'this ECG and its device measurements, ECG of 14 Nov, medicine list; re-read with the cardiology note of 09:31',read:'07:55:30 · 2.4 s · re-read 09:32 when the cardiology note arrived',
  doc:()=>`<article class="rd-ecgs" aria-label="ECG printout as received">
   <header class="rd-eh"><div><b>ROSSI, MARIA</b> · 74 y F · MRN 448210<br>11 Dec 2026 07:52 · IM2 Bed 7</div>
    <div class="rd-em"><span>Vent rate</span>${hl(1,'104 bpm')}<span>PR</span>${hl(2,'148 ms')}<span>QRS</span>${hl(3,'86 ms')}<span>QT/QTc</span>${hl(4,'344/452 ms')}<span>P-R-T axes</span>${hl(5,'52 38 41')}</div>
    <div class="rd-ei">${hl(6,'Sinus tachycardia<br>Otherwise normal ECG')}<small>Unconfirmed device report</small></div></header>
   <div class="rd-ew">${ecgSvg()}
    ${hlb(8,'',{cls:'rd-box',style:'left:51.5%;top:3%;width:47.7%;height:63%'})}${hlb(7,'',{cls:'rd-box',style:'left:3.6%;top:72%;width:95.6%;height:26%'})}</div>
   <footer class="rd-ef">25 mm/s · 10 mm/mV · 0.05–150 Hz · 50 Hz filter · 12SL algorithm v24</footer></article>`,
  fields:[{n:1,f:'Ventricular rate',src:'Device',v:'104',nv:'104 bpm',c:1},{n:2,f:'PR interval',src:'Device',v:'148',nv:'148 ms',c:1},{n:3,f:'QRS duration',src:'Device',v:'86',nv:'86 ms',c:1},
   {n:4,f:'QT / QTc',src:'Device · Bazett',v:'344 / 452',nv:'QTc 452 ms',c:1},{n:5,f:'Axes P, QRS, T',src:'Device',v:'52 / 38 / 41',nv:'Normal axis',c:1},
   {n:6,f:'Device statement',src:'Device',v:'Sinus tachycardia',nv:'Otherwise normal, unconfirmed',c:1},
   {n:7,f:'Rhythm',src:'Model · image',v:'Sinus tachycardia',nv:'Regular, P before every QRS',c:.95},{n:8,f:'ST segments',src:'Model · image',v:'No deviation',nv:'None ≥1 mm in any lead',c:.92}],
  derived:()=>[{f:'QTc cross-check',v:'453 ms',note:'Bazett from QT 344 ms at 104 bpm · within 5 ms of the device'}],
  cmp:()=>`<div class="scroll"><table class="tbl rd-mini"><thead><tr><th scope="col">Measure</th><th scope="col">14 Nov</th><th scope="col">Today</th></tr></thead><tbody>
   ${[['Rhythm','Sinus','Sinus tachycardia'],['Rate','78 bpm','104 bpm'],['PR','152 ms','148 ms'],['QRS','84 ms','86 ms'],['QTc','438 ms','452 ms']].map(([a,b,c])=>`<tr><th scope="row">${a}</th><td>${b}</td><td>${c}</td></tr>`).join('')}</tbody></table></div>
   <div class="rd-trs"><div class="rd-tr"><span>Heart rate</span>${sparkSvg(hrMid.slice(-12),'var(--s5)',84,26)}<span class="rd-tv"><b>118 → 102</b><small>bpm · overnight peak to 08:00</small></span></div></div>`,
  mean:[`Sinus tachycardia at 104 bpm <span class="cite">1</span>, in keeping with fever and sepsis <span class="cite">2</span>.`,
   `QTc 452 ms, measured by the ECG machine’s algorithm, not the model <span class="cite">1</span>. Up from 438 ms on 14 Nov <span class="cite">3</span>; below the 470 ms rule threshold for women.`,
   `No ST change of 1 mm or more in any lead (model read) <span class="cite">1</span>. This matches Dr. P. Neri’s read at 09:31: sinus tachycardia, no ischaemic change <span class="cite">4</span>.`],
  srcs:['ECG 07:52 · device measurements and tracing','Vitals 07:00 and 08:00 · HR 104 and 102, 38.1 °C','ECG · 14 Nov 2026','Cardiology note · Dr. P. Neri, 09:31'],
  drafts:[],none:'Nothing to act on. Cardiology review is already booked for 15:00.',fileN:'8 ECG values'},

 {type:'Chest X-ray report',icon:'xray',who:'A. Conti',bed:'3',mine:true,sys:'IMG',t:'08:58',
  title:'Chest X-ray · PA and lateral',src:'Imaging · radiology report (HL7 ORU text) · received 08:58',open:'the imaging viewer at this study',pt:'A. Conti · 66 F · Bed 3',
  inputs:'this report, X-ray report 7 Dec, white cell counts, social history, Fleischner pathway',read:'08:58:22 · 2.9 s',
  doc:()=>`<article class="rd-sheet rd-rep" aria-label="Radiology report as received">
   <header class="rd-sh"><div><b>Department of Imaging</b><span>Radiology report</span></div><div class="rd-shr"><b>FINAL</b><span>Accession XR-26-552871</span></div></header>
   <dl class="rd-sm"><dt>Patient</dt><dd>CONTI, A. · F · 66 y</dd><dt>Examination</dt><dd>${hl(1,'XR chest, PA and lateral')} · 11 Dec 2026 08:10</dd><dt>Clinical details</dt><dd>Right lower lobe pneumonia, day 5 of ceftriaxone. Improving?</dd><dt>Comparison</dt><dd>${hl(2,'XR chest 7 Dec 2026')}</dd></dl>
   <h4>Findings</h4>
   <p>The ${hl(3,'right lower lobe consolidation is smaller')} than on the previous film, with partial clearing of the air bronchograms. ${hl(4,'No pleural effusion.')} No pneumothorax. Heart size is normal. The mediastinal contours are unremarkable.</p>
   <p>Incidental note is made of a well-defined ${hl(5,'9 mm')} rounded opacity in the ${hl(6,'right upper lobe')}, projected over the anterior end of the right 2nd rib. It is ${hl(7,'not clearly seen on the 7 Dec film')}, where the image was rotated.</p>
   <p>Bones and soft tissues: no acute abnormality.</p>
   <h4>Impression</h4>
   <ol class="rd-ol"><li>Right lower lobe consolidation, improving since 7 Dec.</li><li>9 mm right upper lobe nodule. ${hl(8,'Recommend CT chest')} for characterisation.</li></ol>
   <footer class="rd-sf">Reported by Dr. A. Greco, consultant radiologist · 11 Dec 2026 08:58 · 2 key images in the viewer</footer></article>`,
  fields:[{n:1,f:'Examination',src:'Report header',v:'Chest X-ray',nv:'PA and lateral, 08:10',c:.99},{n:2,f:'Compared with',src:'Report text',v:'7 Dec 2026',nv:'Chest X-ray',c:.99},
   {n:3,f:'Consolidation',src:'Report text',v:'Smaller',nv:'Right lower lobe, improving',c:.96},{n:4,f:'Pleural effusion',src:'Report text',v:'None',nv:'Absent',c:.98},
   {n:5,f:'Nodule size',src:'Report text',v:'9 mm',nv:'9 mm, solid appearance',c:.99},{n:6,f:'Nodule site',src:'Report text',v:'Right upper lobe',nv:'Anterior, 2nd rib level',c:.95},
   {n:7,f:'Seen before',src:'Report text',v:'Not clearly',nv:'7 Dec film rotated',c:.91},{n:8,f:'Radiology advice',src:'Report text',v:'CT chest',nv:'To characterise the nodule',c:.98}],
  chart:()=>({type:'line',labels:['9 Dec','10 Dec','11 Dec'],series:[{name:'White cells',color:'var(--s3)',values:[16.4,13.9,11.2]}],min:4,max:18,ticks:[4,11,18],h:130,unit:'×10⁹/L',dots:true,every:1,L:30,
   bands:[{from:11,to:18,fill:'rgb(255 179 64/.08)',label:'Above 11'}],aria:'White cell count for A. Conti: 16.4, 13.9, 11.2 on 9, 10 and 11 December'}),
  cmp:()=>`<div class="big rd-bigs"><b>11.2</b><span>×10⁹/L white cells · falling with the pneumonia</span></div>${chartDiv('rdcmp')}
   <p class="rd-p">No earlier chest CT on file. The nodule is new to her record, so nothing tracks it yet.</p>`,
  mean:[`The consolidation is smaller than on 7 Dec <span class="cite">1</span> and white cells are falling, 16.4 → 11.2 <span class="cite">2</span>. She still had 38.1 °C at 08:00, so “improving” is the radiologist’s word for the film, not a clinical verdict.`,
   `New finding: a 9 mm right upper lobe nodule, with radiology advising a CT chest to characterise it <span class="cite">1</span>. When to do that CT is your decision; it is often done once the pneumonia has settled, about 6 weeks.`,
   `Fleischner 2017 applies once a CT has measured it: a solid nodule over 8 mm means CT at about 3 months, PET-CT or sampling; 6–8 mm means CT at 6–12 months <span class="cite">3</span>. Her smoking history is not recorded, and it changes the risk group <span class="cite">4</span>.`,
   `Drafted as a hand-off to the Imaging follow-up agent, so it is not lost after discharge <span class="cite">5</span>.`],
  srcs:['Chest X-ray report · Dr. A. Greco, 08:58','Lab system · white cells 9 to 11 Dec','Fleischner Society 2017 · hospital pathway 12.2','Social history · smoking not recorded','Imaging follow-up agent · open findings list'],
  drafts:[{icon:'xray',risk:'low',txt:'Add to the imaging follow-up list: CT chest to characterise the 9 mm right upper lobe nodule, due by 22 Jan 2027 (about 6 weeks), owner Dr. L. Ferri. Change the date if you want it sooner',gate:'Hands it to the Imaging follow-up agent · tracked after discharge',done:'On the follow-up list · tracked by the Imaging follow-up agent',toast:'Handed to the Imaging follow-up agent · CT due by 22 Jan 2027 · logged'},
   {icon:'note',risk:'med',txt:'Add the nodule and the CT plan to her discharge letter, for her GP',gate:'Goes into the draft discharge letter',done:'Added to the draft discharge letter',toast:'Added to the draft discharge letter · logged'},
   {icon:'user',risk:'low',txt:'Ask about smoking at today’s ward round',gate:'Task on the Bed 3 list · also waiting in AI agents',done:'On the Bed 3 task list',toast:'Added to the Bed 3 task list'}],
  fileN:'8 structured findings'},

 {type:'Arterial blood gas',icon:'syringe',who:'Paolo Ricci',bed:'4',mine:true,sys:'LAB',t:'06:20',
  title:'Arterial blood gas · sampled 06:10',src:'Ward 3 blood gas analyser · via lab system, coded · received 06:20',open:'the lab system at this sample',pt:'Paolo Ricci · 77 M · Bed 4 · COPD',
  inputs:'this result, gases 9 to 11 Dec, oxygen chart, oxygen prescription',read:'06:20:08 · 1.9 s',
  doc:()=>`<div class="rd-therm" style="clip-path:${zig}" aria-label="Blood gas analyser printout as received">
   <div class="rd-tc"><b>BLOOD GAS ANALYSER</b><br>Ward 3 · point of care · SN 7514</div>
   <div class="rd-tl"><span>Patient ID</span><span>RICCI P · 4</span></div><div class="rd-tl"><span>Sample</span><span>Arterial</span></div><div class="rd-tl"><span>Sampled</span><span>11.12.26 06:10</span></div><div class="rd-tl"><span>Operator</span><span>G.ESPOSITO</span></div>
   <div class="rd-tr2">Entered</div>
   <div class="rd-tl"><span>T</span><span>37.0 °C</span></div><div class="rd-tl"><span>FiO2</span>${hl(8,'24 %',{chk:true})}</div>
   <div class="rd-tr2">Blood gas values</div>
   <div class="rd-tl"><span>pH</span>${hl(1,'7.37')}<span>[7.35-7.45]</span></div>
   <div class="rd-tl"><span>pCO2</span>${hl(2,'6.1 kPa')}<span>[4.7-6.0] ↑</span></div>
   <div class="rd-tl"><span>pO2</span>${hl(3,'7.9 kPa')}<span>[10.0-13.3] ↓</span></div>
   <div class="rd-tr2">Oximetry, electrolytes</div>
   <div class="rd-tl"><span>sO2</span>${hl(6,'91.0 %')}<span>[95-99] ↓</span></div><div class="rd-tl"><span>cK+</span><span>4.3 mmol/L</span><span>[3.5-5.0]</span></div><div class="rd-tl"><span>cNa+</span><span>138 mmol/L</span><span>[136-145]</span></div>
   <div class="rd-tl"><span>cLac</span>${hl(7,'1.0 mmol/L')}<span>[0.5-1.6]</span></div>
   <div class="rd-tr2">Calculated</div>
   <div class="rd-tl"><span>cHCO3-</span>${hl(4,'26.9 mmol/L')}<span>[22-26] ↑</span></div><div class="rd-tl"><span>ABE</span>${hl(5,'+2.4 mmol/L')}<span>[-2-+2]</span></div>
   <div class="rd-tc rd-tf">06:12 · printed 2 copies<br>*** end of report ***</div></div>`,
  fields:[{n:1,f:'pH',src:'Coded · LOINC 2744-1',v:'7.37',nv:'In range',c:1},{n:2,f:'pCO₂',src:'Coded · LOINC 2019-8',v:'6.1 kPa',nv:'45.8 mmHg',c:1},
   {n:3,f:'pO₂',src:'Coded · LOINC 2703-7',v:'7.9 kPa',nv:'59.3 mmHg',c:1},{n:4,f:'Bicarbonate',src:'Coded · LOINC 1960-4',v:'26.9',nv:'26.9 mmol/L',c:1},
   {n:5,f:'Base excess',src:'Coded · LOINC 1925-7',v:'+2.4',nv:'+2.4 mmol/L',c:1},{n:6,f:'sO₂',src:'Coded · LOINC 2708-6',v:'91.0 %',nv:'0.910',c:1},
   {n:7,f:'Lactate',src:'Coded · LOINC 32693-4',v:'1.0',nv:'1.0 mmol/L',c:1},
   {n:8,f:'FiO₂',src:'Typed by staff',v:'24 %',nv:'0.24',c:.78,why:'Typed on the analyser, not measured. His oxygen prescription is 2 L/min nasal, about 28%.',alt:'28 %'}],
  derived:s=>{const k=s.chk[8];if(!k)return [{f:'A–a gradient',v:'Waiting',note:'Calculated by rules once FiO₂ is checked'}];
   const raw=String(k.val||'24').replace(',','.'),x=parseFloat(raw),fi=x>1?x/100:x;if(!(fi>.2&&fi<=1))return [{f:'A–a gradient',v:'—',note:'FiO₂ not readable as a number'}];
   const aa=fi*(101.3-6.3)-6.1/.8-7.9;return [{f:'A–a gradient',v:aa.toFixed(1)+' kPa',note:`Rule, FiO₂ ${fi.toFixed(2)} · raised for age 77 (expected under 3.1 kPa)`}]},
  chart:()=>({type:'line',labels:['9 Dec','10 Dec','11 Dec'],series:[{name:'pCO₂',color:'var(--s7)',values:[7.4,6.6,6.1]}],min:4,max:8,ticks:[4,6,8],h:130,unit:'kPa',dots:true,every:1,L:30,
   bands:[{from:4.7,to:6.0,fill:'rgb(61 220 132/.08)',label:'Range 4.7–6.0'}],aria:'pCO2 for Paolo Ricci: 7.4, 6.6, 6.1 kPa on 9, 10 and 11 December, close to his clinic baseline of 6.0'}),
  cmp:()=>`<div class="big rd-bigs"><b>6.1</b><span>kPa pCO₂ · his clinic baseline is 6.0</span></div>${chartDiv('rdcmp')}`,
  mean:[`pH 7.37 with pCO₂ 6.1 kPa and bicarbonate 26.9: compensated respiratory acidosis, his usual COPD pattern (rules) <span class="cite">1</span>.`,
   `pCO₂ is falling, 7.4 → 6.6 → 6.1 kPa, close to his clinic baseline <span class="cite">2</span>.`,
   `sO₂ 91% is inside his prescribed target of 88–92% on 2 L/min; SpO₂ was 90% at 08:00 <span class="cite">3</span>. No oxygen change is suggested.`,
   `FiO₂ was typed on the analyser and differs from the oxygen chart. Confirm it before the A–a gradient is used <span class="cite">1</span>.`],
  srcs:['Blood gas 06:10 · Ward 3 analyser','Lab system · gases 9 to 11 Dec · clinic letter 2025','Oxygen prescription 2 L/min, target 88–92% (SpO₂ scale 2) · observations 08:00'],
  drafts:[{icon:'note',risk:'med',txt:'Add the gas to the Bed 4 ward-round note drafted at 09:20',gate:'Draft note · you sign it from the chart',done:'Added to the draft note',toast:'Added to the Bed 4 ward-round note · logged'}],
  fileN:'8 values and the A–a gradient'},

 {type:'Routine panel',icon:'table',who:'F. Moretti',bed:'8',mine:true,sys:'LAB',t:'07:30',auto:true,
  title:'Routine chemistry and blood count',src:'Lab system · HL7 ORU, coded · received 07:30',open:'the lab system at this panel',pt:'F. Moretti · 71 F · Bed 8',
  inputs:'this panel, her panels 2 to 9 Dec',read:'07:30:54 · 0.8 s',
  rows:[['Sodium','139','mmol/L','135–145','2951-2'],['Potassium','4.2','mmol/L','3.5–5.0','2823-3'],['Chloride','103','mmol/L','98–107','2075-0'],['Urea','38','mg/dL','17–43','3091-6'],['Creatinine','0.86','mg/dL','0.51–0.95','2160-0'],['eGFR','72','mL/min/1.73m²','> 60','98979-8'],
   ['Glucose','94','mg/dL','70–99','2345-7'],['Haemoglobin','12.8','g/dL','12.0–15.5','718-7'],['White cells','7.1','×10⁹/L','4.0–10.0','6690-2'],['Platelets','248','×10⁹/L','150–400','777-3'],['CRP','3','mg/L','< 5','1988-5'],['ALT','21','U/L','< 35','1742-6']],
  doc:()=>`<article class="rd-sheet" aria-label="Laboratory report as received">
   <header class="rd-sh"><div><b>Clinical chemistry and haematology</b><span>Department of Laboratory Medicine</span></div><div class="rd-shr"><b>FINAL</b><span>Accession CH-26-930117</span></div></header>
   <dl class="rd-sm"><dt>Patient</dt><dd>MORETTI, F. · F · 71 y</dd><dt>Location</dt><dd>Internal Medicine 2 · Bed 8</dd><dt>Collected</dt><dd>11 Dec 2026 06:40 · venous</dd></dl>
   <div class="rd-ast rd-labt"><div class="rd-astr rd-asth"><span>Test</span><span>Result</span><span>Unit</span><span>Reference</span></div>
   ${RQ[5].rows.map(([a,v,u,r],i)=>hlb(i+1,`<span>${a}</span><span>${v}</span><span>${u}</span><span>${r}</span>`,{cls:'rd-astr'})).join('')}</div>
   <footer class="rd-sf">No values outside the reference range · auto-validated 07:28 · filed to the record by the lab interface 07:41</footer></article>`,
  cmp:()=>`<p class="rd-p">Every value is inside her own usual range from the last 3 panels.</p><div class="rd-trs">
   ${[['Haemoglobin',[12.4,12.6,12.9,12.8],'12.4 → 12.8','g/dL'],['Creatinine',[0.88,0.84,0.87,0.86],'0.88 → 0.86','mg/dL'],['Potassium',[4.0,4.4,4.1,4.2],'4.0 → 4.2','mmol/L'],['Sodium',[138,140,139,139],'138 → 139','mmol/L']]
    .map(([n,a,t,u])=>`<div class="rd-tr"><span>${n}</span>${sparkSvg(a,'var(--s3)',84,26)}<span class="rd-tv"><b>${t}</b><small>${u} · 2 to 11 Dec</small></span></div>`).join('')}</div>`,
  mean:[`All 12 values are within the reference range (rules) <span class="cite">1</span>.`,`Stable against her last 3 panels: no value moved more than its usual day-to-day variation <span class="cite">2</span>.`,
   `The lab system filed these with its own codes at 07:41. The reader only checked them; nothing for you <span class="cite">1</span>.`],
  srcs:['Lab system · routine panel 07:30','Lab system · panels 2 to 9 Dec'],
  drafts:[],none:'Nothing drafted. No action needed.',fileN:'12 coded values'}
];
RQ[5].fields=RQ[5].rows.map(([a,v,u,r,l],i)=>({n:i+1,f:a,src:'Coded · LOINC '+l,v,nv:u+' · ref '+r,c:1}));
RQ.forEach(q=>rdS.push({chk:{},dr:{},rj:{},edit:{},filed:q.auto?{at:'07:41',by:'the lab interface'}:null}));

/* screenshot helpers: ?rdsel=<n> preselects a queue item, ?rdhow=1 opens the explainer */
{const p=new URLSearchParams(location.search);const n=parseInt(p.get('rdsel'),10);if(RQ[n])rdSel=n;if(p.get('rdhow'))rdHow=true;if(['all','you','read'].includes(p.get('rdf')))rdFilt=p.get('rdf')}

/* ── state ── */
const checks=i=>RQ[i].fields.filter(f=>f.c<.9);
const checksLeft=i=>checks(i).filter(f=>!rdS[i].chk[f.n]).length;
const draftsLeft=i=>RQ[i].drafts.filter((d,k)=>!rdS[i].dr[k]&&!rdS[i].rj[k]).length;
const isRead=i=>!!rdS[i].filed&&!draftsLeft(i);
const plural=(n,w)=>`${n} ${w}${n===1?'':'s'}`;
function status(i){const s=rdS[i],c=checksLeft(i),d=draftsLeft(i);
 if(c)return `<span class="chip warn"><span class="d"></span>Read · ${c} to check</span>`;
 if(!s.filed&&d)return `<span class="chip rd-ai">${ic('spark',12)}Read · action drafted</span>`;
 if(!s.filed)return `<span class="chip">${ic('check',12)}Confident · ready to file</span>`;
 if(d)return `<span class="chip rd-ai">Filed · ${plural(d,'draft')} waiting</span>`;
 return `<span class="chip ok"><span class="d"></span>${RQ[i].auto&&s.filed.at==='07:41'?'Confident · filed':'Filed '+s.filed.at}</span>`}
const conf=c=>`<span class="rd-c${c<.9?' lo':''}"><i style="width:${Math.round(c*100)}%"></i></span><span class="rd-cn${c<.9?' lo':''}">${c===1?'1.00':c.toFixed(2)}</span>`;

/* ── view ── */
function queueHtml(){const cnt={all:RQ.length,you:RQ.filter((_,i)=>!isRead(i)).length,read:RQ.filter((_,i)=>isRead(i)).length};
 const show=RQ.map((q,i)=>i).filter(i=>rdFilt==='all'||(rdFilt==='read'?isRead(i):!isRead(i)));
 return `<nav class="card rd-queue" aria-label="Incoming results and documents">
  <div class="rd-qh"><b>New since 06:00 · ${RQ.length}</b></div>
  <div class="seg sm rd-filt" role="radiogroup" aria-label="Show">${[['all','All'],['you','Needs you'],['read','Read']].map(([k,l])=>`<button role="radio" aria-checked="${rdFilt===k}" tabindex="${rdFilt===k?0:-1}" data-rd-filt="${k}">${l}<span class="rd-cnt">${cnt[k]}</span></button>`).join('')}</div>
  <div class="rd-ql">${show.length?show.map(i=>{const q=RQ[i];return `<button class="rd-q" data-rd-sel="${i}" aria-current="${i===rdSel}">
   <span class="rd-qi">${ic(q.icon,17)}</span><span class="rd-qt"><b><span>${q.type}</span><time>${q.t}</time></b><small>${q.who} · ${q.mine?'':`<span class="rd-lk" role="img" aria-label="Another team’s patient">${ic('lock',11)}</span>`}Bed ${q.bed}</small>
   <span class="rd-qs">${smono(q.sys,18)}${q.sys2?smono(q.sys2,18):''}${status(i)}</span></span></button>`}).join(''):`<p class="note rd-empty">Nothing here yet. Filed items move to Read.</p>`}</div></nav>`}

function fieldsHtml(i){const q=RQ[i],s=rdS[i];const nChk=checks(i).length,left=checksLeft(i);
 const rows=q.fields.map(f=>{const st=s.chk[f.n],lo=f.c<.9;const v=st&&st.val?esc(st.val):f.v;
  let act='';
  if(lo&&rdEdit===f.n)act=`<div class="rd-chk"><label class="rd-fix"><span>Correct value ${f.n}</span><input data-rd-in="${f.n}" value="${esc(st&&st.val||f.v)}" aria-label="Corrected value for ${esc(f.f)}"></label><button class="btn pri" data-rd-save="${f.n}">Save</button><button class="btn" data-rd-cancel="${f.n}">Cancel</button></div>`;
  else if(lo&&!st)act=`<div class="rd-chk"><span class="chip warn">Check</span><span class="rd-why">${f.why}</span><span class="rd-cb"><button class="btn" data-rd-fix="${f.n}">${ic('pen',14)}Correct</button><button class="btn pri" data-rd-ok="${f.n}">${ic('check',14)}Confirm ${esc(f.v)}</button></span></div>`;
  else if(lo&&st)act=`<div class="rd-chk done">${ic('check',14)}<span>${st.val?`Corrected by you to ${esc(st.val)} · was ${esc(f.v)}`:'Confirmed by you'} · ${st.at} · logged</span><button class="rd-undo" data-rd-undo="${f.n}">Undo</button></div>`;
  return `<div class="rd-fr${lo?(st?' ok':' lo'):''}"><button class="rd-f" data-rd-f="${f.n}" aria-label="Value ${f.n}: ${esc(f.f)} ${esc(v)}, ${f.nv}. Show it in the document"><span class="rd-n">${f.n}</span><span class="rd-fn">${f.f}<small>${f.src}</small></span><span class="rd-fv">${v}<small>${st&&st.val?'corrected':f.nv}</small></span><span class="rd-fc">${conf(st?1:f.c)}</span></button>${act}</div>`}).join('');
 const der=q.derived?q.derived(s):[];
 return `<section class="card rd-ex" aria-labelledby="rdExH"><header class="ch"><span class="cat" id="rdExH">${ic('table',17)}Extracted</span><span class="time">${q.fields.length} values${nChk?` · ${left?`<b class="rd-w">${left} to check</b>`:'all checked'}`:''}</span></header>
  <div class="rd-fh" aria-hidden="true"><span>#</span><span>Field</span><span>Value · normalised</span><span>Conf.</span></div><div class="rd-fl">${rows}</div>
  ${der.length?`<div class="rd-der"><span class="rd-dl">${ic('ruler',14)}Calculated by rules, not by the model</span>${der.map(d=>`<div class="rd-dv"><span>${d.f}</span><span class="rd-tv"><b>${d.v}</b><small>${d.note}</small></span></div>`).join('')}</div>`:''}</section>`}

function nextHtml(i){const q=RQ[i],s=rdS[i];
 return `<section class="card rd-next" aria-labelledby="rdNxH"><header class="ch"><span class="cat" id="rdNxH">${ic('pen',17)}Drafted next steps</span><span class="time">${q.drafts.length?`${q.drafts.length-draftsLeft(i)} of ${q.drafts.length} decided`:''}</span></header>
  ${q.drafts.length?`<div class="rd-drs">${q.drafts.map((d,k)=>{const st=s.dr[k],rj=s.rj[k],txt=s.edit[k]||d.txt;return `<div class="rd-dr${st||rj?' done':''}">
   <span class="rd-di">${ic(st?'check':rj?'x':d.icon,16)}</span><span class="rd-dt"><span class="rd-dk">${st?'Approved':rj?'Rejected':'AI draft · needs review'} · ${{low:'low',med:'medium',high:'high'}[d.risk||'med']} risk${s.edit[k]?' · edited by you, AI original kept':''}</span>${rj?`<s>${esc(txt)}</s>`:esc(txt)}<small>${st?`${d.done} · ${st.at} · PIN`:rj?`Not used · ${rj.at} · reason, shown to the next reader: ${esc(rj.why)}`:d.gate}</small></span>
   ${st||rj?'':role==='pharmacist'||role==='director'?`<span class="rd-da"><span class="chip">${ic('lock',12)}Read-only for you</span></span>`:`<span class="rd-da"><button class="btn" data-rd-ed="${k}">Edit</button><button class="btn" data-rd-rj="${k}">Reject</button><button class="btn pri" data-rd-ap="${k}">${ic('lock',14)}Approve</button></span>`}</div>`}).join('')}</div>
   <span class="note">Each step waits here until you decide it, one at a time. Every approval needs your PIN; rejecting needs a reason the next reader sees.</span>`:`<p class="rd-p rd-none">${ic('check',16)}${q.none}</p>`}</section>`}

function fileHtml(i){const q=RQ[i],s=rdS[i],left=checksLeft(i),me=ROLES[role].name;
 const body=s.filed?`<div class="rd-filed">${ic('filed',20)}<span><b>${q.other?'Sent to his team to file':'Filed to the chart as structured results'} · ${s.filed.at}</b><small>${s.filed.by?`By ${s.filed.by}, not by the reader`:`By ${esc(me)} · ${q.fileN}`} · audit entry RR-1211-${String(4100+i*37).padStart(4,'0')}</small></span></div>`
  :`<div class="rd-fh2"><span class="rd-ft"><b>${q.other?'Nothing leaves this screen yet':'Nothing is in the chart yet'}</b><small>${left?`Check ${plural(left,'value')} first. Then this writes ${q.fileN} ${q.other?'to Team B’s inbox':'to the chart'}.`:`Writes ${q.fileN} ${q.other?'to Team B’s inbox for them to file. You cannot write to Bed 12':'to the chart as you'}.`}</small></span>
   <button class="btn pri" data-rd-file aria-disabled="${!!left}">${ic(q.other?'send':'filed',16)}${q.other?'Confirm and send to his team':'Confirm and file'}</button></div>`;
 return `<section class="card rd-file" aria-label="File the results">${body}
  <dl class="kv rd-audit"><dt>Read by</dt><dd>MedGemma 2 on hospital servers · prompt reader-v14 · OCR and layout model v3</dd><dt>Access</dt><dd>${esc(me)}’s access, no more${q.other?' · Bed 12 is read-only for you':''}</dd><dt>Inputs</dt><dd>${q.inputs}</dd><dt>Read at</dt><dd>${q.read} · in the audit log</dd></dl></section>`}

V.reader=()=>{const i=rdSel,q=RQ[i];if(q.chart)C.rdcmp=q.chart();
 const toCheck=RQ.reduce((a,_,k)=>a+checksLeft(k),0);
 return `<section class="rd-hero"><div class="rd-ht"><h2>Results reader</h2><p>Reads every result and document for your patients, checks each value against their own chart and drafts the next step. It files and orders nothing by itself.</p></div>
  <dl class="rd-stats"><div><dt>Read since 20:00</dt><dd>47<small>results and documents</small></dd></div><div><dt>Values extracted</dt><dd>412</dd></div><div><dt>Need a human check</dt><dd class="${toCheck?'rd-w':''}">${toCheck}</dd></div><div><dt>Time saved</dt><dd>1 h 50<small>min, est.</small></dd></div></dl>
  <button class="btn rd-howb" data-rd-how aria-expanded="${rdHow}" aria-controls="rdHow">${ic('eye',16)}How it reads${ic('chevd',14)}</button></section>
 <div class="card rd-how" id="rdHow" ${rdHow?'':'hidden'}><ol class="rd-steps">
  <li><span class="rd-si">${ic('scan',18)}</span><b>Scans and images</b><span>OCR and a layout model find text, tables, stamps and handwriting. Every value gets a confidence.</span></li>
  <li><span class="rd-si">${smono('LAB',22)}</span><b>Lab feeds</b><span>Uses the lab’s own coded values (LOINC, UCUM units) when present. Nothing is re-typed.</span></li>
  <li><span class="rd-si">${ic('spark',18)}</span><b>MedGemma 2</b><span>Interprets against the patient’s own chart and drafts next steps, each with a source. Runs on hospital servers.</span></li>
  <li><span class="rd-si">${ic('ruler',18)}</span><b>Rules</b><span>Reference ranges, unit conversion, QTc from the device, A–a gradient, interactions. Computed, never guessed.</span></li>
  <li><span class="rd-si">${ic('user',18)}</span><b>You</b><span>Under 0.90 confidence a person checks. Nothing is filed, sent or ordered without your click or PIN.</span></li></ol>
  <span class="note">It sees only what you can see. Every read is in the audit log with the model, prompt version, inputs and who approved.</span></div>
 <div class="rd-wrap">${queueHtml()}
  <section class="card rd-doc" aria-label="Source document: ${esc(q.title)}">
   <header class="rd-dh">${smono(q.sys,28)}<span class="rd-dht"><b>${q.title}</b><small>${q.pt}</small></span><button class="icon-btn ghost" data-launch="${q.open}" aria-label="Open the original in ${q.open}">${ic('ext',16)}</button></header>
   <div class="rd-src">${q.src}</div>
   <div class="rd-desk" tabindex="-1">${q.doc()}</div>
   <footer class="rd-df">${ic('eye',14)}<span>${q.fields.length} values highlighted. Hover or focus one to see where it went.${q.other?' Italian original, values kept as written.':''}</span></footer></section>
  <div class="rd-side">${q.other?`<div class="rd-other">${ic('lock',16)}<span>Another team’s patient. You can read this, not act on it: the reader drafts a note to his team instead.</span></div>`:''}
   ${fieldsHtml(i)}
   <section class="card rd-cmp" aria-labelledby="rdCmH"><header class="ch"><span class="cat" id="rdCmH">${ic('chart',17)}Compared with this patient</span><span class="time">own baseline</span></header>${q.cmp()}</section>
   <section class="card ai rd-mean" aria-labelledby="rdMnH"><header class="ch"><span class="cat" id="rdMnH">${ic('spark',17)}What this means</span><span class="time">AI draft</span></header>
    <ul>${q.mean.map(m=>`<li>${m}</li>`).join('')}</ul>
    <ol class="rd-srcs" aria-label="Sources">${q.srcs.map((s,k)=>`<li><span class="cite">${k+1}</span>${s}</li>`).join('')}</ol>
    ${aiFoot({id:'rd'+i,info:true,chip:'AI reading · draft, needs review · not in the chart',model:q.auto?'none':'used',src:q.srcs.length,conf:q.conf||(q.fields.some(f=>f.c<.9)&&checksLeft(i)?'mod':'high'),confWhy:q.confWhy?q.confWhy:checksLeft(i)?`${plural(checksLeft(i),'value')} under 0.90 need a person`:'values coded or checked',ver:'MedGemma 2 27B · prompt reader-v14 · OCR and layout model v3 · bundle 2026.12-r3'})}</section>
   ${nextHtml(i)}${fileHtml(i)}</div></div>
 <p class="sample">Sample documents for a mock-up. No real patients, hospitals or letters.</p>`};

/* ── re-render, keeping the page and document scroll, and focus ── */
function rdRender(focus,keep=true){const sc=$('#scroller'),y=sc.scrollTop,dk=document.querySelector('.rd-desk'),dy=dk?dk.scrollTop:0,ql=document.querySelector('.rd-ql'),qx=ql?ql.scrollLeft:0,qy=ql?ql.scrollTop:0;
 go('reader');if(keep){sc.scrollTop=y;const d2=document.querySelector('.rd-desk');if(d2)d2.scrollTop=dy}const q2=document.querySelector('.rd-ql');if(q2){q2.scrollLeft=qx;q2.scrollTop=qy}
 if(focus){const el=document.querySelector(focus);if(el)el.focus({preventScroll:true})}}

/* ── two-way highlight linking ── */
function link(n,on){document.querySelectorAll(`[data-rd-hl="${n}"],[data-rd-f="${n}"]`).forEach(e=>e.classList.toggle('rd-on',on))}
function hot(n){if(n===rdHot)return;if(rdHot)link(rdHot,false);rdHot=n;if(n)link(n,true)}
const keyOf=t=>{const e=t&&t.closest&&t.closest('[data-rd-hl],[data-rd-f]');return e?(e.dataset.rdHl||e.dataset.rdF):null};
document.addEventListener('mouseover',e=>{if(cur!=='reader')return;const n=keyOf(e.target);if(n||!document.activeElement||!keyOf(document.activeElement))hot(n)});
document.addEventListener('focusin',e=>{if(cur!=='reader')return;hot(keyOf(e.target))});
const reduce=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
function flash(el){el.classList.remove('rd-flash');void el.offsetWidth;el.classList.add('rd-flash')}
function showInDoc(n){const el=document.querySelector(`.rd-desk [data-rd-hl="${n}"]`),dk=document.querySelector('.rd-desk');if(!el||!dk)return;
 const r=el.getBoundingClientRect(),d=dk.getBoundingClientRect();dk.scrollTo({top:dk.scrollTop+r.top-d.top-d.height/2+r.height/2,behavior:reduce()?'auto':'smooth'});
 if(innerWidth<=1180){const sc=$('#scroller'),s=sc.getBoundingClientRect();if(d.top<s.top||d.bottom>s.bottom)sc.scrollTo({top:sc.scrollTop+d.top-s.top-60,behavior:reduce()?'auto':'smooth'})}
 flash(el)}

/* ── dialogs: PIN for anything that signs; editing a draft ── */
function pinDialog(k){const d=RQ[rdSel].drafts[k],txt=rdS[rdSel].edit[k]||d.txt;
 openDialog(`<span class="ailbl">${ic('spark',15)}Drafted by the Results reader · ${esc(RQ[rdSel].who)}, Bed ${RQ[rdSel].bed}</span><h2>Sign this order</h2>
  <div class="orderline">${ic('pill',18)}<span>${esc(txt)}</span></div><p>${d.gate}. Checked against allergies, kidney function and current medicines before it reaches you.</p>
  <label class="field">Sign with your PIN<input type="password" inputmode="numeric" autocomplete="off" placeholder="4–6 digits" id="rdpin" maxlength="6" aria-describedby="rdpinerr"></label><span id="rdpinerr" role="alert" class="rd-err"></span>
  <div class="dacts"><button class="btn" data-close>Cancel</button><button class="btn pri" data-rd-pinok="${k}">${ic('lock',15)}Sign</button></div>`,'Sign order')}
function editDialog(k){const d=RQ[rdSel].drafts[k],txt=rdS[rdSel].edit[k]||d.txt;
 const dl=openDialog(`<span class="ailbl">${ic('spark',15)}Draft · ${esc(RQ[rdSel].who)}, Bed ${RQ[rdSel].bed}</span><h2>Edit next step</h2>
  <label class="field">Text<textarea id="rdedtxt" class="rd-ta" rows="4">${esc(txt)}</textarea></label><p>${d.gate}. Your edit is kept with the original in the audit log.</p>
  <div class="dacts"><button class="btn" data-close>Cancel</button><button class="btn pri" data-rd-edok="${k}">Save edit</button></div>`,'Edit draft');
 const ta=dl.querySelector('#rdedtxt');ta.focus();ta.setSelectionRange(ta.value.length,ta.value.length)}
function rdDecide(k,mode){const q=RQ[rdSel],d=q.drafts[k],i=rdSel,txt=rdS[i].edit[k]||d.txt;
 decideDialog({mode,risk:d.risk||'med',lbl:`Results reader · ${q.who}, Bed ${q.bed}`,title:txt,ev:q.mean.join('<br>'),srcs:q.srcs,conf:'',draft:mode==='approve'?txt:null,
  onDone:x=>{if(mode==='approve'){if(x.edited&&x.edited!==d.txt)rdS[i].edit[k]=x.edited;rdSel=i;approve(k)}else{rdS[i].rj[k]={at:nowT(),why:x.why};rdRender();toast('Rejected · nothing sent · your reason is shown to the next reader')}}})}
function approve(k){const d=RQ[rdSel].drafts[k];rdS[rdSel].dr[k]={at:nowT()};rdRender(`[data-rd-ap]`)||0;
 if(!document.querySelector('[data-rd-ap]'))document.querySelector('[data-rd-file]')?.focus({preventScroll:true});toast(d.toast)}

document.addEventListener('corsia:dis',e=>{if(cur==='reader'&&String(e.detail).startsWith('rd'))rdRender()});

/* ── events ── */
document.addEventListener('click',e=>{if(cur!=='reader')return;const t=e.target.closest('button,[data-rd-hl]');if(!t)return;const D=t.dataset;
 if(D.rdSel!==undefined){const n=+D.rdSel;if(n!==rdSel){rdSel=n;rdEdit=null;rdHot=null;rdRender(`[data-rd-sel="${n}"]`,innerWidth>860);if(innerWidth>860)$('#scroller').scrollTop=Math.min($('#scroller').scrollTop,document.querySelector('.rd-wrap').offsetTop-12)}return}
 if(D.rdFilt){rdFilt=D.rdFilt;rdRender(`[data-rd-filt="${rdFilt}"]`);return}
 if(t.hasAttribute('data-rd-how')){rdHow=!rdHow;t.setAttribute('aria-expanded',rdHow);$('#rdHow').hidden=!rdHow;return}
 if(D.rdF){showInDoc(D.rdF);return}
 if(D.rdHl){const r=document.querySelector(`[data-rd-f="${D.rdHl}"]`);if(r){r.scrollIntoView({block:'nearest',behavior:reduce()?'auto':'smooth'});flash(r.closest('.rd-fr'))}return}
 if(D.rdOk){const f=RQ[rdSel].fields.find(x=>x.n===+D.rdOk);rdS[rdSel].chk[f.n]={at:nowT()};rdRender(`[data-rd-ok],[data-rd-file]`);toast(`Value ${f.n} confirmed as ${f.v} · logged`);return}
 if(D.rdFix){rdEdit=+D.rdFix;rdRender(`[data-rd-in="${rdEdit}"]`);return}
 if(D.rdCancel){rdEdit=null;rdRender(`[data-rd-fix="${D.rdCancel}"]`);return}
 if(D.rdSave){const n=+D.rdSave,inp=document.querySelector(`[data-rd-in="${n}"]`),v=inp.value.trim();if(!v){inp.focus();return}
  rdS[rdSel].chk[n]={at:nowT(),val:v};rdEdit=null;rdRender(`[data-rd-ok],[data-rd-file]`);toast(`Value ${n} corrected to ${v} · logged for the reading-quality review`);return}
 if(D.rdUndo){delete rdS[rdSel].chk[+D.rdUndo];rdRender(`[data-rd-ok="${D.rdUndo}"]`);return}
 if(D.rdAp!==undefined){rdDecide(+D.rdAp,'approve');return}
 if(D.rdEd!==undefined){editDialog(+D.rdEd);return}
 if(D.rdRj!==undefined){rdDecide(+D.rdRj,'reject');return}
 if(D.rdUnrj!==undefined){delete rdS[rdSel].rj[+D.rdUnrj];rdRender(`[data-rd-rj="${D.rdUnrj}"]`);return}
 if(D.rdPinok!==undefined){const pin=$('#rdpin');if(!/^\d{4,6}$/.test(pin.value)){pin.setAttribute('aria-invalid','true');pin.classList.add('rd-bad');$('#rdpinerr').textContent='Enter your 4 to 6 digit PIN.';pin.focus();pin.oninput=()=>{pin.removeAttribute('aria-invalid');pin.classList.remove('rd-bad');$('#rdpinerr').textContent=''};return}
  closeDialog(false);approve(+D.rdPinok);return}
 if(D.rdEdok!==undefined){const k=+D.rdEdok,v=$('#rdedtxt').value.trim();if(!v){$('#rdedtxt').focus();return}if(v!==RQ[rdSel].drafts[k].txt)rdS[rdSel].edit[k]=v;closeDialog(false);rdRender(`[data-rd-ap="${k}"]`);toast('Draft updated · still waiting for your approval');return}
 if(t.hasAttribute('data-rd-file')){const left=checksLeft(rdSel);if(left){toast(`Check ${plural(left,'highlighted value')} first`);const b=document.querySelector('[data-rd-ok]');if(b){b.focus({preventScroll:true});b.scrollIntoView({block:'center',behavior:reduce()?'auto':'smooth'})}return}
  const i0=rdSel,q0=RQ[i0];decideDialog({mode:'approve',risk:'med',lbl:`Results reader · ${q0.who}, Bed ${q0.bed}`,title:q0.other?'Send the extracted values to his team':'File the extracted values to the chart',ev:`${esc(q0.fileN)}, each checked against the source document.`,srcs:[q0.src],conf:'',
   onDone:()=>{rdSel=i0;rdS[i0].filed={at:nowT()};rdRender('.rd-filed');document.querySelector('.rd-file')?.setAttribute('tabindex','-1');document.querySelector('.rd-file')?.focus({preventScroll:true});
  toast(q0.other?'Sent to Team B’s inbox as structured results · they file it · logged':'Filed to the chart with your PIN · logged')}});return}
});
document.addEventListener('keydown',e=>{if(cur!=='reader')return;const t=e.target;
 if(t.dataset&&t.dataset.rdIn&&(e.key==='Enter'||e.key==='Escape')){e.preventDefault();(document.querySelector(e.key==='Enter'?`[data-rd-save="${t.dataset.rdIn}"]`:`[data-rd-cancel="${t.dataset.rdIn}"]`)).click();return}
 if(t.dataset&&t.dataset.rdHl&&(e.key==='Enter'||e.key===' ')){e.preventDefault();const r=document.querySelector(`[data-rd-f="${t.dataset.rdHl}"]`);if(r){r.focus();r.scrollIntoView({block:'nearest'})}return}
 if(t.dataset&&t.dataset.rdFilt&&['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();const ks=['all','you','read'],d=(e.key==='ArrowRight'||e.key==='ArrowDown')?1:-1;
  rdFilt=ks[(ks.indexOf(t.dataset.rdFilt)+d+3)%3];rdRender(`[data-rd-filt="${rdFilt}"]`);return}
 if(e.key==='Enter'&&t.id==='rdpin'){e.preventDefault();document.querySelector('[data-rd-pinok]')?.click()}});
}
