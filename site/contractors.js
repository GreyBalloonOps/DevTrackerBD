/* Contractor profile: a summary shown above a contractor's works, and the sortable contractor list in Insights.
   A contractor is every work whose awarded name gives the same key (ckey in index.html: capitals, no "M/S", no punctuation).
   The profile always covers all of the contractor's works in the data, whatever filters are set.
   Uses globals from index.html, insights.js and redflags.js (state, WORKS, DATA, t, tf, num, money, esc, $, groupBy, daysBetween, span, RF_CODES). */
const CSTR={
 en:{cp_profile:'Contractor profile',cp_close:'Close',cp_works:'Works',cp_value:'Contract value',cp_active:'Active',cp_offices:'Offices',
  cp_scope:'All {n} works on record in this district. The list below follows your filters.',
  cp_names:'Also written',cp_ids:'This name appears with {n} e-GP registration numbers, so it may cover more than one firm.',
  cp_jv:'This is a joint venture. Works the partners won on their own are listed under their own names.',
  cp_byYear:'Value by year of award',
  cp_office:'Main office',cp_officeV:'{p}% of their works ({n} of {m})',cp_where:'Where',cp_kinds:'Type of work',
  cp_comp:'Competition',cp_compV:'{p}% of their tenders had no other bidder ({n} of {m}). All contractors: {a}%.',
  cp_rt:'After failed rounds',cp_rtV:'{n} works won on a second or later tender, {k} of them on a third or later.',
  cp_load:'Workload',cp_loadV:'Up to {n} contracts at once ({d}), counting from award to planned completion. {o} open now.',
  cp_done:'Delivery',cp_doneV:'{n} of {m} completed works with both dates finished over 30 days late.',cp_term:'{n} contracts terminated.',
  cp_flags:'Red flags',cp_flagsV:'{n} of {m} works carry a red flag. Tap one to list them.',
  cp_note:'Counts come from e-GP records and name matching. Completion records are missing for most agencies, so workload and delivery are rough. These are leads to check, not findings about the contractor.',
  cl_sort:'Sort by',cl_v:'Value',cl_n:'Works',cl_sb:'Single bid',cl_off:'One office',cl_rt:'Re-tender wins',
  cl_sbSub:'Share of a contractor\'s tenders with no other bidder. Contractors with at least 10 tenders that have a bid count.',
  cl_offSub:'Share of a contractor\'s works that come from a single office. Contractors with at least 10 works. Agencies with only one office in the district (DPHE, Education Engineering) always give 100%.',
  cl_rtSub:'Works won on a second or later tender for the same work.',
  cl_more:'Show more',cl_works:'works',cl_of:'of'},
 bn:{cp_profile:'ঠিকাদারের বিবরণ',cp_close:'বন্ধ',cp_works:'কাজ',cp_value:'চুক্তিমূল্য',cp_active:'সক্রিয়',cp_offices:'দপ্তর',
  cp_scope:'এই জেলায় রেকর্ডে থাকা মোট {n} টি কাজ। নিচের তালিকা আপনার ফিল্টার অনুযায়ী।',
  cp_names:'অন্য বানান',cp_ids:'এই নামে {n} টি ই-জিপি নিবন্ধন নম্বর আছে, তাই এটি একাধিক প্রতিষ্ঠান হতে পারে।',
  cp_jv:'এটি একটি যৌথ উদ্যোগ (জেভি)। অংশীদারদের একক কাজ তাদের নিজ নিজ নামে আছে।',
  cp_byYear:'কার্যাদেশের বছর অনুযায়ী মূল্য',
  cp_office:'প্রধান দপ্তর',cp_officeV:'তাদের কাজের {p}% ({m} এর মধ্যে {n})',cp_where:'কোথায়',cp_kinds:'কাজের ধরন',
  cp_comp:'প্রতিযোগিতা',cp_compV:'তাদের {p}% দরপত্রে অন্য কোনো দরদাতা ছিল না ({m} এর মধ্যে {n})। সব ঠিকাদার: {a}%।',
  cp_rt:'ব্যর্থ দরপত্রের পর',cp_rtV:'{n} টি কাজ দ্বিতীয় বা পরের দরপত্রে পাওয়া, এর {k} টি তৃতীয় বা পরের দরপত্রে।',
  cp_load:'কাজের চাপ',cp_loadV:'একসাথে সর্বোচ্চ {n} টি চুক্তি ({d}), কার্যাদেশ থেকে পরিকল্পিত সমাপ্তি পর্যন্ত ধরে। এখন চলমান {o} টি।',
  cp_done:'কাজ শেষ করা',cp_doneV:'দুই তারিখ জানা {m} টি সম্পন্ন কাজের {n} টি ৩০ দিনের বেশি দেরিতে শেষ হয়েছে।',cp_term:'{n} টি চুক্তি বাতিল (টার্মিনেট) হয়েছে।',
  cp_flags:'সতর্ক সংকেত',cp_flagsV:'{m} টি কাজের {n} টিতে সতর্ক সংকেত আছে। তালিকা দেখতে চাপুন।',
  cp_note:'হিসাব ই-জিপির রেকর্ড ও নাম মিলিয়ে করা। অধিকাংশ সংস্থার সমাপ্তির তথ্য নেই, তাই কাজের চাপ ও সমাপ্তির হিসাব আনুমানিক। এগুলো যাচাইয়ের সূত্র, ঠিকাদার সম্পর্কে কোনো সিদ্ধান্ত নয়।',
  cl_sort:'সাজান',cl_v:'মূল্য',cl_n:'কাজ',cl_sb:'একক দরপত্র',cl_off:'এক দপ্তর',cl_rt:'পুনঃদরপত্রে জয়',
  cl_sbSub:'ঠিকাদারের যে অংশ দরপত্রে অন্য কোনো দরদাতা ছিল না। দরপত্র সংখ্যা জানা অন্তত ১০টি দরপত্র আছে এমন ঠিকাদার।',
  cl_offSub:'ঠিকাদারের কাজের যে অংশ একটি মাত্র দপ্তর থেকে আসে। অন্তত ১০টি কাজ আছে এমন ঠিকাদার। জেলায় একটি মাত্র দপ্তর আছে এমন সংস্থার (ডিপিএইচই, শিক্ষা প্রকৌশল) ক্ষেত্রে সবসময় ১০০% হবে।',
  cl_rtSub:'একই কাজের দ্বিতীয় বা পরের দরপত্রে পাওয়া কাজ।',
  cl_more:'আরও দেখুন',cl_works:'টি কাজ',cl_of:'এর মধ্যে'}
};
Object.assign(I18N.en,CSTR.en);Object.assign(I18N.bn,CSTR.bn);

