/* Red flags: map filter, detail-card box and Insights cards. Flags are computed by scrapers/build_flags.py ("fl" on each work).
   Uses globals from index.html and insights.js (state, current, t, tf, num, money, esc, $, groupBy, barRows, flagRows, median). */
const RF_CODES=['sb','sd','dm','hi','lo'];
const RSTR={
 en:{rf:'Red flags',rf_any:'Any red flag',
  rf_sb:'Single bid',rf_sb_why:'Only one bid was received on an open or limited tender. It can mean a small market or little interest, but it is also a common sign that competition was restricted.',
  rf_sd:'Many awards on one day',rf_sd_why:'This contractor got 5 or more awards from the same office on the same day. Tie-breaks among identical bids can cause this, and so can a large job split into smaller packages.',
  rf_dm:'Dominant contractor',rf_dm_why:'This contractor holds {p}% of the contract value awarded by this office (offices with at least 20 priced contracts).',
  rf_hi:'Price over twice the plan',rf_hi_why:'The contract price is more than twice the estimate in the annual procurement plan. Often a typo in the plan or the award, or a package that grew. Check the e-GP page.',
  rf_lo:'Price under half the plan',rf_lo_why:'The contract price is less than half the planned estimate. Often a typo or a package split into parts. Very low prices can also mean work that is hard to finish.',
  rf_box:'Red flags',rf_boxNote:'A red flag is a lead to check, not proof of wrongdoing.',
  rf_sum:'Red flags',rf_sumSub:'Works that match a warning sign used in procurement monitoring. Tap a row to show those works on the map.',
  rf_sumStat:'{n} of {m} works ({p}%) have at least one red flag, worth {v}. {k} have two or more.',
  rf_two:'Works with two or more flags',
  rf_price:'Prices set at a fixed share of the estimate',rf_priceSub:'Contract price compared with the estimate in the annual procurement plan.',
  rf_priceStat:'{p}% of contracts with a planned estimate are priced at exactly 90%, 95% or 100% of it.',
  rf_at95:'Exactly 95%',rf_at90:'Exactly 90%',rf_at100:'Exactly 100%',rf_other:'Any other price',rf_medBids:'median {n} bids',
  rf_priceNote:'When many bidders quote the same price, the winner is decided by a tie-break, not by price. Contracts at exactly 100% of the estimate with a single bid ({n} here) had no price competition at all.',
  rf_idle:'Planned but never tendered',rf_idleSub:'Open and limited-tender packages in annual procurement plans whose financial year ended at least six months ago, with no matching tender found.',
  rf_idleStat:'{n} packages planned at {v} have no tender on record.',
  rf_idleNote:'A missing match can also mean the tender used a different package number, came from another office, or was not on e-GP. Treat these as leads.',
  rf_loading:'Loading…',rf_pkgs:'packages'},
 bn:{rf:'সতর্ক সংকেত',rf_any:'যেকোনো সতর্ক সংকেত',
  rf_sb:'একক দরপত্র',rf_sb_why:'উন্মুক্ত বা সীমিত দরপত্রে মাত্র একটি দরপত্র জমা পড়েছে। ছোট বাজার বা কম আগ্রহের কারণে এমন হতে পারে, তবে এটি প্রতিযোগিতা সীমিত হওয়ারও একটি পরিচিত লক্ষণ।',
  rf_sd:'একই দিনে অনেক কার্যাদেশ',rf_sd_why:'এই ঠিকাদার একই অফিস থেকে একই দিনে ৫ বা ততোধিক কার্যাদেশ পেয়েছেন। একই দরের দরপত্রের মধ্যে নিষ্পত্তি, অথবা বড় কাজকে ছোট প্যাকেজে ভাগ করার কারণে এমন হতে পারে।',
  rf_dm:'প্রভাবশালী ঠিকাদার',rf_dm_why:'এই অফিসের দেওয়া চুক্তিমূল্যের {p}% এই ঠিকাদারের হাতে (অন্তত ২০টি মূল্যসহ চুক্তি থাকা অফিস)।',
  rf_hi:'পরিকল্পনার দ্বিগুণের বেশি দাম',rf_hi_why:'চুক্তিমূল্য বার্ষিক ক্রয় পরিকল্পনার প্রাক্কলনের দ্বিগুণের বেশি। প্রায়ই পরিকল্পনা বা কার্যাদেশে টাইপের ভুল, অথবা প্যাকেজ বড় হয়েছে। ই-জিপি পাতা দেখুন।',
  rf_lo:'পরিকল্পনার অর্ধেকের কম দাম',rf_lo_why:'চুক্তিমূল্য পরিকল্পিত প্রাক্কলনের অর্ধেকের কম। প্রায়ই টাইপের ভুল বা প্যাকেজ ভাগ হওয়ার কারণে। খুব কম দাম কাজ শেষ করা কঠিন হওয়ারও ইঙ্গিত হতে পারে।',
  rf_box:'সতর্ক সংকেত',rf_boxNote:'সতর্ক সংকেত যাচাইয়ের সূত্র, অনিয়মের প্রমাণ নয়।',
  rf_sum:'সতর্ক সংকেত',rf_sumSub:'ক্রয় তদারকিতে ব্যবহৃত সতর্ক লক্ষণের সাথে মেলে এমন কাজ। ম্যাপে দেখতে সারিতে চাপুন।',
  rf_sumStat:'{m} টি কাজের মধ্যে {n} টিতে ({p}%) অন্তত একটি সতর্ক সংকেত আছে, মূল্য {v}। {k} টিতে দুই বা ততোধিক।',
  rf_two:'দুই বা ততোধিক সংকেতযুক্ত কাজ',
  rf_price:'প্রাক্কলনের নির্দিষ্ট অংশে দাম',rf_priceSub:'বার্ষিক ক্রয় পরিকল্পনার প্রাক্কলনের তুলনায় চুক্তিমূল্য।',
  rf_priceStat:'পরিকল্পিত প্রাক্কলন জানা চুক্তির {p}% এর দাম প্রাক্কলনের ঠিক ৯০%, ৯৫% বা ১০০%।',
  rf_at95:'ঠিক ৯৫%',rf_at90:'ঠিক ৯০%',rf_at100:'ঠিক ১০০%',rf_other:'অন্য যেকোনো দাম',rf_medBids:'মধ্যম {n} টি দরপত্র',
  rf_priceNote:'অনেক দরদাতা একই দাম দিলে বিজয়ী দামের ভিত্তিতে নয়, অন্য উপায়ে নির্ধারিত হয়। একক দরপত্রে প্রাক্কলনের ঠিক ১০০% দামের চুক্তিতে ({n} টি) কোনো দামের প্রতিযোগিতাই হয়নি।',
  rf_idle:'পরিকল্পিত, কিন্তু দরপত্র হয়নি',rf_idleSub:'বার্ষিক ক্রয় পরিকল্পনার উন্মুক্ত ও সীমিত দরপত্রের প্যাকেজ, যাদের অর্থবছর অন্তত ছয় মাস আগে শেষ হয়েছে, কিন্তু মিলে যাওয়া দরপত্র পাওয়া যায়নি।',
  rf_idleStat:'{v} প্রাক্কলিত {n} টি প্যাকেজের কোনো দরপত্রের রেকর্ড নেই।',
  rf_idleNote:'মিল না পাওয়ার অর্থ এটাও হতে পারে যে দরপত্রে ভিন্ন প্যাকেজ নম্বর ছিল, অন্য অফিস থেকে এসেছে, বা ই-জিপিতে ছিল না। এগুলো যাচাইয়ের সূত্র।',
  rf_loading:'লোড হচ্ছে…',rf_pkgs:'প্যাকেজ'}
};
Object.assign(I18N.en,RSTR.en);Object.assign(I18N.bn,RSTR.bn);

