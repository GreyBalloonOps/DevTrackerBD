/* Insights view and "totals by area" map layer. Uses globals from index.html (state, current, WORKS, DATA, t, num, money, esc, $). */
const TYPE_COLORS={road:'#257de0',bridge:'#f47230',school:'#00b894',health:'#6a4ce2',building:'#f2a600',water:'#ee7fac',river:'#ec4647',market:'#008a17',other:'#9aa3a8'};
const ISTR={
 en:{insights:'Insights',totals:'Totals',i_based:'Based on the {n} works matching your filters',i_works:'Works',i_value:'Contract value',i_contractors:'Contractors',i_single:'Single-bid contracts',
  i_singleSub:'of contracts with a bid count',i_avg:'average per contract',i_withValue:'with a contract value',
  i_where:'Where the money goes',i_whereSub:'Contract value by {level}, split by type of work. Tap a row to see its works.',i_byValue:'Value',i_byCount:'Works',i_byPC:'Per person',i_perPerson:'per person',i_pop:'people (2022)',i_pcNote:'Per-person figures use 2022 census population per upazila. Works with no upazila are left out.',tl_total:'Total',
  i_upazila:'upazila',i_district:'district',i_noarea:'District-wide / no area',
  i_year:'Value awarded each year',i_yearSub:'By year of award (or tender date where there is no award).',
  i_type:'What kind of development',i_typeSub:'Contract value by type of work. Type is guessed from the title.',
  i_agency:'Which agency',i_agencySub:'Contract value by implementing agency.',
  i_fund:'How it is funded',i_fundSub:'Contract value by budget and source of funds.',
  i_proj:'Largest projects',i_projSub:'Top projects by total contract value.',
  i_who:'Who gets the work',i_whoSub:'Contractors in these works. Tap one to open its profile and see its works on the map.',
  i_top10:'Top 10 hold {p}% of value',i_conc:'The top 10 contractors hold {p}% of contract value, out of {n} contractors.',
  i_comp:'How much competition',i_compSub:'Share of contracts that received only one bid, by procurement method.',i_compNote:'e-GP stopped publishing bid counts on award pages for tenders run under the Public Procurement Rules 2025 (in force 28 September 2025): {n} awards here have none, nearly all from 2026. Single-bid figures cover older awards only, so a recent work without a single-bid flag may still have had one bid.',
  i_compStat:'{p}% of contracts received a single bid ({n} of {m}).',i_bids:'bids',i_onebid:'one bid',i_contracts:'contracts',
  i_bigSingle:'Largest single-bid contracts',
  i_late:'Running late',i_lateSub:'Compared with the planned completion date in the contract award.',
  i_lateOngoing:'Ongoing and past the planned completion date',i_lateDone:'Finished later than planned',
  i_lateDoneStat:'{p}% of completed works with both dates ended more than 30 days after the planned date ({n} of {m}). Median overrun among those: {d}.',
  i_noRecord:'Past planned date by over a year, no completion record',
  i_noRecordStat:'{n} awarded works ({v}) are more than a year past their planned completion date with no completion record on e-GP.',
  i_noRecordCaveat:'This mostly reflects missing records, not proof of delay: most agencies do not file completion records on e-GP.',
  i_lateCaveat:'End dates come from e-GP contract records and may be revised dates, so treat these as leads to check, not findings.',
  i_slow:'Slow to award',i_slowSub:'Time from tender publication to notification of award.',
  i_slowStat:'Median {d}. {n} contracts took more than 180 days.',
  i_retender:'Re-tendered or dropped',i_retenderStat:'{n} tenders ({p}%) were re-tendered, cancelled, rejected or terminated.',
  i_overdue:'overdue',i_later:'later than planned',i_took:'to award',i_days:'days',i_months:'months',i_years:'years',i_planned:'planned',i_none:'Nothing to show for these filters.',i_more:'and {n} more',
  i_disclaimer:'These figures are computed from public e-GP records and can contain errors in the source. They show patterns worth checking, not proof of wrongdoing.'},
 bn:{insights:'বিশ্লেষণ',totals:'মোট',i_based:'আপনার ফিল্টারের {n} টি কাজের ভিত্তিতে',i_works:'কাজ',i_value:'চুক্তিমূল্য',i_contractors:'ঠিকাদার',i_single:'একক দরপত্রের চুক্তি',
  i_singleSub:'দরপত্র সংখ্যা জানা চুক্তির মধ্যে',i_avg:'চুক্তি প্রতি গড়',i_withValue:'চুক্তিমূল্য সহ',
  i_where:'টাকা কোথায় যাচ্ছে',i_whereSub:'{level} অনুযায়ী চুক্তিমূল্য, কাজের ধরন অনুসারে। কাজ দেখতে সারিতে চাপুন।',i_byValue:'মূল্য',i_byCount:'কাজ',i_byPC:'মাথাপিছু',i_perPerson:'মাথাপিছু',i_pop:'জন (২০২২)',i_pcNote:'মাথাপিছু হিসাবে ২০২২ সালের আদমশুমারির উপজেলাভিত্তিক জনসংখ্যা ব্যবহৃত। উপজেলা ছাড়া কাজ বাদ।',tl_total:'মোট',
  i_upazila:'উপজেলা',i_district:'জেলা',i_noarea:'জেলাব্যাপী / এলাকা নেই',
  i_year:'বছরভিত্তিক চুক্তিমূল্য',i_yearSub:'কার্যাদেশের বছর অনুযায়ী (না থাকলে দরপত্রের তারিখ)।',
  i_type:'কী ধরনের উন্নয়ন',i_typeSub:'কাজের ধরন অনুযায়ী চুক্তিমূল্য। ধরন শিরোনাম থেকে অনুমিত।',
  i_agency:'কোন সংস্থা',i_agencySub:'বাস্তবায়নকারী সংস্থা অনুযায়ী চুক্তিমূল্য।',
  i_fund:'অর্থায়ন',i_fundSub:'বাজেট ও অর্থের উৎস অনুযায়ী চুক্তিমূল্য।',
  i_proj:'বৃহত্তম প্রকল্প',i_projSub:'মোট চুক্তিমূল্য অনুযায়ী শীর্ষ প্রকল্প।',
  i_who:'কাজ কারা পাচ্ছে',i_whoSub:'এই কাজগুলোর ঠিকাদার। বিবরণ ও ম্যাপে কাজ দেখতে চাপুন।',
  i_top10:'শীর্ষ ১০ জনের হাতে মূল্যের {p}%',i_conc:'শীর্ষ ১০ ঠিকাদারের হাতে চুক্তিমূল্যের {p}%, মোট {n} ঠিকাদারের মধ্যে।',
  i_comp:'প্রতিযোগিতা কতটা',i_compNote:'পাবলিক প্রকিউরমেন্ট বিধিমালা ২০২৫ (২৮ সেপ্টেম্বর ২০২৫ থেকে কার্যকর) অনুযায়ী পরিচালিত দরপত্রের কার্যাদেশ পাতায় ই-জিপি দরপত্রের সংখ্যা প্রকাশ বন্ধ করেছে: এখানে {n} টি কার্যাদেশে এই তথ্য নেই, প্রায় সবই ২০২৬ সালের। একক দরপত্রের হিসাব শুধু পুরোনো কার্যাদেশের; তাই সাম্প্রতিক কাজে একক দরপত্রের সংকেত না থাকলেও একটি দরপত্রই জমা পড়ে থাকতে পারে।',i_compSub:'ক্রয় পদ্ধতি অনুযায়ী মাত্র একটি দরপত্র পাওয়া চুক্তির হার।',
  i_compStat:'{p}% চুক্তিতে একটি মাত্র দরপত্র জমা পড়েছে ({m} এর মধ্যে {n})।',i_bids:'দরপত্র',i_onebid:'একটি দরপত্র',i_contracts:'চুক্তি',
  i_bigSingle:'বৃহত্তম একক দরপত্রের চুক্তি',
  i_late:'বিলম্বিত কাজ',i_lateSub:'কার্যাদেশে উল্লিখিত সম্ভাব্য সমাপ্তির তারিখের তুলনায়।',
  i_lateOngoing:'চলমান, কিন্তু সমাপ্তির তারিখ পার হয়েছে',i_lateDone:'পরিকল্পনার চেয়ে দেরিতে শেষ',
  i_lateDoneStat:'দুই তারিখ জানা সম্পন্ন কাজের {p}% পরিকল্পিত তারিখের ৩০ দিনের বেশি পরে শেষ হয়েছে ({m} এর মধ্যে {n})। এদের মধ্যম বিলম্ব: {d}।',
  i_noRecord:'এক বছরের বেশি পার, সমাপ্তির তথ্য নেই',
  i_noRecordStat:'{n} টি কাজ ({v}) সম্ভাব্য সমাপ্তির তারিখের এক বছরের বেশি পরেও ই-জিপিতে সমাপ্তির তথ্য ছাড়া আছে।',
  i_noRecordCaveat:'এটি মূলত তথ্য না থাকার প্রতিফলন, বিলম্বের প্রমাণ নয়: অধিকাংশ সংস্থা ই-জিপিতে সমাপ্তির তথ্য দেয় না।',
  i_lateCaveat:'শেষের তারিখ ই-জিপির চুক্তি রেকর্ড থেকে নেওয়া এবং সংশোধিত তারিখ হতে পারে; এগুলো যাচাইয়ের সূত্র, সিদ্ধান্ত নয়।',
  i_slow:'কার্যাদেশে দেরি',i_slowSub:'দরপত্র প্রকাশ থেকে কার্যাদেশ পর্যন্ত সময়।',
  i_slowStat:'মধ্যম {d}। {n} টি চুক্তিতে ১৮০ দিনের বেশি লেগেছে।',
  i_retender:'পুনঃদরপত্র বা বাতিল',i_retenderStat:'{n} টি দরপত্র ({p}%) পুনঃদরপত্র, বাতিল, প্রত্যাখ্যাত বা সমাপ্ত হয়েছে।',
  i_overdue:'বিলম্ব',i_later:'পরিকল্পনার চেয়ে দেরি',i_took:'কার্যাদেশে',i_days:'দিন',i_months:'মাস',i_years:'বছর',i_planned:'পরিকল্পিত',i_none:'এই ফিল্টারে দেখানোর কিছু নেই।',i_more:'এবং আরও {n} টি',
  i_disclaimer:'এই হিসাব ই-জিপির উন্মুক্ত তথ্য থেকে করা; উৎসে ভুল থাকতে পারে। এগুলো যাচাইযোগ্য ধারা দেখায়, অনিয়মের প্রমাণ নয়।'}
};
Object.assign(I18N.en,ISTR.en);Object.assign(I18N.bn,ISTR.bn);
const tf=(k,o)=>t(k).replace(/\{(\w+)\}/g,(_,x)=>o[x]);
const DAY=864e5,daysBetween=(a,b)=>Math.round((new Date(b)-new Date(a))/DAY);
const span=d=>d>=730?num(d/365,1)+' '+t('i_years'):d>=90?num(Math.round(d/30.4))+' '+t('i_months'):num(d)+' '+t('i_days');
const median=a=>{if(!a.length)return 0;const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2};
const istate={measure:'v',totalsPC:false};
let POP=null;
fetch(DDIR+'population.json'+VQ).then(r=>r.json()).then(d=>{POP=d.upazilas;if($('insights').classList.contains('open'))renderInsights();if(typeof updateTotals==='function')updateTotals()}).catch(()=>{});
const popOf=u=>POP&&POP[u]?POP[u].pop:0;

