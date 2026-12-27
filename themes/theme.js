/* 노을 지도 버전: 아래 함수들이 원래 화면 그리는 함수를 대신한다 */
let tn=0;
const DIM='linear-gradient(rgba(10,20,40,.42),rgba(10,20,40,.42)),';
/* m: 그릴 곳. rows: {t 이름, s 오른쪽 글, ic 그림 번호, ok 걸은 곳, on 고른 곳, late, go 누르면 할 일, href}. o: top 위 여백, min 줄 최소 높이, home 끝에 본향, two 두 줄로 쓰기, start 출발 표시, at 사람 위치 */
function trail(m,rows,o={}){const w=m.clientWidth,vh=m.clientHeight,M=rows.length;m.replaceChildren();if(!w||!M)return;const L=o.L;paint(m,L);m.classList.toggle('sc',!!L);
 const u='t'+tn++,top=(o.top||0)+(o.start?32:12),min=o.min||38,foot0=o.home?64:22,h=Math.max(vh,top+foot0+M*min),rh=Math.min((h-top-foot0)/M,o.max||78),foot=h-top-rh*M,cas=Math.min(foot,74);
 const X=t=>64+30*Math.sin(t*Math.PI*.72),Y=t=>top+rh*(t+.5),E=M-1,fr=Math.max(.72,Math.min(1,rh/46)),end=o.home?M+Math.max(0,(foot-cas)/rh)+.1:E+.9,ex=X(end),ey=Math.min(Y(end),h-cas*.6);
 const road=(a,b)=>{let d='';const k0=Math.max(8,Math.ceil((b-a)*9));for(let k=0;k<=k0;k++){const t=a+(b-a)*k/k0;d+=(k?'L':'M')+X(t).toFixed(1)+' '+Math.min(Y(t),h+20).toFixed(1)}return d};
 let s=`<svg class="m" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><defs>${glow(u+'g','#fffdf0')}<clipPath id="${u}c"><circle cx="260" cy="206" r="76"/></clipPath></defs>${L?'':Array.from({length:26},(_,i)=>`<circle cx="${(i*137.5)%w}" cy="${(i*53)%(vh*.45)}" r="${i%3?1:1.7}" fill="#fff" opacity=".7"/>`).join('')+`<circle cx="${ex}" cy="${ey}" r="${Math.min(h,vh)*.23}" fill="url(#${u}g)"/><path d="M0 ${h}v-20q${w*.3}-26 ${w*.6}-10t${w*.4}-6v40z" fill="#a85c4c" opacity=".55"/>`}`;
 if(o.home)s+=`<g transform="translate(${ex-34} ${h-cas+12}) scale(${cas/52})" fill="${L?L.ink:'#8f4a40'}"><path d="M0 38V20h9V9h8v11h5V2l5-9 5 9v18h6V11h8v9h8v18z"/><path d="M23 38v-9q4-5 8 0v9z" fill="${L?'#c9803f':'#ffe6bb'}"/></g>`;
 s+=`<path d="${road(o.start?-.6:0,end)}" fill="none" stroke="#fff" stroke-opacity=".34" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>`;
 if(o.gold>0)s+=`<path d="${road(0,o.gold)}" fill="none" stroke="#ffd95e" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>`;
 rows.forEach((r,i)=>{const x=X(i),y=Y(i);s+=`<circle cx="${x}" cy="${y}" r="${17*fr}" fill="${r.ok?'#ffd95e':r.on?'#fff':'#39406f'}" stroke="${r.ok?'#ffd95e':'#fff'}" stroke-width="${r.ok?4:2}"/>`+(r.n!=null?`<text x="${x}" y="${y+5.5*fr}" text-anchor="middle" font-size="${16*fr}" font-weight="700" fill="${r.ok?'#40300a':r.on?'#1b2430':'#fff'}">${r.n}</text>`:r.m||L&&look('onestory')?medal(r.m||look('onestory').ic[r.ic],x,y,fr):`<svg x="${x-14*fr}" y="${y-14*fr}" width="${28*fr}" height="${28*fr}" viewBox="184 130 152 152"><g clip-path="url(#${u}c)"><path d="M184 130h152v152h-152z" fill="${ST0[r.ic][4]}"/>${FT[r.ic](u+i)}</g></svg>`)});
 if(o.at>=0)s+=`<g transform="translate(${X(o.at)} ${Y(o.at)}) scale(${fr})"><circle class="pu" r="21" fill="#ffd95e"/><circle r="19" fill="#fff" stroke="#ffd95e" stroke-width="3"/>${P(-1,14,.62,'#1f6b4f')}</g>`;
 m.innerHTML=s+'</svg>';
 if(o.start){const g=mk('span','go0',o.start);g.style.left=X(-.35)+'px';g.style.top=top-28+'px';m.append(g)}if(o.home){const g=mk('b','hm',o.home);g.style.left=ex+42*cas/52+'px';g.style.top=h-cas*.1-27+'px';if(L)g.style.color=L.ink;m.append(g)}
 const nr=w<335,rhh=Math.min(rh-5,66);
 rows.forEach((r,i)=>{const b=mk(r.href?'a':'button','ro'+(r.on?' now':'')+(r.late?' late':'')+(o.two?' two2':''));b.append(mk('b','',r.t),mk('span','',r.s||''));if(r.href){b.href=r.href;if(!r.href.startsWith('#')){b.target='_blank';b.rel='noopener'}if(r.vt)b.dataset.t=r.vt}else b.onclick=r.go;if(r.lb)b.setAttribute('aria-label',r.lb);if(r.on)b.setAttribute('aria-current','true');
  const wd=[...r.t].reduce((a,c)=>a+(/[ -~–]/.test(c)?.56:.95),0)+(o.two?0:[...(r.s||'')].reduce((a,c)=>a+(/[ -~–]/.test(c)?.56:.95),0)*.8+.9),room=w-(nr?104+8+18:122+12+28);
  b.style.cssText=`left:${nr?104:122}px;right:${nr?8:12}px;${nr?'padding:0 9px;gap:4px;':''}top:${Y(i)-rhh/2}px;height:${rhh}px;font-size:${Math.max(12.5,Math.min(o.two?17:18,rh*(o.two?.29:.4),o.two?99:room/wd)).toFixed(1)}px`;m.append(b)});
 const f=rows.findIndex(r=>r.on);if(f>=0&&h>vh+4)m.scrollTop=Y(f)<vh*.6?0:Y(f)-vh*.45}