const C_JV=/\bJ\.?\s?V\b|joint venture|\bJVCA\b|consortium/i;
const cBid=w=>w.br>0&&(w.m==='OTM'||w.m==='LTM');          // tenders where a bid count means something
const cTop=(items,keyFn)=>{const m=new Map();for(const w of items){const k=keyFn(w);if(k==null||k==='')continue;m.set(k,(m.get(k)||0)+1)}return [...m].sort((a,b)=>b[1]-a[1])};
let CIDX=null,CBASE=null;
function conIndex(){
  if(CIDX)return CIDX;
  CIDX=new Map();let b=0,s=0;
  for(const w of WORKS){if(!w.ck)continue;let g=CIDX.get(w.ck);if(!g)CIDX.set(w.ck,g=[]);g.push(w);if(cBid(w)){b++;if(w.br===1)s++}}
  CBASE=b?s/b:0;return CIDX;
}
/* the measures shared by the profile and the Insights list, for any set of one contractor's works */
function conStats(items){
  const bids=items.filter(cBid),off=cTop(items,w=>w.o);
  return {n:items.length,v:items.reduce((a,w)=>a+(w.v||0),0),bids:bids.length,single:bids.filter(w=>w.br===1).length,
    office:off[0]||null,offices:off.length,rt2:items.filter(w=>(w.rtn||1)>=2).length,rt3:items.filter(w=>(w.rtn||1)>=3).length};
}
function conLoad(items){   // most contracts open at once, from award to planned completion
  const ev=[];for(const w of items)if(w.aw&&w.ex&&w.ex>w.aw){ev.push([w.aw,1],[w.ex,-1])}
  ev.sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:a[1]-b[1]);
  let n=0,best=0,when=null;for(const [d,k] of ev){n+=k;if(n>best){best=n;when=d}}
  const today=DATA.generated,open=items.filter(w=>w.aw&&w.ex&&w.aw<=today&&w.ex>today&&(w.s==='awarded'||w.s==='ongoing')).length;
  return {best,when,open};
}
function setContractor(key,name){
  const g=conIndex().get(key);if(!g)return;
  state.contractor={key,name:name||cTop(g,w=>w.c)[0][0]};state.selected=null;
}
function contractorCard(){
  const c=state.contractor;if(!c||state.scope)return '';
  const items=conIndex().get(c.key);if(!items||!items.length)return '';
  const S=conStats(items),names=cTop(items,w=>w.c),ids=new Set(items.map(w=>w.cid).filter(Boolean));
  const yrs=items.map(w=>w.y).filter(Boolean),y0=Math.min(...yrs),y1=Math.max(...yrs);
  const row=(k,v)=>v?`<dt>${t(k)}</dt><dd>${v}</dd>`:'';
  const list=(a,lab=x=>x)=>a.slice(0,3).map(([k,n])=>`${esc(lab(k))} <span style="color:var(--muted)">(${num(n)})</span>`).join(', ')+(a.length>3?` <span style="color:var(--muted)">+${num(a.length-3)}</span>`:'');
  // value by year
  const by=groupBy(items.filter(w=>w.v&&w.y),w=>w.y).sort((a,b)=>a.key-b.key),ymax=Math.max(1,...by.map(g=>g.v));
  const years=by.length>1?`<small class="cph">${t('cp_byYear')}${state.real?' · '+priceLabel():''}</small>
    <div class="cols cpc">${by.map(g=>`<div title="${g.key}: ${esc(money(g.v))} · ${num(g.n)}"><i style="height:${100*g.v/ymax}%"></i></div>`).join('')}</div>
    <div class="colx">${by.map((g,i)=>`<span>${by.length>8&&i%2?'':"'"+String(g.key).slice(2)}</span>`).join('')}</div>`:'';
  const L=conLoad(items);
  const done=items.filter(w=>w.s==='completed'&&w.en&&w.ex),late=done.filter(w=>daysBetween(w.ex,w.en)>30).length,term=items.filter(w=>w.raw==='Contract Terminated').length;
  const fl=items.filter(w=>w.fl&&w.fl.length),codes=typeof RF_CODES!=='undefined'?RF_CODES.map(k=>[k,items.filter(w=>w.fl&&w.fl.includes(k)).length]).filter(x=>x[1]):[];
  const flags=fl.length?`${tf('cp_flagsV',{n:num(fl.length),m:num(S.n)})}<br>${codes.map(([k,n])=>`<button class="cpf" data-cflag="${k}" aria-pressed="${state.flag===k}">${t('rf_'+k)} · ${num(n)}</button>`).join('')}`:'';
  return `<div class="cprof"><div class="cptop"><small>${t('cp_profile')}</small><button id="cclose" aria-label="${t('cp_close')}">✕</button></div>
   <h2>${esc(names[0][0])}</h2>
   <div class="big"><div><small>${t('cp_works')}</small><b>${num(S.n)}</b></div><div><small>${t('cp_value')}</small><b>${S.v?money(S.v):'—'}</b></div></div>
   <div class="big"><div><small>${t('cp_active')}</small><b>${yrs.length?(y0===y1?y0:y0+'–'+y1):'—'}</b></div><div><small>${t('cp_offices')}</small><b>${num(S.offices)}</b></div></div>
   ${years}
   ${C_JV.test(names[0][0])?`<div class="note" style="background:#eef5f5;color:#24484a">${t('cp_jv')}</div>`:''}
   ${ids.size>1?`<div class="note">${tf('cp_ids',{n:num(ids.size)})}</div>`:''}
   <dl class="kv">
    ${row('cp_office',S.office?`${esc(S.office[0])}<br><span style="color:var(--muted)">${tf('cp_officeV',{p:num(100*S.office[1]/S.n),n:num(S.office[1]),m:num(S.n)})}</span>`:'')}
    ${row('cp_where',list(cTop(items,w=>w.u)))}
    ${row('cp_kinds',list(cTop(items,w=>w.k),k=>t(k)))}
    ${row('cp_comp',S.bids>=5?tf('cp_compV',{p:num(100*S.single/S.bids),n:num(S.single),m:num(S.bids),a:num(100*CBASE)}):'')}
    ${row('cp_rt',S.rt2?tf('cp_rtV',{n:num(S.rt2),k:num(S.rt3)}):'')}
    ${row('cp_load',L.best>=2?tf('cp_loadV',{n:num(L.best),d:dateFmt(L.when),o:num(L.open)}):'')}
    ${row('cp_done',(done.length>=3?tf('cp_doneV',{n:num(late),m:num(done.length)}):'')+(term?(done.length>=3?' ':'')+tf('cp_term',{n:num(term)}):''))}
    ${row('cp_flags',flags)}
    ${row('cp_names',names.length>1?names.slice(1,4).map(x=>esc(x[0])).join('; '):'')}
   </dl>
   <div class="caveat">${t('cp_note')}</div>
   <p class="cpscope">${tf('cp_scope',{n:num(S.n)})}</p></div>`;
}