function groupBy(list,keyFn){const m=new Map();for(const w of list){const k=keyFn(w);if(k==null)continue;let g=m.get(k);if(!g)m.set(k,g={key:k,n:0,v:0,items:[]});g.n++;g.v+=w.v||0;g.items.push(w)}return [...m.values()]}
function barRows(groups,{label=g=>g.key,sub,measure='v',max,action,limit=99,stack=false,unit}={}){
  unit=unit||t('works');
  const mx=max??Math.max(1,...groups.map(g=>g[measure]));
  return groups.slice(0,limit).map(g=>{
    const tag=action?'button':'div',lab=label(g);
    return `<${tag} class="brow${stack?' stack':''}" ${action?`data-act="${action}" data-key="${esc(g.key)}"`:''}>
      <span class="nm" title="${esc(lab)}">${esc(lab)}${sub?`<small>${esc(sub(g))}</small>`:''}</span>
      <span class="track" data-tip="${esc(lab)}: ${money(g.v)||'—'} · ${num(g.n)} ${unit}"><i style="width:${Math.max(.5,100*g[measure]/mx)}%;border-radius:0 4px 4px 0"></i></span>
      <span class="vl">${measure==='v'?money(g.v):num(g.n)}<small>${measure==='v'?num(g.n)+' '+unit:money(g.v)}</small></span></${tag}>`}).join('');
}
function flagRows(items,fmt,limit=6){
  if(!items.length)return `<div class="sub">${t('i_none')}</div>`;
  return items.slice(0,limit).map(w=>`<button class="flag" data-act="work" data-key="${esc(w.id)}"><b>${esc(w.t)}</b><span>${fmt(w)}</span></button>`).join('')+
    (items.length>limit?`<div class="sub" style="margin-top:6px">${tf('i_more',{n:num(items.length-limit)})}</div>`:'');
}

