/* Unit costs: taka per km of road or per metre of bridge, always inflation-adjusted, compared with similar works.
   Quantities come from scrapers/build_flags.py ("q" amount, "qu" unit, "wt" work type). Uses globals from index.html and insights.js. */
const USTR={
 en:{uc:'Unit cost',uc_km:'per km',uc_m:'per metre',uc_len_km:'km',uc_len_m:'m',
  uc_road_new:'Road: new or improved',uc_road_rehab:'Road: rehabilitation',uc_road_maint:'Road: maintenance',uc_bridge_new:'Bridge: new',uc_bridge_repair:'Bridge: repair',
  uc_typical:'Typical for {g}: {v} (middle half {a} to {b}, {n} works)',uc_ratio:'{x}× typical',uc_adj:'inflation-adjusted',
  uc_card:'Unit costs',uc_cardSub:'Contract value per km of road or per metre of bridge, in {fy} prices, for works whose title states a length. The bar shows the middle half of works; the figure is the median.',
  uc_stat:'{n} works here have a length in the title.',uc_high:'Highest compared with similar works',
  uc_note:'Lengths are read from titles, so a package with several parts, or a road work that includes bridges or drains, gives a rough figure. Width, surface and site conditions differ too. Treat a high figure as a reason to read the tender, not as a finding.'},
 bn:{uc:'একক ব্যয়',uc_km:'প্রতি কিমি',uc_m:'প্রতি মিটার',uc_len_km:'কিমি',uc_len_m:'মি',
  uc_road_new:'সড়ক: নতুন বা উন্নয়ন',uc_road_rehab:'সড়ক: পুনর্বাসন',uc_road_maint:'সড়ক: রক্ষণাবেক্ষণ',uc_bridge_new:'সেতু: নতুন',uc_bridge_repair:'সেতু: মেরামত',
  uc_typical:'{g} এর জন্য সাধারণ: {v} (মাঝের অর্ধেক {a} থেকে {b}, {n} টি কাজ)',uc_ratio:'সাধারণের {x} গুণ',uc_adj:'মূল্যস্ফীতি-সমন্বিত',
  uc_card:'একক ব্যয়',uc_cardSub:'শিরোনামে দৈর্ঘ্য উল্লেখ থাকা কাজের প্রতি কিমি সড়ক বা প্রতি মিটার সেতুর চুক্তিমূল্য, {fy} সালের দামে। দণ্ডটি মাঝের অর্ধেক কাজ দেখায়; সংখ্যাটি মধ্যমা।',
  uc_stat:'এখানে {n} টি কাজের শিরোনামে দৈর্ঘ্য আছে।',uc_high:'একই ধরনের কাজের তুলনায় সবচেয়ে বেশি',
  uc_note:'দৈর্ঘ্য শিরোনাম থেকে নেওয়া, তাই একাধিক অংশের প্যাকেজ বা সেতু-ড্রেনসহ সড়কের কাজে হিসাবটি আনুমানিক। প্রস্থ, উপরিতল ও স্থানের অবস্থাও ভিন্ন হয়। বেশি সংখ্যা দরপত্রটি পড়ে দেখার কারণ, কোনো সিদ্ধান্ত নয়।'}
};
Object.assign(I18N.en,USTR.en);Object.assign(I18N.bn,USTR.bn);
const ucOf=w=>w.q&&w.vn?w.vn*(w.pm||1)/w.q:null;                      // always in the base year's prices
const ucGroup=w=>(w.qu==='km'?'road':'bridge')+'_'+w.wt;
const ucName=(g,a)=>t('uc_'+g)+(a?' · '+t('a_'+a).split(' (')[0]:'');
const quart=v=>{const s=[...v].sort((a,b)=>a-b),n=s.length,at=p=>s[Math.min(n-1,Math.floor(p*n))];return {n,med:median(s),q1:at(.25),q3:at(.75)}};
let UCS=null;                                                         // typical values over all works: by group and agency, and by group
function ucStats(){
  if(UCS)return UCS;
  const m=new Map();
  for(const w of WORKS){const u=ucOf(w);if(!u)continue;for(const k of [ucGroup(w)+'|'+w.a,ucGroup(w)]){if(!m.has(k))m.set(k,[]);m.get(k).push(u)}}
  UCS=new Map([...m].map(([k,v])=>[k,quart(v)]));return UCS;
}
function ucTypical(w){const S=ucStats(),a=S.get(ucGroup(w)+'|'+w.a),g=S.get(ucGroup(w));
  return a&&a.n>=20?{...a,name:ucName(ucGroup(w),w.a)}:g&&g.n>=10?{...g,name:ucName(ucGroup(w))}:null}
