/* Contractor profile: a summary shown above a contractor's works, and the sortable contractor list in Insights.
   A contractor is every work whose awarded name gives the same key (ckey in index.html: capitals, no "M/S", no punctuation).
   The profile always covers all of the contractor's works in the data, whatever filters are set.
   Uses globals from index.html, insights.js and redflags.js (state, WORKS, DATA, t, tf, num, money, esc, $, groupBy, daysBetween, span, RF_CODES). */
const CSTR={
 en:{cp_profile:'Contractor profile',cp_close:'Close',cp_works:'Works',cp_value:'Contract value',cp_active:'Active',cp_offices:'Offices',
  cp_scope:'All {n} works on record in this district. The list below follows your filters.',
  cp_names:'Also written',cp_ids:'This name appears with {n} e-GP registration numbers, so it may cover more than one firm.',
  cp_jv:'This is a joint venture. Works the partners won on their own are listed under their own names.',
  cp_jvOf:'Partners',cp_jvOfNote:'Tap a partner to open its profile. Partners shown in grey could not be matched to a contractor on record: the name is abbreviated, or the firm has no works here on its own.',
  cp_jvRow:'Joint ventures',cp_jvV:'Joint-venture contracts: {n}, worth {v} in total, not counted above. Partners\' shares are not published.',
  cp_jvWith:'Most often with',cp_jvList:'Joint ventures',cp_jvMin:'Partners are matched by name, and joint ventures with abbreviated names cannot be matched, so this is a minimum.',
  cl_jv:'Joint ventures',cl_jvSub:'Total value of joint-venture contracts each firm is part of. The full contract value is counted for every partner, because shares are not published. Only partners named in full can be matched.',cl_alone:'alone',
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
  cp_jvOf:'অংশীদার',cp_jvOfNote:'অংশীদারের বিবরণ দেখতে চাপুন। ধূসর রঙের অংশীদারকে রেকর্ডের কোনো ঠিকাদারের সাথে মেলানো যায়নি: নামটি সংক্ষিপ্ত, অথবা প্রতিষ্ঠানটির এখানে একক কোনো কাজ নেই।',
  cp_jvRow:'যৌথ উদ্যোগ',cp_jvV:'যৌথ উদ্যোগের চুক্তি: {n} টি, মোট মূল্য {v}, যা উপরের হিসাবে ধরা হয়নি। অংশীদারদের ভাগ প্রকাশিত নয়।',
  cp_jvWith:'সবচেয়ে বেশি যার সাথে',cp_jvList:'যৌথ উদ্যোগ',cp_jvMin:'অংশীদার নাম মিলিয়ে চিহ্নিত, আর সংক্ষিপ্ত নামের যৌথ উদ্যোগ মেলানো যায় না, তাই এটি ন্যূনতম হিসাব।',
  cl_jv:'যৌথ উদ্যোগ',cl_jvSub:'প্রতিটি প্রতিষ্ঠান যেসব যৌথ উদ্যোগের চুক্তিতে অংশীদার, তার মোট মূল্য। ভাগ প্রকাশিত নয় বলে প্রত্যেক অংশীদারের জন্য পুরো চুক্তিমূল্য ধরা হয়েছে। কেবল পুরো নামে লেখা অংশীদার মেলানো যায়।',cl_alone:'একক',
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
/* Joint ventures: split a joint venture's name into its partners and link each partner to the contractor of the same name.
   A partner is linked only when its full name is exactly a contractor on record (not itself a joint venture, 6+ letters);
   abbreviations such as "MSE-MYT (JV)" stay unlinked. Hyphens, dashes, slashes, plus signs and commas separate partners;
   pieces joined by "&" or "and" that are not known contractors stay together ("Meem & Co" is one name). A joint venture
   written as a single name is never linked. */
const JV_MARK=/\(?\s*\bJ\.?\s?V\.?(?:CA)?\b\.?\s*\)?|joint[\s-]*venture|consortium/ig;
function jvSplit(name,solo){
  const s=name.replace(/\([^)]*(?:joint[\s-]*venture|\bJ\.?\s?V\b)[^)]*\)/ig,' ').replace(/\bM\/?S\b\.?|MESSRS\.?/ig,' ').replace(JV_MARK,' ');
  const tok=[];                                                        // [text, weak]: weak when "&" or "and" comes before it
  for(const m of s.matchAll(/(^|[-–—\/+,]|&|\band\b)([^-–—\/+,&]*?)(?=$|[-–—\/+,]|&|\band\b)/ig)){
    const x=m[2].replace(/\s+/g,' ').trim();if(/[A-Za-z]/.test(x))tok.push([x,/^(&|and)$/i.test(m[1])]);
  }
  const out=[];                                                        // [text, known]
  for(let i=0;i<tok.length;){
    let j=Math.min(tok.length,i+4);                                    // longest run of pieces that is a contractor's full name
    for(;j>i;j--)if(solo(ckey(tok.slice(i,j).map(x=>x[0]).join(' '))))break;
    if(j>i){out.push([tok.slice(i,j).map((x,n)=>(n?(x[1]?' & ':'-'):'')+x[0]).join(''),true]);i=j;continue}
    const last=out[out.length-1];                                      // unknown: keep "A & B" and "Al-Amin" in one piece
    if(last&&!last[1]&&(tok[i][1]||/^[A-Z][a-z]?$/.test(last[0])))last[0]+=(tok[i][1]?' & ':'-')+tok[i][0];else out.push([tok[i][0],false]);
    i++;
  }
  const seen=new Set(),ps=out.map(([n,known])=>({name:n,key:ckey(n),known})).filter(p=>p.key&&!seen.has(p.key)&&seen.add(p.key));
  if(ps.length<2)ps.forEach(p=>p.known=false);                         // one name only: not enough to say it is the same firm
  return ps;
}
let JVIDX=null;
function jvIndex(){   // parts: joint venture key -> its partners; of: contractor key -> the joint ventures it is part of
  if(JVIDX)return JVIDX;
  const idx=conIndex(),isJV=k=>C_JV.test(idx.get(k)[0].c);
  const solo=k=>!!k&&k.replace(/[^A-Z]/g,'').length>=6&&idx.has(k)&&!isJV(k);
  const parts=new Map(),of=new Map();
  for(const [k,items] of idx){
    if(!isJV(k))continue;
    const ps=jvSplit(cTop(items,w=>w.c)[0][0],solo);parts.set(k,ps);
    for(const p of ps)if(p.known){if(!of.has(p.key))of.set(p.key,[]);of.get(p.key).push(k)}
  }
  return JVIDX={parts,of};
}
const conName=k=>cTop(conIndex().get(k),w=>w.c)[0][0];
const conLink=(k,label)=>`<button class="clink" data-con="${esc(k)}">${esc(label||conName(k))}</button>`;
function jvRows(key,row){   // the joint-venture lines of a profile: partners of a joint venture, or the joint ventures of a firm
  const J=jvIndex(),idx=conIndex();
  if(J.parts.has(key)){
    const ps=J.parts.get(key);
    return `<div class="note" style="background:#eef5f5;color:#24484a">${t('cp_jv')}</div>`+(ps.length>1||ps.some(p=>p.known)?
      `<dl class="kv">${row('cp_jvOf',ps.map(p=>p.known?conLink(p.key):`<span style="color:var(--muted)">${esc(p.name)}</span>`).join('<br>'))}</dl><p class="cpscope" style="margin:0 0 6px">${t('cp_jvOfNote')}</p>`:'');
  }
  const jvs=(J.of.get(key)||[]).map(k=>{const it=idx.get(k);return {k,n:it.length,v:it.reduce((a,w)=>a+(w.v||0),0)}}).sort((a,b)=>b.v-a.v);
  if(!jvs.length)return '';
  const withN=new Map();
  for(const j of jvs)for(const p of J.parts.get(j.k))if(p.key!==key){const g=withN.get(p.key)||{p,n:0};g.n+=j.n;withN.set(p.key,g)}
  const partners=[...withN.values()].sort((a,b)=>b.n-a.n).slice(0,4).map(g=>(g.p.known?conLink(g.p.key):esc(g.p.name))+` <span style="color:var(--muted)">(${num(g.n)})</span>`).join(', ');
  return `<dl class="kv">${row('cp_jvRow',tf('cp_jvV',{n:num(jvs.reduce((a,j)=>a+j.n,0)),v:money(jvs.reduce((a,j)=>a+j.v,0))})+' '+t('cp_jvMin'))}
    ${row('cp_jvWith',partners)}
    ${row('cp_jvList',jvs.slice(0,4).map(j=>conLink(j.k)+` <span style="color:var(--muted)">${num(j.n)} · ${money(j.v)}</span>`).join('<br>')+(jvs.length>4?`<br><span style="color:var(--muted)">+${num(jvs.length-4)}</span>`:''))}</dl>`;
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
   ${jvRows(c.key,row)}
   <div class="caveat">${t('cp_note')}</div>
   <p class="cpscope">${tf('cp_scope',{n:num(S.n)})}</p></div>`;
}

/* Insights: every contractor in the filtered works, sorted by one of five measures */
const cstate={sort:'v',shown:15};
function contractorRows(L,total){
  let G=groupBy(L.filter(w=>w.ck&&w.v),w=>w.ck).map(g=>({...g,...conStats(g.items),name:cTop(g.items,w=>w.c)[0][0]}));
  if(cstate.sort==='jv'){   // firms by the joint-venture contracts they are part of; G becomes one row per matched partner
    const J=jvIndex(),alone=new Map(G.map(g=>[g.key,g.v])),m=new Map();
    for(const g of G)for(const p of J.parts.get(g.key)||[])if(p.known){const r=m.get(p.key)||{key:p.key,name:conName(p.key),n:0,v:0,alone:alone.get(p.key)||0};r.n+=g.n;r.v+=g.v;m.set(p.key,r)}
    G=[...m.values()];
  }
  const M={v:{val:g=>g.v,ok:()=>true},n:{val:g=>g.n,ok:()=>true},
    jv:{val:g=>g.v,ok:()=>true},sb:{val:g=>g.single/g.bids,ok:g=>g.bids>=10},off:{val:g=>g.office[1]/g.n,ok:g=>g.n>=10},rt:{val:g=>g.rt2,ok:g=>g.rt2>0}}[cstate.sort];
  const rows=G.filter(M.ok).sort((a,b)=>M.val(b)-M.val(a)||b.v-a.v),mx=Math.max(1e-9,...rows.map(M.val));
  const right=g=>cstate.sort==='jv'?[money(g.v),num(g.n)+' '+t('cl_works')]:cstate.sort==='v'?[money(g.v),num(100*g.v/(total||1),1)+'%']:cstate.sort==='n'?[num(g.n),money(g.v)]:
    cstate.sort==='sb'?[num(100*g.single/g.bids)+'%',num(g.single)+' '+t('cl_of')+' '+num(g.bids)]:
    cstate.sort==='off'?[num(100*g.office[1]/g.n)+'%',num(g.office[1])+' '+t('cl_of')+' '+num(g.n)]:[num(g.rt2),num(g.n)+' '+t('cl_works')];
  const sub=g=>cstate.sort==='jv'?t('cl_alone')+' '+(money(g.alone)||'—'):cstate.sort==='off'?g.office[0]:cstate.sort==='v'||cstate.sort==='n'?'':money(g.v)+' · '+num(g.n)+' '+t('cl_works');
  return `<div class="seg" role="group" aria-label="${t('cl_sort')}">${['v','n','jv','sb','off','rt'].map(k=>`<button data-act="csort" data-key="${k}" aria-pressed="${cstate.sort===k}">${t('cl_'+k)}</button>`).join('')}</div>
   ${['jv','sb','off','rt'].includes(cstate.sort)?`<p class="sub">${t('cl_'+cstate.sort+'Sub')}</p>`:''}
   ${rows.length?'':`<div class="sub">${t('i_none')}</div>`}
   ${rows.slice(0,cstate.shown).map(g=>{const r=right(g),s=sub(g);return `<button class="brow stack" data-act="contractor" data-key="${esc(g.key)}"><span class="nm" title="${esc(g.name)}">${esc(g.name)}${s?`<small>${esc(s)}</small>`:''}</span>
     <span class="track"><i style="width:${Math.max(.5,100*M.val(g)/mx)}%;border-radius:0 4px 4px 0"></i></span><span class="vl">${r[0]}<small>${r[1]}</small></span></button>`}).join('')}
   ${rows.length>cstate.shown?`<button class="more" data-act="cmore">${t('cl_more')} (${num(rows.length-cstate.shown)})</button>`:''}`;
}