function renderInsights(){
  const L=current,today=DATA.generated,multiDistrict=new Set(WORKS.map(w=>w.d)).size>1;
  $('isub').textContent=tf('i_based',{n:num(L.length)})+(state.real?' · '+priceLabel():'');
  const valued=L.filter(w=>w.v),total=valued.reduce((a,w)=>a+w.v,0);
  // regions, split by type
  const level=multiDistrict&&!state.upazila&&!state.dist?'district':'upazila';
  const pc=istate.measure==='pc'&&POP&&level==='upazila',M=istate.measure==='n'?'n':'v',rv=g=>pc?(popOf(g.key)?g.v/popOf(g.key):0):g[M];
  const regions=groupBy(L,w=>(level==='district'?w.d:w.u)||'—').filter(g=>!pc||popOf(g.key)).sort((a,b)=>rv(b)-rv(a));
  const rmax=Math.max(1e-9,...regions.map(rv));
  const kindsPresent=KINDS.filter(k=>L.some(w=>w.k===k));
  const regionRows=regions.map(g=>{
    const parts=kindsPresent.map(k=>{const it=g.items.filter(w=>w.k===k);return {k,n:it.length,v:it.reduce((a,w)=>a+(w.v||0),0)}}).filter(p=>p[M]>0);
    const lab=g.key==='—'?t('i_noarea'):g.key;
    return `<button class="brow" data-act="region" data-key="${esc(g.key)}" data-level="${level}"><span class="nm" title="${esc(lab)}">${esc(lab)}</span>
      <span class="track" style="width:${Math.max(2,100*rv(g)/rmax)}%">${parts.map(p=>`<i style="flex:${p[M]};background:${TYPE_COLORS[p.k]}" data-tip="${esc(lab)} · ${t(p.k)}: ${money(p.v)||'—'} · ${num(p.n)} ${t('works')}"></i>`).join('')}</span>
      <span class="vl">${pc?'৳ '+num(rv(g))+' '+t('i_perPerson'):M==='v'?money(g.v):num(g.n)}<small>${pc?num(popOf(g.key))+' '+t('i_pop'):M==='v'?num(g.n)+' '+t('works'):money(g.v)}</small></span></button>`}).join('');
  // years
  const years=groupBy(valued,w=>w.y).sort((a,b)=>a.key-b.key),ymax=Math.max(1,...years.map(g=>g.v));
  // types, agencies, funds, projects
  const types=groupBy(L,w=>w.k).sort((a,b)=>b.v-a.v),tmax=Math.max(1,...types.map(g=>g.v));
  const typeRows=types.map(g=>`<div class="brow"><span class="nm" style="white-space:normal;line-height:1.2">${t(g.key)}</span><span class="track" data-tip="${t(g.key)}: ${money(g.v)} · ${num(g.n)} ${t('works')}"><i style="width:${100*g.v/tmax}%;background:${TYPE_COLORS[g.key]};border-radius:0 4px 4px 0"></i></span><span class="vl">${money(g.v)}<small>${num(g.n)} ${t('works')}</small></span></div>`).join('');
  const agencies=groupBy(L,w=>w.a).sort((a,b)=>b.v-a.v);
  const funds=groupBy(valued,w=>w.f||'—').sort((a,b)=>b.v-a.v);
  const projects=groupBy(valued,w=>w.p).sort((a,b)=>b.v-a.v);
  // contractors
  const cons=groupBy(valued.filter(w=>w.ck),w=>w.ck).sort((a,b)=>b.v-a.v);
  const cname=g=>{const c=new Map();g.items.forEach(w=>c.set(w.c,(c.get(w.c)||0)+1));return [...c].sort((a,b)=>b[1]-a[1])[0][0]};
  const top10=cons.slice(0,10).reduce((a,g)=>a+g.v,0);
  // competition
  const bid=L.filter(w=>w.br!=null&&w.br>0),single=bid.filter(w=>w.br===1);
  const methods=groupBy(bid,w=>w.m||'—').filter(g=>g.n>=5).map(g=>{const s=g.items.filter(w=>w.br===1);return {...g,s:s.length,p:s.length/g.n}}).sort((a,b)=>b.n-a.n);
  const methodRows=methods.map(g=>`<div class="brow"><span class="nm">${esc(g.key)}<small>${num(g.n)} ${t('i_contracts')}</small></span><span class="track" data-tip="${esc(g.key)}: ${num(g.s)} / ${num(g.n)} ${t('i_onebid')}" style="background:#edf1f2;border-radius:0 4px 4px 0"><i style="width:${100*g.p}%;background:#c2571a;border-radius:0 4px 4px 0"></i></span><span class="vl">${num(100*g.p)}%<small>${t('i_onebid')}</small></span></div>`).join('');
  const bigSingle=[...single].sort((a,b)=>(b.v||0)-(a.v||0));
  // delays
  const lateOngoing=L.filter(w=>w.s==='ongoing'&&w.ex&&w.ex<today).map(w=>(w._d=daysBetween(w.ex,today),w)).sort((a,b)=>b._d-a._d);
  const doneBoth=L.filter(w=>w.s==='completed'&&w.en&&w.ex),lateDone=doneBoth.map(w=>(w._o=daysBetween(w.ex,w.en),w)).filter(w=>w._o>30).sort((a,b)=>b._o-a._o);
  const noRec=L.filter(w=>w.s==='awarded'&&w.ex&&daysBetween(w.ex,today)>365);
  const awardGap=L.filter(w=>w.pub&&w.aw).map(w=>(w._g=daysBetween(w.pub,w.aw),w)).filter(w=>w._g>=0),slow=awardGap.filter(w=>w._g>180).sort((a,b)=>b._g-a._g);
  const closed=L.filter(w=>w.s==='closed');
  const meta=w=>`${esc(w.u||t('district'))}${w.c?' · '+esc(w.c):''}${w.v?' · '+money(w.v):''}`;

  $('ibody').innerHTML=`<div class="iwrap">
   <div class="tiles wide">
    <div class="tile"><small>${t('i_works')}</small><b>${num(L.length)}</b><span>${num(valued.length)} ${t('i_withValue')}</span></div>
    <div class="tile"><small>${t('i_value')}</small><b>${money(total)||'—'}</b><span>${valued.length?money(total/valued.length)+' '+t('i_avg'):''}${(()=>{if(!POP)return '';const P=state.upazila?popOf(state.upazila):Object.values(POP).reduce((a,x)=>a+x.pop,0);return P?' · ৳ '+num(total/P)+' '+t('i_perPerson'):''})()}</span></div>
    <div class="tile"><small>${t('i_contractors')}</small><b>${num(cons.length)}</b><span>${cons.length?tf('i_top10',{p:num(100*top10/(total||1))}):''}</span></div>
    <div class="tile"><small>${t('i_single')}</small><b>${bid.length?num(100*single.length/bid.length)+'%':'—'}</b><span>${num(single.length)} / ${num(bid.length)} ${t('i_singleSub')}</span></div>
   </div>
   ${typeof redFlagCards==='function'?redFlagCards(L):''}
   <div class="card wide"><h3>${t('i_where')}</h3><p class="sub">${tf('i_whereSub',{level:t('i_'+level)})}</p>
    <div class="seg"><button data-act="measure" data-key="v" aria-pressed="${istate.measure==='v'}">${t('i_byValue')}</button><button data-act="measure" data-key="n" aria-pressed="${istate.measure==='n'}">${t('i_byCount')}</button>${POP&&level==='upazila'?`<button data-act="measure" data-key="pc" aria-pressed="${istate.measure==='pc'}">${t('i_byPC')}</button>`:''}</div>${pc?`<p class="sub">${t('i_pcNote')}</p>`:''}
    <div class="legend">${kindsPresent.map(k=>`<span><i style="background:${TYPE_COLORS[k]}"></i>${t(k)}</span>`).join('')}</div>${regionRows||`<div class="sub">${t('i_none')}</div>`}</div>
   <div class="card"><h3>${t('i_type')}</h3><p class="sub">${t('i_typeSub')}</p>${typeRows}</div>
   <div class="card"><h3>${t('i_year')}</h3><p class="sub">${t('i_yearSub')}</p>
    <div class="cols">${years.map(g=>`<div data-tip="${g.key}: ${money(g.v)} · ${num(g.n)} ${t('works')}"><i style="height:${100*g.v/ymax}%"></i></div>`).join('')}</div>
    <div class="colx">${years.map((g,i)=>`<span>${years.length>8&&i%2?'':"'"+String(g.key).slice(2)}</span>`).join('')}</div></div>
   ${agencies.length>1?`<div class="card"><h3>${t('i_agency')}</h3><p class="sub">${t('i_agencySub')}</p>${barRows(agencies,{label:g=>t('a_'+g.key).split(' (')[0]})}</div>`:''}
   <div class="card"><h3>${t('i_fund')}</h3><p class="sub">${t('i_fundSub')}</p>${barRows(funds,{limit:7,stack:true})}</div>
   <div class="card wide"><h3>${t('i_proj')}</h3><p class="sub">${t('i_projSub')}</p>${barRows(projects.filter(g=>g.key!=null),{label:g=>DATA.projects[g.key],limit:10,action:'project',stack:true})}</div>
   <div class="card wide"><h3>${t('i_who')}</h3><p class="sub">${t('i_whoSub')}</p>
    <p class="stat">${cons.length?tf('i_conc',{p:`<b>${num(100*top10/(total||1))}</b>`,n:num(cons.length)}):''}</p>
    ${typeof contractorRows==='function'?contractorRows(L,total):barRows(cons,{label:cname,limit:15,action:'contractor',stack:true,sub:g=>num(100*g.v/(total||1),1)+'%'})}</div>
   <div class="card"><h3>${t('i_comp')}</h3><p class="sub">${t('i_compSub')}</p>
    <p class="stat">${bid.length?tf('i_compStat',{p:`<b>${num(100*single.length/bid.length)}</b>`,n:num(single.length),m:num(bid.length)}):t('i_none')}</p>${methodRows}${(()=>{const nb=L.filter(w=>w.aw&&w.aw>='2025-10'&&w.br==null&&(w.m==='OTM'||w.m==='LTM')).length;return nb?`<div class="caveat">${tf('i_compNote',{n:num(nb)})}</div>`:''})()}</div>
   <div class="card"><h3>${t('i_bigSingle')}</h3><p class="sub">${t('i_onebid')}</p>${flagRows(bigSingle,w=>meta(w)+` · ${esc(w.m||'')}`,5)}</div>
   <div class="card wide"><h3>${t('i_late')}</h3><p class="sub">${t('i_lateSub')}</p>
    <h3 style="font-size:14px;margin-top:6px">${t('i_lateOngoing')} (${num(lateOngoing.length)})</h3>
    ${flagRows(lateOngoing,w=>`<em>${span(w._d)} ${t('i_overdue')}</em> · ${t('i_planned')} ${dateFmt(w.ex)} · ${meta(w)}`,6)}
    <h3 style="font-size:14px;margin-top:14px">${t('i_lateDone')}</h3>
    <p class="stat">${doneBoth.length?tf('i_lateDoneStat',{p:`<b>${num(100*lateDone.length/doneBoth.length)}</b>`,n:num(lateDone.length),m:num(doneBoth.length),d:span(median(lateDone.map(w=>w._o)))}):t('i_none')}</p>
    ${flagRows(lateDone,w=>`<em>${span(w._o)} ${t('i_later')}</em> · ${meta(w)}`,5)}
    <div class="caveat">${t('i_lateCaveat')}</div>
    <h3 style="font-size:14px;margin-top:14px">${t('i_noRecord')}</h3>
    <p class="stat">${tf('i_noRecordStat',{n:`<b>${num(noRec.length)}</b>`,v:money(noRec.reduce((a,w)=>a+(w.v||0),0))||'—'})}</p>
    <div class="caveat">${t('i_noRecordCaveat')}</div></div>
   <div class="card"><h3>${t('i_slow')}</h3><p class="sub">${t('i_slowSub')}</p>
    <p class="stat">${awardGap.length?tf('i_slowStat',{d:`<b>${span(median(awardGap.map(w=>w._g)))}</b>`,n:num(slow.length)}):t('i_none')}</p>
    ${flagRows(slow,w=>`<em>${span(w._g)} ${t('i_took')}</em> · ${meta(w)}`,5)}</div>
   <div class="card"><h3>${t('i_retender')}</h3>
    <p class="stat">${tf('i_retenderStat',{n:`<b>${num(closed.length)}</b>`,p:num(100*closed.length/(L.length||1),1)})}</p>
    ${barRows(groupBy(closed,w=>w.raw).sort((a,b)=>b.n-a.n),{measure:'n'})}</div>
   ${typeof unitCostCard==='function'?unitCostCard(L):''}
   ${typeof facilityCard==='function'?facilityCard():''}
   <div class="card wide caveat" style="margin:0">${t('i_disclaimer')}</div>
  </div>`;
}
function openInsights(){$('insights').classList.add('open');renderInsights();$('ibody').scrollTop=0}
function closeInsights(){$('insights').classList.remove('open');$('tip').style.display='none'}
$('iclose').onclick=closeInsights;
$('ibody').addEventListener('click',e=>{
  const b=e.target.closest('[data-act]');if(!b)return;const k=b.dataset.key,a=b.dataset.act;
  if(a==='measure'){istate.measure=k;renderInsights();return}
  if(a==='csort'||a==='cmore'){if(a==='csort'){cstate.sort=k;cstate.shown=15}else cstate.shown+=30;const y=$('ibody').scrollTop;renderInsights();$('ibody').scrollTop=y;return}
  if(a==='facper'){facPer=k==='1';const y=$('ibody').scrollTop;renderInsights();$('ibody').scrollTop=y;return}
  if(a==='region'){if(b.dataset.level==='upazila'&&k!=='—'){state.upazila=k}else if(b.dataset.level==='district'&&k!=='—'){state.dist=k;state.upazila=''}else return}
  else if(a==='contractor'){const w=current.find(w=>w.ck===k);state.contractor={key:k,name:w?w.c:k};$('body').scrollTop=0}
  else if(a==='project'){state.project=k}
  else if(a==='rflag'){state.flag=state.flag===k?'':k}
  else if(a==='work'){closeInsights();select(k);return}
  state.selected=null;closeInsights();update();setSheet('half');
  if(mapReady&&current.length){let x0=180,x1=-180,z0=90,z1=-90;for(const w of current){x0=Math.min(x0,w.x);x1=Math.max(x1,w.x);z0=Math.min(z0,w.z);z1=Math.max(z1,w.z)}map.fitBounds([[x0,z0],[x1,z1]],{padding:pad(),maxZoom:13})}
});
/* tooltip for bars */
(function(){const tip=$('tip');
  const show=e=>{const el=e.target.closest('[data-tip]');if(!el){tip.style.display='none';return}tip.textContent=el.dataset.tip;tip.style.display='block';
    const x=Math.min(innerWidth-tip.offsetWidth-8,Math.max(8,e.clientX+12)),y=e.clientY-tip.offsetHeight-10;tip.style.left=x+'px';tip.style.top=(y<8?e.clientY+16:y)+'px'};
  $('ibody').addEventListener('pointermove',show);$('ibody').addEventListener('pointerdown',show);$('ibody').addEventListener('pointerleave',()=>tip.style.display='none');$('ibody').addEventListener('scroll',()=>tip.style.display='none');
})();
addEventListener('keydown',e=>{if(e.key==='Escape')closeInsights()});

