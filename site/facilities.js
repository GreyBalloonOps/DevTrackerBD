/* Facility layers (what exists on the ground) from LGED's GIS portal. Uses globals from index.html and insights.js. */
const FGROUPS={schools:{color:'#6a4ce2',kinds:['primary_govt','primary_other','madrasa','high_school','college']},
  health:{color:'#d63b3c',kinds:['health_complex','fwc','clinic']},
  markets:{color:'#b9770e',kinds:['growth_centre','market']},
  shelters:{color:'#00917a',kinds:['shelter']},
  fother:{color:'#5d6b73',kinds:['post_office','housing']}};
const KIND_GROUP={};for(const [g,v] of Object.entries(FGROUPS))v.kinds.forEach(k=>KIND_GROUP[k]=g);
Object.assign(I18N.en,{layers:'Layers',l_title:'Show on the map',l_sub:'Existing facilities from LGED\'s GIS maps',schools:'Schools and colleges',health:'Health facilities',markets:'Markets and growth centres',shelters:'Cyclone shelters',fother:'Post offices, housing projects',
  k_primary_govt:'Government primary school',k_primary_other:'Other primary school',k_madrasa:'Madrasa',k_high_school:'High school',k_college:'College',k_health_complex:'Hospital / health complex',k_fwc:'Family welfare centre',k_clinic:'Community clinic',k_growth_centre:'Growth centre',k_market:'Rural market',k_shelter:'Cyclone shelter',k_post_office:'Post office',k_housing:'Housing project',
  f_card:'What exists on the ground',f_cardSub:'Facilities per upazila in LGED\'s GIS maps. Compare with where the money goes above.',
  c_pg:'Govt primary',c_po:'Other primary',c_md:'Madrasa',c_hs:'High school',c_co:'College',c_hc:'Health centres',c_cc:'Community clinics',c_mk:'Markets',c_cs:'Cyclone shelters',c_total:'Total',f_count:'Count',f_per:'Per 10,000 people',
  f_caveat:'LGED\'s public map was last updated in December 2023, and it does not say when each facility was surveyed. Schools have no names in the source. Health centres combine hospitals, health complexes and family welfare centres.'});
Object.assign(I18N.bn,{layers:'স্তর',l_title:'ম্যাপে দেখান',l_sub:'এলজিইডির জিআইএস ম্যাপের বিদ্যমান স্থাপনা',schools:'বিদ্যালয় ও কলেজ',health:'স্বাস্থ্য স্থাপনা',markets:'বাজার ও গ্রোথ সেন্টার',shelters:'ঘূর্ণিঝড় আশ্রয়কেন্দ্র',fother:'ডাকঘর, আবাসন প্রকল্প',
  k_primary_govt:'সরকারি প্রাথমিক বিদ্যালয়',k_primary_other:'অন্যান্য প্রাথমিক বিদ্যালয়',k_madrasa:'মাদ্রাসা',k_high_school:'মাধ্যমিক বিদ্যালয়',k_college:'কলেজ',k_health_complex:'হাসপাতাল / স্বাস্থ্য কমপ্লেক্স',k_fwc:'পরিবার কল্যাণ কেন্দ্র',k_clinic:'কমিউনিটি ক্লিনিক',k_growth_centre:'গ্রোথ সেন্টার',k_market:'গ্রামীণ বাজার',k_shelter:'ঘূর্ণিঝড় আশ্রয়কেন্দ্র',k_post_office:'ডাকঘর',k_housing:'আবাসন প্রকল্প',
  f_card:'মাঠে কী আছে',f_cardSub:'এলজিইডির জিআইএস ম্যাপ অনুযায়ী উপজেলাভিত্তিক স্থাপনা। উপরের ব্যয়ের সাথে তুলনা করুন।',
  c_pg:'সরকারি প্রাথমিক',c_po:'অন্যান্য প্রাথমিক',c_md:'মাদ্রাসা',c_hs:'মাধ্যমিক',c_co:'কলেজ',c_hc:'স্বাস্থ্য কেন্দ্র',c_cc:'কমিউনিটি ক্লিনিক',c_mk:'বাজার',c_cs:'আশ্রয়কেন্দ্র',c_total:'মোট',f_count:'সংখ্যা',f_per:'প্রতি ১০,০০০ জনে',
  f_caveat:'এলজিইডির উন্মুক্ত ম্যাপ সর্বশেষ ডিসেম্বর ২০২৩-এ হালনাগাদ; কোন স্থাপনা কবে জরিপ হয়েছে তা উল্লেখ নেই। উৎসে বিদ্যালয়ের নাম নেই। স্বাস্থ্য কেন্দ্রে হাসপাতাল, স্বাস্থ্য কমপ্লেক্স ও পরিবার কল্যাণ কেন্দ্র একত্রে।'});

let FAC=null,facOn=new Set(),facPopup=null,facPer=false;
fetch(DDIR+'facilities.json'+VQ).then(r=>r.json()).then(d=>{FAC=d.rows;addFacLayer();if(typeof DATA!=='undefined'&&DATA)renderChips();if($('insights').classList.contains('open'))renderInsights()}).catch(()=>{});