const walker=(t,s)=>{const f=document.createDocumentFragment(),i=mk('template'),x=mk('span');i.innerHTML=`<svg viewBox="0 0 44 44" aria-hidden="true">${P(21,36,.68,'#1f6b4f')}</svg>`;x.append(mk('b','',t),mk('small','',s));f.append(i.content,x);return f};
const boxed=(e,c='box')=>{const b=mk('div',c);e.before(b);b.append(e);return b};
/* 걷기: 시리즈 고르기를 지도 안에 얹어 지도를 크게 쓴다 */
boxed($('map')).prepend($('sp'));
const drawMap0=drawMap;
drawMap=function(from){const m=$('map');drawMap0(from);const L=look();m.classList.toggle('sc',!!L);m.style.background=L?`local linear-gradient(180deg,${L.sky})`:'';const e=m.querySelector('.hm');if(e&&L)e.style.color=L.ink};
// 화면이 자리를 잡으며 지도 높이가 바뀌면 다시 맞춘다
new ResizeObserver(()=>{const m=$('map'),v=m.querySelector('svg.m');if(v&&m.clientWidth&&m.clientHeight>+v.getAttribute('height')+1)drawMap()}).observe($('map'));
// 한 걸음 쓰기의 그림도 그 시리즈의 장소로
const scene0=scene;scene=z=>{const L=look();if(!L)return scene0(z);const c=L.sky.split(',').map(x=>x.trim().split(' '));return`<svg viewBox="0 0 360 440" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs><linearGradient id="scs" x1="0" y1="0" x2="0" y2="1">${c.map(([k,p],i)=>`<stop offset="${p||(i?'100%':'0%')}" stop-color="${k}"/>`).join('')}</linearGradient><linearGradient id="scd" x1="0" y1="0" x2="0" y2="1"><stop offset=".25" stop-color="#0a1428" stop-opacity=".62"/><stop offset=".75" stop-color="#0a1428" stop-opacity="0"/></linearGradient></defs><path fill="url(#scs)" d="M0 0h360v440H0z"/>${BG[L.bg]()}<path fill="url(#scd)" d="M0 0h360v440H0z"/></svg>`};
/* 통독 */
{const h=$('read').querySelector('header'),d=mk('div'),b=mk('button');h.className='wh';d.append(mk('small'),mk('h1','','통독'));b.id='plan';b.onclick=()=>setup();h.replaceChildren(d,b)}
const sgr=mk('div','sg');sgr.id='sg';sgr.setAttribute('role','group');sgr.setAttribute('aria-label','보기');$('app').append(sgr);
// 책 번호를 첫 화면 구간 그림에 맞춘다
const bic=(b,c)=>b===0?(c<12?0:1):b===1?(c<16?2:3):b<5?3:b<8?4:b<12?5:b<39?6:b<43?7:8;
const drawRead0=drawRead;
drawRead=function(){$('app').append(sgr);drawRead0();const p=W.td.plan,D=done(),c=Object.keys(D).length,k=streak(),h=$('read').querySelector('header'),v=$('rv'),s0=start();
 h.querySelector('small').textContent=c?`${c} / ${p}일${k>1?` · ${k}일째 이어 읽는 중`:` · ${md(s0+p-1)}에 마침`}`:`${p}걸음 · ${md(s0+p-1)}에 마침`;h.querySelector('button').replaceChildren(svg('M6 9.500l6 6 6-6',3),p+'일 1독');h.querySelector('button').setAttribute('aria-label',p+'일 1독, 통독 계획 바꾸기');
 const e=v.querySelector('.box,.ca,.tl');if(!e)return;if(rm==='today')e.prepend(sgr);else{e.classList.add('sun');e.classList.toggle('sc',!!look('read'));paint(e,look('read'),DIM);const b=boxed(e);b.prepend(sgr);b.querySelector('.ca,.tl').style.flex='1'}};