function unitRow(w){
  const u=ucOf(w);if(!u)return '';
  const T=ucTypical(w),per=t('uc_'+w.qu);
  return `<dt>${t('uc')}</dt><dd>${money(Math.round(u))} ${per} <span style="color:var(--muted)">· ${num(w.q,2)} ${t('uc_len_'+w.qu)} · ${t('uc_adj')}</span>`+
    (T?`<br><span style="color:var(--muted);font-size:12.5px">${esc(tf('uc_typical',{g:T.name,v:money(Math.round(T.med))+' '+per,a:money(Math.round(T.q1)),b:money(Math.round(T.q3)),n:num(T.n)}))}</span>`:'')+`</dd>`;
}
function unitCostCard(L){
  const it=L.filter(w=>ucOf(w));
  if(!it.length)return '';
  const by=new Map();for(const w of it){const k=ucGroup(w)+'|'+w.a;if(!by.has(k))by.set(k,[]);by.get(k).push(ucOf(w))}
  const order=['road_new','road_rehab','road_maint','bridge_new','bridge_repair'];
  const rows=[...by].map(([k,v])=>({g:k.split('|')[0],a:k.split('|')[1],...quart(v)})).filter(r=>r.n>=5).sort((x,y)=>order.indexOf(x.g)-order.indexOf(y.g)||y.n-x.n);
  const html=order.map(g=>{const rs=rows.filter(r=>r.g===g);if(!rs.length)return '';const mx=Math.max(...rs.map(r=>r.q3)),per=t(g.startsWith('road')?'uc_km':'uc_m');
    return `<h3 style="font-size:14px;margin-top:12px">${t('uc_'+g)} <small style="font-weight:400;color:var(--muted)">· ${per}</small></h3>`+rs.map(r=>{const lab=t('a_'+r.a).split(' (')[0];
      return `<div class="brow"><span class="nm" title="${esc(lab)}">${esc(lab)}<small>${num(r.n)} ${t('works')}</small></span>
       <span class="track" data-tip="${esc(lab)}: ${money(Math.round(r.q1))} – ${money(Math.round(r.q3))}"><i style="margin-left:${100*r.q1/mx}%;width:${Math.max(1,100*(r.q3-r.q1)/mx)}%;border-radius:4px"></i></span>
       <span class="vl">${money(Math.round(r.med))}<small>${money(Math.round(r.q1))} – ${money(Math.round(r.q3))}</small></span></div>`}).join('')}).join('');
  const high=it.filter(w=>!w.qm&&(w.qu==='km'?w.q>=.2:w.q>=10)).map(w=>{const T=ucTypical(w);return T?(w._ux=ucOf(w)/T.med,w):null}).filter(w=>w&&w._ux>=2).sort((a,b)=>b._ux-a._ux);
  return `<div class="card wide"><h3>${t('uc_card')}</h3><p class="sub">${tf('uc_cardSub',{fy:DATA.prices?DATA.prices.label:''})}</p>
    <p class="stat">${tf('uc_stat',{n:`<b>${num(it.length)}</b>`})}</p>${html}
    ${high.length?`<h3 style="font-size:14px;margin-top:14px">${t('uc_high')} (${num(high.length)})</h3>${flagRows(high,w=>`<em>${tf('uc_ratio',{x:num(w._ux,1)})}</em> · ${money(Math.round(ucOf(w)))} ${t('uc_'+w.qu)} · ${num(w.q,2)} ${t('uc_len_'+w.qu)} · ${esc(w.u||t('district'))}${w.c?' · '+esc(w.c):''}`,6)}`:''}
    <div class="caveat">${t('uc_note')}</div></div>`;
}