/* the flag filter: '' (off), 'any', or one code */
state.flag='';
const hasFlag=w=>!state.flag||(w.fl&&(state.flag==='any'||w.fl.includes(state.flag)));
const rfWhy=(w,c)=>c==='dm'?tf('rf_dm_why',{p:num(100*(w.dms||0))}):t('rf_'+c+'_why');
function flagBox(w){
  if(!w.fl||!w.fl.length)return '';
  return `<div class="rf"><b>⚑ ${t('rf_box')}</b>${w.fl.map(c=>`<p><strong>${t('rf_'+c)}.</strong> ${esc(rfWhy(w,c))}</p>`).join('')}<small>${t('rf_boxNote')} <a href="${REPORT_URL}" target="_blank" rel="noopener">${t('report')}</a></small></div>`;
}
function flagChip(){
  const on=!!state.flag,lab=state.flag&&state.flag!=='any'?t('rf')+': '+t('rf_'+state.flag)+' ✕':t('rf');
  return `<button class="chip tool rfchip" id="rfopen" aria-pressed="${on}">⚑ ${lab}</button>`;
}

/* plan packages never tendered, loaded when first needed */
let IDLE=null,idleLoading=false;
function loadIdle(){if(IDLE||idleLoading)return;idleLoading=true;
  fetch('data/flags.json').then(r=>r.json()).then(d=>{IDLE=d.idle_plans||[];if($('insights').classList.contains('open')){const y=$('ibody').scrollTop;renderInsights();$('ibody').scrollTop=y}}).catch(()=>{IDLE=[]})}

