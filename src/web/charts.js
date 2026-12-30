// 共用圖表元件：純 SVG，不依賴外部函式庫，離線可開
const NS='http://www.w3.org/2000/svg';
function S(tag,at,parent,text){const e=document.createElementNS(NS,tag);for(const k in at)e.setAttribute(k,at[k]);if(text!=null)e.textContent=text;if(parent)parent.appendChild(e);return e}
function H(tag,at,parent,text){const e=document.createElement(tag);for(const k in at||{})e.setAttribute(k,at[k]);if(text!=null)e.textContent=text;if(parent)parent.appendChild(e);return e}
const tip=H('div',{id:'tip',role:'status'},document.body);
function showTip(t,x,y){tip.textContent=t;tip.style.display='block';const r=tip.getBoundingClientRect();tip.style.left=Math.max(4,Math.min(x+14,innerWidth-r.width-6))+'px';tip.style.top=(y+14+r.height>innerHeight?y-r.height-10:y+14)+'px'}
function hideTip(){tip.style.display='none'}
function bindTip(e,t){e.setAttribute('tabindex','0');e.setAttribute('role','img');e.setAttribute('aria-label',t.replace(/\n/g,'，'));
  e.addEventListener('pointermove',v=>showTip(t,v.clientX,v.clientY));e.addEventListener('pointerleave',hideTip);
  e.addEventListener('focus',()=>{const r=e.getBoundingClientRect();showTip(t,r.left+r.width/2,r.top)});e.addEventListener('blur',hideTip)}
function ticks(lo,hi,n=5){const raw=(hi-lo)/n||1,p=10**Math.floor(Math.log10(raw)),m=raw/p,s=(m<1.5?1:m<3?2:m<7?5:10)*p,o=[];for(let v=Math.ceil(lo/s-1e-9)*s;v<=hi+s*1e-9;v+=s)o.push(+v.toFixed(10));return o}
function legend(el,series,line){const d=H('div',{class:'legend'},el);series.forEach(s=>{const x=H('span',{},d);const i=H('i',line?{class:'ln'}:{},x);i.style.background=s.color;x.append(s.name)})}
function table(el,head,rows,label='看表格數字'){const d=H('details',{},el);H('summary',{},d,label);fillTable(H('div',{class:'scroll'},d),head,rows)}
function fillTable(el,head,rows){const t=H('table',{},el),tr=H('tr',{},H('thead',{},t));const num=head.map((_,j)=>rows.length&&rows.every(r=>typeof r[j]==='number'||/^[−-]?[\d.,]+%?$|^—$/.test(r[j])));
  head.forEach((h,j)=>H('th',num[j]?{class:'n'}:{},tr,h));const b=H('tbody',{},t);rows.forEach(r=>{const q=H('tr',{},b);r.forEach((c,j)=>H('td',num[j]?{class:'n'}:{},q,typeof c==='number'?c.toLocaleString('en-US'):c))})}
// 依容器寬度繪製，視窗改變時重畫
function responsive(el,h,draw){const box=H('div',{},el);let last=0;const go=()=>{const w=Math.round(box.clientWidth);if(!w||w===last)return;last=w;box.replaceChildren();draw(S('svg',{viewBox:`0 0 ${w} ${h}`,height:h},box),w)};new ResizeObserver(go).observe(box);go()}
const top4=(x,y,w,h)=>{const r=Math.min(4,w/2,h);return h<=0?'':`M${x},${y+h}V${y+r}Q${x},${y} ${x+r},${y}H${x+w-r}Q${x+w},${y} ${x+w},${y+r}V${y+h}Z`};
const right4=(x,y,w,h)=>{const r=Math.min(4,w,h/2);return w<=0?'':`M${x},${y}H${x+w-r}Q${x+w},${y} ${x+w},${y+r}V${y+h-r}Q${x+w},${y+h} ${x+w-r},${y+h}H${x}Z`};
function yAxis(svg,w,m,h,y,ts,fmt,lab){ts.forEach(t=>{S('line',{x1:m.l,x2:w-m.r,y1:y(t),y2:y(t),stroke:t===0?'var(--axis)':'var(--grid)'},svg);S('text',{x:m.l-6,y:y(t)+4,'text-anchor':'end'},svg,fmt(t))});if(lab)S('text',{x:0,y:12},svg,lab)}
// 分組直條圖
function columns(el,{cats,series,ylab,xlab,fmt=v=>v,tips,h=300}){if(series.length>1)legend(el,series);
  responsive(el,h,(svg,w)=>{const m={l:48,r:8,t:26,b:44},max=Math.max(...series.flatMap(s=>s.values))*1.08||1,y=v=>h-m.b-(v/max)*(h-m.t-m.b),bw=(w-m.l-m.r)/cats.length;
    yAxis(svg,w,m,h,y,ticks(0,max),fmt,ylab);const k=series.length,gw=Math.min(bw*.86,k*24+2*(k-1)),b=(gw-2*(k-1))/k;
    const step=Math.ceil(cats.length*Math.max(...cats.map(c=>String(c).length))*7.5/(w-m.l-m.r));
    cats.forEach((c,i)=>{const x0=m.l+i*bw;if(i%step===0)S('text',{x:x0+bw/2,y:h-m.b+16,'text-anchor':'middle'},svg,c);
      const hit=S('rect',{class:'hit',x:x0,y:m.t,width:bw,height:h-m.t-m.b},svg);bindTip(hit,tips?tips[i]:`${c}\n`+series.map(s=>`${fmt(s.values[i])}　${s.name}`).join('\n'));
      const g=S('g',{class:'mk','pointer-events':'none'},svg);series.forEach((s,j)=>S('path',{d:top4(x0+(bw-gw)/2+j*(b+2),y(s.values[i]),b,h-m.b-y(s.values[i])),fill:s.color},g))});
    if(xlab)S('text',{x:m.l+(w-m.l-m.r)/2,y:h-4,'text-anchor':'middle'},svg,xlab)})}