/* Insights: every contractor in the filtered works, sorted by one of five measures */
const cstate={sort:'v',shown:15};
function contractorRows(L,total){
  const G=groupBy(L.filter(w=>w.ck&&w.v),w=>w.ck).map(g=>({...g,...conStats(g.items),name:cTop(g.items,w=>w.c)[0][0]}));
  const M={v:{val:g=>g.v,ok:()=>true},n:{val:g=>g.n,ok:()=>true},
    sb:{val:g=>g.single/g.bids,ok:g=>g.bids>=10},off:{val:g=>g.office[1]/g.n,ok:g=>g.n>=10},rt:{val:g=>g.rt2,ok:g=>g.rt2>0}}[cstate.sort];
  const rows=G.filter(M.ok).sort((a,b)=>M.val(b)-M.val(a)||b.v-a.v),mx=Math.max(1e-9,...rows.map(M.val));
  const right=g=>cstate.sort==='v'?[money(g.v),num(100*g.v/(total||1),1)+'%']:cstate.sort==='n'?[num(g.n),money(g.v)]:
    cstate.sort==='sb'?[num(100*g.single/g.bids)+'%',num(g.single)+' '+t('cl_of')+' '+num(g.bids)]:
    cstate.sort==='off'?[num(100*g.office[1]/g.n)+'%',num(g.office[1])+' '+t('cl_of')+' '+num(g.n)]:[num(g.rt2),num(g.n)+' '+t('cl_works')];
  const sub=g=>cstate.sort==='off'?g.office[0]:cstate.sort==='v'||cstate.sort==='n'?'':money(g.v)+' · '+num(g.n)+' '+t('cl_works');
  return `<div class="seg" role="group" aria-label="${t('cl_sort')}">${['v','n','sb','off','rt'].map(k=>`<button data-act="csort" data-key="${k}" aria-pressed="${cstate.sort===k}">${t('cl_'+k)}</button>`).join('')}</div>
   ${['sb','off','rt'].includes(cstate.sort)?`<p class="sub">${t('cl_'+cstate.sort+'Sub')}</p>`:''}
   ${rows.length?'':`<div class="sub">${t('i_none')}</div>`}
   ${rows.slice(0,cstate.shown).map(g=>{const r=right(g),s=sub(g);return `<button class="brow stack" data-act="contractor" data-key="${esc(g.key)}"><span class="nm" title="${esc(g.name)}">${esc(g.name)}${s?`<small>${esc(s)}</small>`:''}</span>
     <span class="track"><i style="width:${Math.max(.5,100*M.val(g)/mx)}%;border-radius:0 4px 4px 0"></i></span><span class="vl">${r[0]}<small>${r[1]}</small></span></button>`}).join('')}
   ${rows.length>cstate.shown?`<button class="more" data-act="cmore">${t('cl_more')} (${num(rows.length-cstate.shown)})</button>`:''}`;
}
