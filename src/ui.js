'use strict';
const $=id=>document.getElementById(id);
const data=JSON.parse($('dataset').textContent), options=Retail.catalog(data.orders);
const months=['January','February','March','April','May','June','July','August','September','October','November','December'];
const monthName=(key,short=false)=>months[Number(key.slice(5,7))-1].slice(0,short?3:20);
const dayLabel=key=>Number(key.slice(-2))+' '+monthName(key,true);
const rangeText=dates=>dates.length?(dates.length===1?dayLabel(dates[0]):dayLabel(dates[0])+' – '+dayLabel(dates.at(-1)))+' '+dates[0].slice(0,4):'No matching dates';
const formatMoney=new Intl.NumberFormat('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
const money=n=>formatMoney.format(n/100), pct=n=>n===null?'N/A':(100*n).toFixed(2)+'%';
const icon=name=>'<svg aria-hidden="true"><use href="#i-'+name+'"/></svg>';
const escapeHTML=value=>String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const names={month:'All months',region:'All regions',category:'All categories'};
let view, measure='margin';
function optionText(key,v){
  if(v==='All')return names[key];
  return key==='month'?monthName(v)+' '+v.slice(0,4):v;
}
const scope=()=>Retail.keys.map(k=>optionText(k,view.filters[k])).join(' · ');
function spark(group,key,color){
  if(group.length<2||group.some(g=>g[key]===null))return '';
  const values=group.map(g=>g[key]), lo=Math.min(...values),hi=Math.max(...values);
  const points=values.map((v,i)=>[3+i*87/(values.length-1), hi===lo?16:25-20*(v-lo)/(hi-lo)]);
  const [x,y]=points.at(-1);
  return `<svg aria-hidden="true" viewBox="0 0 96 32"><path d="M${points.join(' L')} V31 H3Z" fill="${color}" opacity=".09"/><polyline points="${points.join(' ')}" fill="none" stroke="${color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/><circle cx="${x}" cy="${y}" r="2.7" fill="${color}"/></svg>`;
}
function cards(){
  const a=view.actual,n=a.count;
  const definitions=[
    ['Net sales','bag','sales',money(a.sales),(n-a.returns)+' non-returned orders','#80ebc2'],
    ['Gross profit','trend','profit',money(a.profit),money(a.cost)+' cost','#7058c8'],
    ['Gross margin','pct','margin',pct(a.margin),a.sales?'Profit ÷ net sales':'Zero net sales','#068676'],
    ['Return rate','undo','rate',pct(a.rate),a.returns+' of '+n+' orders','#bf701e']
  ];
  $('cards').innerHTML=definitions.map(([title,symbol,k,v,note,color])=>
    `<article class="card"><div class="khead"><h3>${title}</h3><div class="kicon">${icon(symbol)}</div></div>
      <strong id="value-${k}">${n?v:'—'}</strong><div class="kfoot"><span>${n?note:'No matching orders'}</span>${spark(view.monthly,k,color)}</div></article>`).join('');
}
const series=[['sales','Net sales','#008879'],['profit','Gross profit','#6952c4']];
function lineChart(){
  if(!view.actual.count)return;
  const groups=view.monthly;
  const width=Math.max(235,Math.round($('plot').getBoundingClientRect().width));
  const tight=width<500, height=tight?190:211, x0=tight?38:54,x1=width-(tight?22:45),y0=17,y1=height-29;
  const max=Math.max(...groups.map(g=>g.sales),1);
  const power=10**Math.floor(Math.log10(max/4));
  const tick=([1,1.25,1.5,2,2.5,3,4,5,6,8,10].find(n=>n*power*4>=max)||10)*power;
  const x=i=>groups.length===1?(x0+x1)/2:x0+(x1-x0)*i/(groups.length-1);
  const y=v=>y1-(v/(tick*4))*(y1-y0);
  const tickText=v=>v>=100000?(v/100000)+'k':(v/100).toLocaleString('en-US');
  const label=(tx,ty,str,fill='#5e7079',anchor='middle',w=450,size=11)=>
    `<text x="${tx}" y="${ty}" fill="${fill}" text-anchor="${anchor}" font-size="${size}" font-weight="${w}">${str}</text>`;
  let parts=`<defs><linearGradient id="lineArea" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#23ab96" stop-opacity=".16"/><stop offset="1" stop-color="#23ab96" stop-opacity=".01"/></linearGradient></defs>`;
  for(let i=0;i<=4;i++){
    const yy=y(tick*i);
    parts+=`<path d="M${x0},${yy}H${x1}" stroke="#dfe7e9" stroke-dasharray="${i?'3 4':'none'}"/>`;
    parts+=label(x0-8,yy+4,tickText(tick*i),'#5f717b','end',450,tight?10:11);
  }
  groups.forEach((g,i)=>parts+=label(x(i),height-6,monthName(g.name,true)));
  for(const [key,title,color] of series){
    const points=groups.map((g,i)=>[x(i),y(g[key])]);
    const high=Math.max(...groups.map(g=>g[key]));
    if(points.length>1){
      if(key==='sales')parts+=`<path d="M${points.join(' L')} V${y1} H${x0}Z" fill="url(#lineArea)"/>`;
      parts+=`<polyline points="${points.join(' ')}" fill="none" stroke="${color}" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>`;
    }
    groups.forEach((g,i)=>{
      const [px,py]=points[i];
      parts+=`<circle cx="${px}" cy="${py}" r="4.3" fill="white" stroke="${color}" stroke-width="2.5"/>`;
      if(g[key]===high && g[key]>0 && groups.findIndex(v=>v[key]===high)===i){
        const amount=money(g[key]).replace(/\.00$/,'');
        const xx=Math.max(x0+25,Math.min(width-34,px));
        const top=key==='sales'||g.sales-g.profit>tick*.65;
        parts+=label(xx,py+(top?-10:18),amount,color,'middle',680,tight?10:12);
      }
    });
  }
  groups.forEach((g,i)=>{
    const xx=i?(x(i-1)+x(i))/2:x0-6;
    const end=i===groups.length-1?x1+6:(x(i)+x(i+1))/2;
    parts+=`<rect class="hit" tabindex="0" aria-label="${monthName(g.name)}. Net sales ${money(g.sales)}. Gross profit ${money(g.profit)}." data-i="${i}" x="${xx}" y="0" width="${end-xx}" height="${height}"/>`;
  });
  $('plot').innerHTML=`<svg viewBox="0 0 ${width} ${height}" role="group" aria-label="Net sales and gross profit by month in CU">${parts}</svg><div class="tip" hidden></div>`;
  const tip=$('plot').querySelector('.tip');
  $('plot').querySelectorAll('.hit').forEach(el=>{
    const i=Number(el.dataset.i),g=groups[i];
    function show(){
      tip.innerHTML=`<strong>${monthName(g.name)} ${g.name.slice(0,4)}</strong><br>Net sales &nbsp; ${money(g.sales)}<br>Gross profit &nbsp; ${money(g.profit)}<br>Margin &nbsp; ${pct(g.margin)}`;
      tip.hidden=false;
      tip.style.left=Math.max(2,Math.min(width-tip.offsetWidth-2,x(i)+(x(i)<width/2?12:-tip.offsetWidth-12)))+'px';
      tip.style.top='30px';
    }
    for(const ev of ['pointerenter','focus','click'])el.addEventListener(ev,show);
    for(const ev of ['pointerleave','blur'])el.addEventListener(ev,()=>tip.hidden=true);
  });
  let note='';
  if(groups.length===1)note=monthName(groups[0].name)+' is the only month in this selection. Choose All months to compare trends.';
  else{
    const best=k=>groups.reduce((a,b)=>b[k]>a[k]?b:a);
    const sale=best('sales'),profit=best('profit');
    if(profit.name===sale.name)note=monthName(sale.name)+' led both net sales and gross profit.';
    else note=monthName(sale.name)+' led sales. '+monthName(profit.name)+' earned '+money(profit.profit-sale.profit)+' CU more gross profit than '+monthName(sale.name)+'.';
  }
  $('trend-note').textContent=note;
}
function categoryChart(){
  const margin=measure==='margin';
  for(const k of ['margin','profit'])$(k).setAttribute('aria-pressed',String(k===measure));
  const ranked=[...view.categories].sort((a,b)=>(b[measure]??-1)-(a[measure]??-1));
  const valid=ranked.filter(g=>g[measure]!==null);
  const scale=margin?Math.max(.1,Math.ceil((valid[0]?.margin||0)*10)/10):Math.max(1,valid[0]?.profit||0);
  $('bars').innerHTML=ranked.map(g=>`<div class="cat ${margin?'':'violet'}"><div class="barline"><span>${escapeHTML(g.name)}</span><strong>${margin?pct(g.margin):money(g.profit)+' CU'}</strong></div><div class="track"><span style="width:${100*g[measure]/scale}%"></span></div></div>`).join('');
  let note='Margin is unavailable because net sales are zero.';
  if(valid.length>=2){
    const a=valid[0],b=valid.at(-1),delta=a[measure]-b[measure];
    note=a.name+' leads '+b.name+' by '+(margin?(delta*100).toFixed(2)+' percentage points.':money(delta)+' CU in profit.');
  }else if(valid.length===1)note=valid[0].name+' generated '+money(valid[0].profit)+' CU in gross profit.';
  $('cat-note').textContent=note;
}

function regionTable(){
  const list=[...view.regions].sort((a,b)=>b.sales-a.sales);
  const fields=['Region','Valid orders','Returns','Net sales (CU)','Gross profit (CU)','Gross margin','Return rate'];
  const lines=list.map(g=>{
    const bar=`<span class="meter"><span style="width:${100*g.sales/(list[0].sales||1)}%"></span></span><span class="num">${money(g.sales)}</span>`;
    return '<tr>'+[escapeHTML(g.name),g.count,g.returns,bar,money(g.profit),pct(g.margin),pct(g.rate)].map((v,i)=>`<td data-label="${fields[i]}">${v}</td>`).join('')+'</tr>';
  });
  $('regional').innerHTML='<table><thead><tr>'+fields.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+lines.join('')+'</tbody></table>';
}
function comparison(){
  const {actual:a,expected:b,ok}=view;
  const items=[['sales','Net sales',money],['profit','Gross profit',money],['margin','Gross margin',pct],['rate','Return rate',pct],['count','Orders',String],['returns','Returns',String]];
  const rows=items.map(([k,title,f])=>{
    const rate=k==='margin'||k==='rate';
    const delta=(a[k]===null||b[k]===null)?'N/A':rate?((a[k]-b[k])*100).toFixed(2)+' pp':f(a[k]-b[k]);
    return `<tr><td>${title}</td><td>${f(b[k])}</td><td>${f(a[k])}</td><td>${delta}</td></tr>`;
  }).join('');
  $('compare').innerHTML=`<div class="badgestatus ${ok?'':'warn'}">${!ok?'Check the differences below':a.count?'The dashboard matches Task 2':'Both datasets contain no matching orders'}</div>
  <p>${escapeHTML(scope())}</p>
  <div class="tabwrap"><table><thead><tr><th>Measure</th><th>Task 2</th><th>Dashboard</th><th>Difference</th></tr></thead><tbody>${rows}</tbody></table></div>
  <p>Amounts use CU. Rate differences use percentage points (pp). N/A means the rate has no denominator.</p>
  <p>The dashboard adds cleaned orders. The reference adds the matching month, region and category totals from Task 2.</p>`;
  const s=data.source;
  $('method').innerHTML=`<p>From ${s.raw} source rows, we removed ${s.copies} exact copies and set aside ${s.excluded} rows with invalid dates or missing prices. We standardized ${s.relabeled} category names. Each accepted order counts once.</p>
  <p>Net sales and cost equal the quantity times the unit price or unit cost for non-returned orders. Gross profit equals net sales less cost. Gross margin divides total gross profit by total net sales.</p>
  <p>Return rate divides returned orders by all valid orders. A zero-sales group has no margin. A group with no orders has no rates. The data ends on 30 May 2026, so May could be incomplete.</p>`;
}
function render(){
  const filters=Object.fromEntries(Retail.keys.map(k=>[k,$(k).value]));
  view=Retail.view(data,filters);
  const a=view.actual;
  for(const k of Retail.keys)$(k).classList.toggle('chosen',filters[k]!=='All');
  $('period').textContent=rangeText(view.dates);
  $('order-count').textContent=a.count+' valid orders';
  $('audit').classList.toggle('warn',!view.ok);
  $('export').disabled=!a.count;
  $('scope').textContent='Source period  ·  1 Jan – 30 May 2026';
  $('empty').hidden=!!a.count;
  $('content').hidden=!a.count;
  $('empty-line').textContent=scope()+'. Change any filter or show all orders.';
  cards(); comparison();
  if(a.count){lineChart();categoryChart();regionTable()}
  else for(const id of ['plot','bars','regional','cat-note','trend-note'])$(id).replaceChildren();
  $('feedback').textContent=a.count?scope()+'. Net sales '+money(a.sales)+'. Gross profit '+money(a.profit)+'. Margin '+pct(a.margin)+'. Return rate '+pct(a.rate):'No orders match these filters.';
}
function reset(){
  const initial=Retail.defaults();
  for(const k of Retail.keys)$(k).value=initial[k];
  measure='margin';render();
}
for(const k of Retail.keys){
  for(const v of options[k])$(k).add(new Option(optionText(k,v),v));
  $(k).addEventListener('change',render);
}
$('filters').onsubmit=e=>e.preventDefault();
$('reset').onclick=reset;
$('clear').onclick=()=>{reset();$('month').focus()};
$('audit').onclick=()=>$('detail').showModal();
$('close').onclick=()=>$('detail').close();
$('detail').onclick=e=>{if(e.target===$('detail')&&e.clientX<$('detail').getBoundingClientRect().left)$('detail').close()};
for(const k of ['margin','profit'])$(k).onclick=()=>{measure=k;categoryChart()};
$('export').onclick=()=>{
  const a=view.actual;
  if(!a.count)return;
  const select=Retail.keys.map(k=>view.filters[k]);
  const records=[['month_filter','region_filter','category_filter','breakdown','group','orders','returns','net_sales_cu','cost_cu','gross_profit_cu','margin_pct','return_rate_pct']];
  for(const [title,items] of [['Total',[a]],['Month',view.monthly],['Region',view.regions],['Category',view.categories]]){
    for(const item of items)records.push([...select,title,item.name||'Selected orders',item.count,item.returns,(item.sales/100).toFixed(2),(item.cost/100).toFixed(2),(item.profit/100).toFixed(2),pct(item.margin),pct(item.rate)]);
  }
  const csv=records.map(r=>r.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n';
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  const link=document.createElement('a');link.href=url;link.download='Retail_'+select.join('_')+'.csv';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),5000);
};
let timer;
window.addEventListener('resize',()=>{clearTimeout(timer);timer=setTimeout(lineChart,90)});
window.addEventListener('beforeprint',lineChart);
window.addEventListener('afterprint',lineChart);
reset();