// 橫條圖：單一數列
function hbars(el,{rows,color='var(--s1)',fmt=v=>v}){const rh=30,h=rows.length*rh+6;
  responsive(el,h,(svg,w)=>{const l=Math.min(200,w*.42),max=Math.max(...rows.map(r=>r.value))||1;rows.forEach((r,i)=>{const y=i*rh+4;S('text',{x:l-8,y:y+15,'text-anchor':'end',class:'v'},svg,r.label);
    const hit=S('rect',{class:'hit',x:l,y:y-4,width:w-l,height:rh},svg);bindTip(hit,r.tip||`${r.label}\n${fmt(r.value)}`);const bw=(w-l-64)*r.value/max;S('path',{class:'mk','pointer-events':'none',d:right4(l,y+1,bw,18),fill:color},svg);S('text',{x:l+bw+6,y:y+15,class:'v','pointer-events':'none'},svg,fmt(r.value))});S('line',{x1:l,x2:l,y1:0,y2:h,stroke:'var(--axis)'},svg)})}
// 折線圖：十字線對齊最近的 x；diag 畫對角參考線
function lines(el,{series,xlab,ylab,xr,yr,xf=v=>v,yf=v=>v,diag,dots,tipAt,leg,h=340}){if(leg)legend(el,leg);else if(series.length>1)legend(el,series,true);
  responsive(el,h,(svg,w)=>{const m={l:54,r:14,t:26,b:44},x=v=>m.l+(v-xr[0])/(xr[1]-xr[0])*(w-m.l-m.r),y=v=>h-m.b-(v-yr[0])/(yr[1]-yr[0])*(h-m.t-m.b);
    yAxis(svg,w,m,h,y,ticks(...yr),yf,ylab);ticks(...xr,Math.min(10,w/70)).forEach(t=>S('text',{x:x(t),y:h-m.b+16,'text-anchor':'middle'},svg,xf(t)));S('text',{x:m.l+(w-m.l-m.r)/2,y:h-4,'text-anchor':'middle'},svg,xlab);
    if(diag)S('line',{x1:x(xr[0]),y1:y(yr[0]),x2:x(xr[1]),y2:y(yr[1]),stroke:'var(--ink2)','stroke-width':1.5,'stroke-dasharray':'6 4'},svg);
    series.forEach(s=>{if(!s.noline)S('path',{d:s.pts.map((p,i)=>(i?(s.step?`H${x(p[0])}V${y(p[1])}`:`L${x(p[0])},${y(p[1])}`):`M${x(p[0])},${y(p[1])}`)).join(''),fill:'none',stroke:s.color,'stroke-width':2,'stroke-linejoin':'round'},svg);
      if(dots||s.dots)s.pts.forEach(p=>S('circle',{cx:x(p[0]),cy:y(p[1]),r:4.5,fill:p[2]||s.color,stroke:'var(--surface)','stroke-width':2},svg))});
    const cross=S('line',{y1:m.t,y2:h-m.b,stroke:'var(--axis)',visibility:'hidden'},svg),hit=S('rect',{class:'hit',x:m.l,y:m.t,width:w-m.l-m.r,height:h-m.t-m.b,tabindex:0,role:'img','aria-label':`${ylab}對${xlab}，左右鍵可逐點讀取`},svg);
    const xs=[...new Set(series.flatMap(s=>s.pts.map(p=>p[0])))].sort((a,b)=>a-b);let at=0;
    const show=(i,cx,cy)=>{at=i;const v=xs[i];cross.setAttribute('x1',x(v));cross.setAttribute('x2',x(v));cross.setAttribute('visibility','visible');showTip(tipAt?tipAt(v):`${xlab} ${xf(v)}\n`+series.map(s=>{const p=s.pts.filter(p=>p[0]<=v).pop();return p?`${yf(p[1])}　${s.name}`:''}).filter(Boolean).join('\n'),cx,cy)};
    const off=()=>{hideTip();cross.setAttribute('visibility','hidden')};
    hit.addEventListener('pointermove',e=>{const v=xr[0]+(e.clientX-hit.getBoundingClientRect().left)/(w-m.l-m.r)*(xr[1]-xr[0]);let b=0;xs.forEach((q,i)=>{if(Math.abs(q-v)<Math.abs(xs[b]-v))b=i});show(b,e.clientX,e.clientY)});
    hit.addEventListener('pointerleave',off);hit.addEventListener('blur',off);hit.addEventListener('keydown',e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(!d)return;e.preventDefault();const i=Math.max(0,Math.min(xs.length-1,at+d)),r=svg.getBoundingClientRect();show(i,r.left+x(xs[i]),r.top+40)})})}