function addFacLayer(){
  if(!FAC||!map||!mapReady){setTimeout(addFacLayer,400);return}
  if(map.getSource('fac'))return;
  map.addSource('fac',{type:'geojson',data:{type:'FeatureCollection',features:FAC.map(r=>({type:'Feature',geometry:{type:'Point',coordinates:[r[1],r[2]]},properties:{k:r[0],g:KIND_GROUP[r[0]],n:r[3],u:r[4]}}))}});
  map.addLayer({id:'fac',type:'circle',source:'fac',filter:['in',['get','g'],['literal',[]]],paint:{
    'circle-color':['match',['get','g'],...Object.entries(FGROUPS).flatMap(([g,v])=>[g,v.color]),'#888'],
    'circle-radius':['interpolate',['linear'],['zoom'],8,2.2,11,4,14,7],'circle-stroke-color':'#fff','circle-stroke-width':['interpolate',['linear'],['zoom'],8,.5,12,1.4],'circle-opacity':.9}},
    map.getLayer('areas')?'areas':undefined);
  map.on('click','fac',e=>{
    if(map.queryRenderedFeatures(e.point,{layers:['pt','clusters','areas']}).length)return;
    const p=e.features[0].properties;if(facPopup)facPopup.remove();
    facPopup=new maplibregl.Popup({closeButton:false,maxWidth:'240px'}).setLngLat(e.features[0].geometry.coordinates)
      .setHTML(`<b>${esc(t('k_'+p.k))}</b>${p.n&&p.n.toLowerCase()!==t('k_'+p.k).toLowerCase()?'<br>'+esc(p.n):''}<br><span style="color:#5d6b73">${esc(p.u)}</span>`).addTo(map)});
  map.on('mouseenter','fac',()=>map.getCanvas().style.cursor='pointer');map.on('mouseleave','fac',()=>map.getCanvas().style.cursor='');
  applyFac();
}
function applyFac(){if(mapReady&&map.getLayer('fac'))map.setFilter('fac',['in',['get','g'],['literal',[...facOn]]])}
function renderLayerPanel(){
  const counts={};(FAC||[]).forEach(r=>{const g=KIND_GROUP[r[0]];counts[g]=(counts[g]||0)+1});
  $('layers').innerHTML=`<b>${t('l_title')}</b><small>${t('l_sub')}</small>`+Object.keys(FGROUPS).map(g=>
    `<label><input type="checkbox" data-g="${g}" ${facOn.has(g)?'checked':''}><i style="background:${FGROUPS[g].color}"></i><span>${t(g)}</span><em>${num(counts[g]||0)}</em></label>`).join('');
}
function toggleLayerPanel(force){const el=$('layers'),open=force??!el.classList.contains('open');if(open)renderLayerPanel();el.classList.toggle('open',open)}
$('layers').addEventListener('change',e=>{const g=e.target.dataset.g;if(!g)return;e.target.checked?facOn.add(g):facOn.delete(g);applyFac();renderChips()});
document.addEventListener('pointerdown',e=>{if(!e.target.closest('#layers')&&!e.target.closest('#lopen'))toggleLayerPanel(false)});

/* Insights card: facility counts per upazila */
function facilityCard(){
  if(!FAC||!FAC.length)return '';
  const cols=[['c_pg',['primary_govt']],['c_po',['primary_other']],['c_md',['madrasa']],['c_hs',['high_school']],['c_co',['college']],['c_hc',['health_complex','fwc']],['c_cc',['clinic']],['c_mk',['growth_centre','market']],['c_cs',['shelter']]];
  const by=new Map();for(const r of FAC){let m=by.get(r[4]);if(!m)by.set(r[4],m={});m[r[0]]=(m[r[0]]||0)+1}
  const per=facPer&&typeof POP!=='undefined'&&POP,raw=(m,ks)=>ks.reduce((a,k)=>a+(m[k]||0),0);
  const ups=[...by.keys()].sort(),cellU=(u,ks)=>per?(popOf(u)?raw(by.get(u),ks)/popOf(u)*1e4:0):raw(by.get(u),ks),fmt=v=>per?num(v,1):num(v);
  const totPop=per?ups.reduce((a,u)=>a+popOf(u),0):0;
  const maxes=cols.map(([,ks])=>Math.max(1e-9,...ups.map(u=>cellU(u,ks))));
  const rows=ups.map(u=>`<tr${state.upazila===u?' class="on"':''}><th>${esc(u)}</th>${cols.map(([,ks],i)=>{const v=cellU(u,ks);return `<td style="background:rgba(23,107,109,${(0.32*v/maxes[i]).toFixed(3)})">${fmt(v)}</td>`}).join('')}</tr>`).join('');
  const tot=`<tr class="tot"><th>${t('c_total')}</th>${cols.map(([,ks])=>`<td>${(()=>{const n=ups.reduce((a,u)=>a+raw(by.get(u),ks),0);return per?(totPop?num(n/totPop*1e4,1):'—'):num(n)})()}</td>`).join('')}</tr>`;
  return `<div class="card wide"><h3>${t('f_card')}</h3><p class="sub">${t('f_cardSub')}</p>
    ${typeof POP!=='undefined'&&POP?`<div class="seg"><button data-act="facper" data-key="0" aria-pressed="${!per}">${t('f_count')}</button><button data-act="facper" data-key="1" aria-pressed="${!!per}">${t('f_per')}</button></div>`:''}
    <div class="tscroll"><table class="ftable"><thead><tr><th></th>${cols.map(([c])=>`<th>${t(c)}</th>`).join('')}</tr></thead><tbody>${rows}${tot}</tbody></table></div>
    <div class="caveat">${t('f_caveat')}</div></div>`;
}
if(typeof DATA!=='undefined'&&DATA)renderChips();