function redFlagCards(L){
  // the summary counts ignore the flag filter itself, so the rows still show every flag type
  const base=state.flag?compute(true):L;
  const fl=base.filter(w=>w.fl),two=fl.filter(w=>w.fl.length>=2).sort((a,b)=>b.fl.length-a.fl.length||(b.v||0)-(a.v||0));
  const rows=[{key:'any',n:fl.length,v:fl.reduce((a,w)=>a+(w.v||0),0)},...RF_CODES.map(c=>{const it=base.filter(w=>w.fl&&w.fl.includes(c));return {key:c,n:it.length,v:it.reduce((a,w)=>a+(w.v||0),0)}})];
  const flv=rows[0].v;
  const rowHtml=rows.map(g=>`<button class="brow" data-act="rflag" data-key="${g.key}" aria-pressed="${state.flag===g.key}"><span class="nm">${g.key==='any'?t('rf_any'):t('rf_'+g.key)}</span>
    <span class="track" data-tip="${esc(g.key==='any'?t('rf_any'):t('rf_'+g.key))}: ${num(g.n)} ${t('works')} · ${money(g.v)||'—'}"><i style="width:${Math.max(.5,100*g.n/Math.max(1,base.length))}%;background:#c0392b;border-radius:0 4px 4px 0"></i></span>
    <span class="vl">${num(g.n)}<small>${money(g.v)||'—'}</small></span></button>`).join('');
  // price at a fixed share of the plan estimate
  const pr=base.filter(w=>w.v&&w.es).map(w=>(w._r=w.v/w.es,w)),at=x=>w=>Math.abs(w._r-x)<=5e-4;
  const g95=pr.filter(at(.95)),g90=pr.filter(at(.90)),g100=pr.filter(at(1)),fixed=g95.length+g90.length+g100.length;
  const bidsMed=a=>{const b=a.filter(w=>w.br).map(w=>w.br);return b.length?tf('rf_medBids',{n:num(median(b))}):''};
  const pg=[{key:t('rf_at95'),it:g95},{key:t('rf_at90'),it:g90},{key:t('rf_at100'),it:g100},{key:t('rf_other'),it:pr.filter(w=>!at(.95)(w)&&!at(.90)(w)&&!at(1)(w))}]
    .map(g=>({key:g.key,n:g.it.length,v:g.it.reduce((a,w)=>a+w.v,0),meth:groupBy(g.it,w=>w.m||'—').sort((a,b)=>b.n-a.n).slice(0,2).map(m=>m.key+' '+num(m.n)).join(', '),bids:bidsMed(g.it)}));
  const pmax=Math.max(1,...pg.map(g=>g.n));
  const priceRows=pg.map(g=>`<div class="brow"><span class="nm">${esc(g.key)}<small>${esc(g.meth)}</small></span><span class="track" data-tip="${esc(g.key)}: ${num(g.n)} ${t('i_contracts')} · ${money(g.v)}"><i style="width:${Math.max(.5,100*g.n/pmax)}%;border-radius:0 4px 4px 0"></i></span><span class="vl">${num(g.n)}<small>${esc(g.bids)}</small></span></div>`).join('');
  const full1=g100.filter(w=>w.br===1).length;
  // plans never tendered, filtered by agency and year range
  loadIdle();
  const idle=IDLE?IDLE.filter(p=>(!state.agency.size||state.agency.has(p.a))&&(()=>{const y=+p.fy.slice(0,4)+1;return y>=state.y0&&y<=state.y1})()):null;
  const idleHtml=!idle?`<p class="sub">${t('rf_loading')}</p>`:!idle.length?`<div class="sub">${t('i_none')}</div>`:
    `<p class="stat">${tf('rf_idleStat',{n:`<b>${num(idle.length)}</b>`,v:money(idle.reduce((a,p)=>a+(p.es||0),0))})}</p>
     ${barRows(groupBy(idle.map(p=>({...p,v:p.es})),p=>p.a).sort((a,b)=>b.v-a.v),{label:g=>t('a_'+g.key).split(' (')[0],unit:t('rf_pkgs')})}
     ${idle.slice(0,6).map(p=>`<div class="flag"><b>${esc(p.t)}</b><span>${esc(p.fy)} · ${esc(p.o)} · ${money(p.es)} · ${esc(p.m)} · ${esc(p.pk)}</span></div>`).join('')}
     ${idle.length>6?`<div class="sub" style="margin-top:6px">${tf('i_more',{n:num(idle.length-6)})}</div>`:''}`;
  const meta=w=>`${esc(w.u||t('district'))}${w.c?' · '+esc(w.c):''}${w.v?' · '+money(w.v):''}`;
  return `<div class="card wide rfcard"><h3>⚑ ${t('rf_sum')}</h3><p class="sub">${t('rf_sumSub')}</p>
    <p class="stat">${tf('rf_sumStat',{n:`<b>${num(fl.length)}</b>`,m:num(base.length),p:num(100*fl.length/(base.length||1)),v:money(flv)||'—',k:num(two.length)})}</p>${rowHtml}
    <h3 style="font-size:14px;margin-top:14px">${t('rf_two')} (${num(two.length)})</h3>
    ${flagRows(two,w=>`<em>${w.fl.map(c=>t('rf_'+c)).join(' · ')}</em> · ${meta(w)}`,6)}</div>
   <div class="card"><h3>${t('rf_price')}</h3><p class="sub">${t('rf_priceSub')}</p>
    <p class="stat">${pr.length?tf('rf_priceStat',{p:`<b>${num(100*fixed/pr.length)}</b>`}):t('i_none')}</p>${pr.length?priceRows:''}
    <div class="caveat">${tf('rf_priceNote',{n:num(full1)})}</div></div>
   <div class="card"><h3>${t('rf_idle')}</h3><p class="sub">${t('rf_idleSub')}</p>${idleHtml}<div class="caveat">${t('rf_idleNote')}</div></div>`;
}