/* ---- totals by area on the map: shaded upazilas, labelled with their total ---- */
let AREA_CENTERS=null,AREAS=null,areasLoading=false;
I18N.en.tl_title='Contract value by upazila';I18N.bn.tl_title='উপজেলা অনুযায়ী চুক্তিমূল্য';
function loadAreas(){
  if(AREAS||areasLoading)return;areasLoading=true;
  fetch(DDIR+'areas.geojson'+VQ).then(r=>r.json()).then(g=>{AREAS=g;
    // label point: centre of the largest polygon's bounding box, merged per upazila
    const best=new Map();
    for(const f of g.features)for(const poly of f.geometry.coordinates){const r=poly[0];let A=0,cx=0,cy=0;   // area centroid of the outer ring
      for(let i=0;i<r.length-1;i++){const k=r[i][0]*r[i+1][1]-r[i+1][0]*r[i][1];A+=k;cx+=(r[i][0]+r[i+1][0])*k;cy+=(r[i][1]+r[i+1][1])*k}
      const a=Math.abs(A/2),b=best.get(f.properties.u);if(A&&(!b||a>b.a))best.set(f.properties.u,{a,c:[cx/(3*A),cy/(3*A)]})}
    AREA_LABELS=new Map([...best].map(([u,b])=>[u,b.c]));updateTotals()}).catch(()=>{areasLoading=false});
}
let AREA_LABELS=null;
function updateTotals(){
  if(!mapReady||!map.getSource('totals'))return;
  loadAreas();
  $('tlegend').style.display=state.totals?'block':'none';
  const groups=state.totals?groupBy(current,w=>w.u||''):[],by=new Map(groups.map(g=>[g.key,g]));
  const tpc=istate.totalsPC&&POP,tv=g=>tpc?(popOf(g.key)?g.v/popOf(g.key):0):g.v;
  const named=groups.filter(g=>g.key),mx=Math.max(1e-9,...named.map(tv)),mn=named.length?Math.min(...named.map(tv)):0;
  if(AREAS)map.getSource('poly').setData({type:'FeatureCollection',features:AREAS.features.map(f=>{const g=by.get(f.properties.u);
    return {type:'Feature',geometry:f.geometry,properties:state.totals?{u:f.properties.u,q:g?(mx>mn?(tv(g)-mn)/(mx-mn):1):0}:{u:f.properties.u}}})});
  if(!state.totals){map.getSource('totals').setData(EMPTY);return}
  if(!AREA_CENTERS){AREA_CENTERS=new Map();for(const w of WORKS)if(w.pr==='upazila'&&w.u&&!AREA_CENTERS.has(w.u))AREA_CENTERS.set(w.u,[w.x,w.z]);
    const d=WORKS.find(w=>w.pr==='district');AREA_CENTERS.set('',d?[d.x,d.z]:[DATA.bbox[0],DATA.bbox[1]])}
  const short0=v=>'৳'+(v>=1e7?(v/1e7).toLocaleString('en-IN',{maximumFractionDigits:v>=1e9?0:1})+' cr':(v/1e5).toLocaleString('en-IN',{maximumFractionDigits:0})+' lakh');
  const dw=by.get('');$('tl-extra').textContent=dw&&!tpc?t('i_noarea')+': '+short0(dw.v):'';
  const short=v=>tpc?'৳'+Math.round(v).toLocaleString('en-IN'):short0(v);
  $('tl-seg').innerHTML=POP?`<button data-pc="0" aria-pressed="${!tpc}">${t('tl_total')}</button><button data-pc="1" aria-pressed="${!!tpc}">${t('i_byPC')}</button>`:'';
  $('tl-title').textContent=t('tl_title');$('tl-min').textContent=short(mn);$('tl-max').textContent=short(mx);
  const at=k=>(k&&AREA_LABELS&&AREA_LABELS.get(k))||AREA_CENTERS.get(k);
  map.getSource('totals').setData({type:'FeatureCollection',features:groups.filter(g=>g.key&&at(g.key)).map(g=>({type:'Feature',
    geometry:{type:'Point',coordinates:at(g.key)},properties:{u:g.key,name:g.key?g.key:'District-wide',label:short(tv(g)),r:26}}))});
}
applyI18n();if(typeof DATA!=='undefined'&&DATA)update(true);

$('tlegend').addEventListener('click',e=>{const b=e.target.closest('[data-pc]');if(!b)return;istate.totalsPC=b.dataset.pc==='1';updateTotals()});
