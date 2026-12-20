{
/* ───────── AI agents hub: what each agent is for ─────────
   Agents need a hospital data source before they can read or draft anything. None is connected
   in this version, so every agent is off and its switch is disabled. The descriptions say what an agent does. */
Object.assign(I,{
 home:'<path d="M4 11.2 12 4.5l8 6.7M6.5 9.3v10.2h11V9.3"/><path d="M10 19.5v-4.8h4v4.8"/>',
 tag:'<path d="M3.5 12.6V4.5h8.1l8.9 8.9-8 8z"/><circle cx="8" cy="9" r="1.4"/>',
 search2:'<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5M8.5 11h5"/>'
});

const AGENTS=[
 {id:'sepsis',n:'Sepsis sentinel',icon:'pulse',c:'var(--s5)',m:'Watches vital signs and results for early signs of sepsis and drafts a review for the doctor.'},
 {id:'results',n:'Results reader',icon:'flask',c:'var(--s3)',m:'Reads each new result and explains what changed against the patient’s own earlier values.'},
 {id:'night',n:'Night watch',icon:'moon',c:'var(--s7)',m:'Watches the patients you name at handover overnight and alerts the on-call doctor when your limits are crossed.'},
 {id:'discharge',n:'Discharge planner',icon:'home',c:'var(--s1)',m:'Drafts discharge letters and prescriptions for a doctor to check and sign.'},
 {id:'med',n:'Medicine safety',icon:'pill',c:'var(--s2)',m:'Checks orders for allergies, interactions and kidney doses before a pharmacist reviews them.'},
 {id:'imaging',n:'Imaging follow-up',icon:'image',c:'var(--s7)',m:'Keeps a list of imaging findings that need follow-up, so none are lost after discharge.'},
 {id:'scribe',n:'Ambient scribe',icon:'mic',c:'var(--s1)',m:'Drafts the ward-round note from the conversation, only with the patient’s consent.'},
 {id:'coding',n:'Coding',icon:'tag',c:'var(--agent-grey)',m:'Suggests diagnosis codes for discharge summaries. Coders confirm them.'},
 {id:'bedflow',n:'Bed flow',icon:'bed',c:'var(--s3)',m:'Estimates likely discharges and what is holding each one up.'},
 {id:'trial',n:'Trial matcher',icon:'search2',c:'var(--s5)',m:'Screens patients against the hospital’s open trials for a researcher to review.'},
 {id:'handover',n:'Handover writer',icon:'handover',c:'var(--s2)',m:'Drafts the shift handover from the day’s notes, results and open tasks.'}
];
const NEVER=[['Sign anything','A signature is always a person'],['Prescribe or order','Agents may draft orders; they never place them'],['Discharge a patient','They may prepare the discharge; a doctor decides it'],['Save to the patient record','Only work a person has signed is saved'],['See more than you can','Agents work with your access, never more']];

const tile=a=>`<span class="hub-ico" style="--c:${a.c}" aria-hidden="true">${ic(a.icon,19)}</span>`;
const agentCard=a=>`<article class="card hub-agent" aria-labelledby="hubA-${a.id}">
  <div class="hub-ah">${tile(a)}<div class="hub-an"><b id="hubA-${a.id}">${esc(a.n)}</b><p>${esc(a.m)}</p></div></div>
  <div class="hub-af"><span class="chip warn"><span class="d"></span>Needs a data source</span>
   <span class="hub-off"><span class="note" aria-hidden="true">Off</span><button class="sw" role="switch" aria-checked="false" disabled aria-label="${esc(a.n)}: off. Needs a data source"></button></span></div>
 </article>`;

V.agents=()=>`<section class="hub-hero" aria-labelledby="hubH">
  <div class="hub-top"><span class="hub-orb" aria-hidden="true">${ic('bot',28)}</span>
   <div class="hub-tt"><h2 id="hubH">AI agents</h2><p>Agents read, check and draft. People decide. Each one needs a hospital data source before it can do anything, so all of them are off.</p></div>
   <div class="hub-acts">${toSettings('Connect a data source')}</div></div>
 </section>
 <div class="hub-sec"><h3 class="sec">Agents</h3><span class="note">${AGENTS.length} agent types · all off</span></div>
 <div class="hub-roster">${AGENTS.map(agentCard).join('')}</div>
 <div class="hub-sec"><h3 class="sec">Guardrails</h3><span class="note">Rules for every agent, whatever it is set to do</span></div>
 <div class="grid">
  <article class="card w2"><div class="hub-never"><span class="hub-nl">Never allowed for any agent</span><ul>${NEVER.map(([n,d])=>`<li><span class="hub-x" aria-hidden="true">${ic('x',12)}</span><span><b>${n}</b><small>${d}</small></span></li>`).join('')}</ul></div></article>
  <article class="card"><div class="hub-see">${ic('scale',18)}<span><b>AI suggests, people decide.</b> Rules calculate scores and checks, the AI drafts, and a qualified person reads, checks and signs.</span></div>
   <div class="acts" style="margin-top:auto"><button class="btn" data-howdec>${ic('scale',16)}How decisions work</button></div></article>
 </div>`;
}