today1=function(v){const p=W.td.plan,D=done(),q=span(p,sd),ok=!!D[sd],n=nowD(),s0=start(),L=lateN(),box=mk('div','box'),m=mk('div','tm');box.append(m);v.append(box);
 const go=mk('a','go1');go.href=bible(q);go.target='_blank';go.rel='noopener';go.append(walker('본문 읽기',`${sd===n?'오늘':sd+'일째'} · ${q.t} · ${q.n}장`));
 const ac=mk('div','act'),b=mk('button',ok?'ok':'');b.id='rd';b.append(svg(CHK,3),ok?'읽었습니다':'읽기 완료');b.setAttribute('aria-pressed',ok);b.onclick=()=>mark(sd);ac.append(b);for(const a of nkLinks(p,sd)){const x=a.querySelector('span');x.textContent=ac.children.length>1?x.textContent:`새번역 ${x.textContent}`;ac.append(a)}if(ac.children.length>3)ac.querySelectorAll('.i').forEach(i=>i.remove());v.append(go,ac);
 if(L){const la=mk('div','la'),x=mk('button','','오늘부터 이어 읽기');x.onclick=resume;la.append(mk('b','',`밀린 날 ${L}일`),x);v.append(la)}
 else if(sd!==n&&n>=1&&n<=p){const la=mk('div','la'),x=mk('button','','오늘로 가기');x.onclick=()=>{sd=n;drawRead()};la.append(mk('b','',`${sd}일째를 보고 있습니다`),x);v.append(la)}
 const rows=[];for(let d=1;d<=p;d++){const q=span(p,d),z=st(d);rows.push({t:q.t,s:`${z==='now'?'오늘':z==='late'?'밀림':md(s0+d-1)}`,ic:bic(q.a[0],q.a[1]),ok:!!D[d],on:d===sd,late:z==='late',lb:`${d}일째 ${mdw(s0+d-1)} ${q.t} ${say[z]}`,go:()=>{sd=d;drawRead()}})}
 let g=0;while(D[g+1])g++;trail(m,rows,{L:look('read'),two:1,top:54,min:52,home:'본향',start:'출발',at:sd-1,gold:Math.min(g,p-1)});hit=false};
/* 큐티: 지난 이레를 길로 */
{const h=$('qt').querySelector('header'),d=mk('div'),a=h.querySelector('a');h.className='wh';d.append(mk('small'),mk('h1','','큐티'));h.replaceChildren(d,a);$('qhe').className='box';const g=mk('div');g.id='qgo';$('qhe').after(g)}
const drawQt0=drawQt;
drawQt=function(){drawQt0();const h=$('qhe'),A=[...h.querySelectorAll('a')],q=QP[qk],t0=td0(),n=Date.parse(qk)/DAY,read=A.find(a=>a.classList.contains('m')),he=A.find(a=>a.classList.contains('n')),more=[...h.querySelectorAll('.hl a')],m=mk('div','tm'),go=read||he;
 $('qt').querySelector('small').textContent=`매일성경 · ${qk===iso(t0)?'오늘 ':''}${mdw(n)}`;
 go.className='go1';go.replaceChildren(walker(read?'말씀 읽기':'해설 듣기',q?q.t:md(n)));const ac=mk('div','act');if(read){he.className='';he.replaceChildren(svg(HP,2),'해설 듣기');ac.append(he)}more[0].textContent='홈페이지';more[0].setAttribute('aria-label','매일성경 홈페이지');more[1].textContent='해설 모음';ac.append(...more);$('qgo').replaceChildren(go,ac);
 h.replaceChildren(m);const we=n<t0-6?n+3:t0,rows=[];for(let d=we-6;d<=we;d++){const k=iso(d),o=W.qt[k],b=QP[k];rows.push({t:b?b.t:md(d),s:o?.ok?'마침':d===t0?'오늘':`${new Date(d*DAY).getUTCDate()}일 ${WD[dow(d)]}`,ic:b?bic(b.b,b.c):0,ok:!!o?.ok,on:k===qk,lb:`${mdw(d)} ${b?b.t:''} ${o?.ok?'큐티 마침':'큐티 전'}`,go:()=>{qk=k;drawQt()}})}
 trail(m,rows,{L:look('qt'),min:36,at:rows.findIndex(r=>r.on)})};
/* 강의 */
const drawLec=()=>{const m=$('lecm');if(!m||!m.clientWidth)return;const ic={onestory:1,prayer:4,knowledge:7,walk:3},v=OS[(nextN()||1)-1],go=$('lgo');
 const L=[...SRS.map(([k])=>({t:D[k].name,s:D[k].all.length+'강',ic:ic[k],m:look(k)?.ic[{prayer:0,knowledge:2,walk:4}[k]],go:()=>location.hash='lec-'+k})),{t:'원스토리 실황',s:HN.length+'강',ic:5,href:'#hana'},{t:'말씀 시리즈',s:SR.length+'묶음',ic:0,href:'#series'},...lnk.map((a,i)=>({t:a.textContent,s:'열기',ic:[2,6,8][i],href:a.href}))];
 trail(m,L,{L:look('lec'),min:38,start:'출발',home:'본향'});go.replaceChildren(walker('다음 강의 보기',`${D[SK].name} ${lab(v)} · ${v.t}`));go.onclick=()=>location.hash=`note-${nid(v)}-s`};
const lnk=[...$('lec').querySelectorAll('.ln a')].filter(a=>!a.getAttribute('href').startsWith('#'));
{const L=$('lec'),h=mk('header','wh'),d=mk('div'),b=mk('div','box'),m=mk('div','tm'),g=mk('button','go1');m.id='lecm';g.id='lgo';d.append(mk('small','',`네 시리즈 · ${ALL.length}강`),mk('h1','','강의'));h.append(d);b.append(m);L.replaceChildren(h,b,g);const G=mk('div');G.id='g';G.hidden=true;L.append(G)}
const screen0=screen1;screen1=function(h){screen0(h);if(!$('lec').hidden)drawLec()};
addEventListener('resize',()=>setTimeout(()=>{if(!$('lec').hidden)drawLec();if(!$('qt').hidden&&document.activeElement?.tagName!=='TEXTAREA')drawQt()},140));
/* 읽기 화면 머리띠 */
const openBook0=openBook;openBook=function(v,k){const p=openBook0(v,k);paint($('book').querySelector('.bh'),look(v.k),'linear-gradient(rgba(10,20,40,.58),rgba(10,20,40,.5)),');$('book').classList.toggle('sc',!!look(v.k));return p};
/* 목록: 강의 목록은 유리 줄, 나머지는 길 */
const draw0=draw,all0=()=>V.items();
draw=function(){if(!V)return;const R0=$('rows');R0.className='rows sun';draw0();const kd=V.kind==='lec'?all0()[0]?.k:V.kind==='stage'?SK:'list';paint(R0,kd&&look(kd),V.kind==='lec'?'linear-gradient(rgba(10,20,40,.25),rgba(10,20,40,.25)),':kd==='list'?DIM:'');if(V.kind==='lec'){const r=[...R0.querySelectorAll('.r')],h=(R0.clientHeight-20-(per-1)*8)/per;r.forEach((e,i)=>{e.style.height=h+'px';if(i)e.style.marginTop='8px'});return}
 const w=$('q').value,all=V.items(),part=all.slice(page*per,page*per+per);if(!part.length)return;const nx=V.kind==='stage'?nextN():0,K=V.kind,src=[...R0.children],m=mk('div','tm');R0.classList.add('path');
 const rows=part.map((v,i)=>{const e=src[i],b=e.querySelector('.t b').textContent,s=e.querySelector('.t small').textContent,l=K==='stage'&&rec(v.k).log[v.i],o={t:b,s,ok:!!l,on:K==='stage'&&v.i===nx};if(K==='qt')o.ic=QP[v.k]?bic(QP[v.k].b,QP[v.k].c):0;else o.n=v.i??v.n;if(e.href){o.href=e.href;o.vt=e.dataset.t}else o.go=()=>e.onclick();return o});
 R0.replaceChildren(m);trail(m,rows,{two:1,min:40,L:kd&&look(kd),at:K==='stage'?rows.findIndex(r=>r.on):-1})};
