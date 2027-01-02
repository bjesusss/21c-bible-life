/* 노을 지도 버전: 아래 함수들이 원래 화면 그리는 함수를 대신한다 */
let tn=0;
/* m: 그릴 곳. rows: {t 이름, s 아래 글, n 번호, ok 걸은 곳, on 고른 곳, go 누르면 할 일}. o: L 시리즈의 배경, at 사람 위치 */
function trail(m,rows,o={}){const w=m.clientWidth,vh=m.clientHeight,M=rows.length;m.replaceChildren();if(!w||!M)return;const L=o.L;paint(m,L);m.classList.toggle('sc',!!L);
 const u='t'+tn++,top=12,min=40,foot0=22,h=Math.max(vh,top+foot0+M*min),rh=Math.min((h-top-foot0)/M,o.per?92:78);
 const X=t=>64+30*Math.sin(t*Math.PI*.72),Y=t=>top+rh*(t+.5),E=M-1,fr=Math.max(.72,Math.min(1,rh/46)),end=E+.9,ex=X(end),ey=Math.min(Y(end),h-14);
 const road=(a,b)=>{let d='';const k0=Math.max(8,Math.ceil((b-a)*9));for(let k=0;k<=k0;k++){const t=a+(b-a)*k/k0;d+=(k?'L':'M')+X(t).toFixed(1)+' '+Math.min(Y(t),h+20).toFixed(1)}return d};
 let s=`<svg class="m" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><defs>${glow(u+'g','#fffdf0')}</defs>${L?'':Array.from({length:26},(_,i)=>`<circle cx="${(i*137.5)%w}" cy="${(i*53)%(vh*.45)}" r="${i%3?1:1.7}" fill="#fff" opacity=".7"/>`).join('')+`<circle cx="${ex}" cy="${ey}" r="${Math.min(h,vh)*.23}" fill="url(#${u}g)"/><path d="M0 ${h}v-20q${w*.3}-26 ${w*.6}-10t${w*.4}-6v40z" fill="#d3aca3" opacity=".55"/>`}`;
 s+=`<path d="${road(0,end)}" fill="none" stroke="#fff" stroke-opacity=".34" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/>`;
 rows.forEach((r,i)=>{const x=X(i),y=Y(i);s+=`<circle cx="${x}" cy="${y}" r="${17*fr}" fill="${r.ok?'#f7dfa3':r.on?'#fff':'#8c9ab8'}" stroke="${r.ok?'#f7dfa3':'#fff'}" stroke-width="${r.ok?4:2}"/>`+`<text x="${x}" y="${y+5.5*fr}" text-anchor="middle" font-size="${16*fr}" font-weight="700" fill="${r.ok?'#333c48':r.on?'#333c48':'#fff'}">${r.n}</text>`});
 if(o.at>=0)s+=`<g transform="translate(${X(o.at)} ${Y(o.at)}) scale(${fr})"><circle class="pu" r="21" fill="#f7dfa3"/><circle r="19" fill="#fff" stroke="#eccb7c" stroke-width="3"/>${P(-1,14,.62,'#5d8a77')}</g>`;
 m.innerHTML=s+'</svg>';
 const nr=w<335,rhh=o.per?60:Math.min(rh-5,66),room=w-(nr?104+8+18:122+12+28),wd=r=>[...r.t].reduce((a,c)=>a+(/[ -~–]/.test(c)?.56:.95),0)+(o.two?0:[...(r.s||'')].reduce((a,c)=>a+(/[ -~–]/.test(c)?.56:.95),0)*.8+.9);
 // 모든 줄이 같은 글자 크기: 가장 긴 줄에 맞추되 15px보다 작아지지 않는다(넘치면 … 으로 줄인다)
 const fs=o.per?17:Math.max(15,Math.min(o.two?17:18,rh*(o.two?.3:.4),...(o.two?[]:rows.map(r=>room/wd(r))))).toFixed(1);
 rows.forEach((r,i)=>{const b=mk(r.href?'a':'button','ro'+(r.on?' now':'')+(r.late?' late':'')+(o.two?' two2':''));b.append(mk('b','',r.t),mk('span','',r.s||''));if(r.href){b.href=r.href;if(!r.href.startsWith('#')){b.target='_blank';b.rel='noopener'}if(r.vt)b.dataset.t=r.vt}else b.onclick=r.go;if(r.lb)b.setAttribute('aria-label',r.lb);if(r.on)b.setAttribute('aria-current','true');
  b.style.cssText=`left:${nr?104:122}px;right:${nr?8:12}px;${nr?'padding:0 9px;gap:4px;':''}top:${Y(i)-rhh/2}px;height:${rhh}px;font-size:${fs}px`;m.append(b)});
 const f=rows.findIndex(r=>r.on);if(f>=0&&h>vh+4)m.scrollTop=Y(f)<vh*.6?0:Y(f)-vh*.45}
const walker=(t,s)=>{const f=document.createDocumentFragment(),i=mk('template'),x=mk('span');i.innerHTML=`<svg viewBox="0 0 44 44" aria-hidden="true">${P(21,36,.68,'#5d8a77')}</svg>`;x.append(mk('b','',t),mk('small','',s));f.append(i.content,x);return f};
const boxed=(e,c='box')=>{const b=mk('div',c);e.before(b);b.append(e);return b};
/* 걷기: 시리즈 고르기를 지도 안에 얹어 지도를 크게 쓴다 */
boxed($('map')).prepend($('sp'));
const drawMap0=drawMap;
drawMap=function(from){const m=$('map');drawMap0(from);const L=look();m.classList.toggle('sc',!!L);m.style.background=L?`local linear-gradient(180deg,${L.sky})`:''};
// 화면이 자리를 잡으며 지도 높이가 바뀌면 다시 맞춘다
new ResizeObserver(()=>{const m=$('map'),v=m.querySelector('svg.m');if(v&&m.clientWidth&&m.clientHeight>+v.getAttribute('height')+1)drawMap()}).observe($('map'));
// 한 걸음 쓰기의 그림도 그 시리즈의 장소로
const scene0=scene;scene=z=>{const L=look();if(!L)return scene0(z);const c=L.sky.split(',').map(x=>x.trim().split(' '));return`<svg viewBox="0 0 360 440" preserveAspectRatio="xMidYMax slice" aria-hidden="true"><defs><linearGradient id="scs" x1="0" y1="0" x2="0" y2="1">${c.map(([k,p],i)=>`<stop offset="${p||(i?'100%':'0%')}" stop-color="${k}"/>`).join('')}</linearGradient></defs><path fill="url(#scs)" d="M0 0h360v440H0z"/>${BG[L.bg]()}</svg>`};
/* 통독, 큐티, 강의: 그림 없이 화면마다 바탕색만 다르게 한다(theme.css의 body[data-s]) */
const next1=(t,s)=>{const f=document.createDocumentFragment(),x=mk('span');x.append(mk('b','',t),mk('small','',s));f.append(x,svg('M9 5l7 7-7 7',2.6));return f};
/* 통독: 종이 */
{const h=$('read').querySelector('header'),d=mk('div'),b=mk('button'),g=mk('div','sg');h.className='wh';d.append(mk('small'),mk('h1','','통독'));b.id='plan';b.onclick=()=>setup();h.replaceChildren(d,b);g.id='sg';g.setAttribute('role','group');g.setAttribute('aria-label','보기');h.after(g)}
const drawRead0=drawRead;
drawRead=function(){drawRead0();const p=W.td.plan,c=Object.keys(done()).length,k=streak(),h=$('read').querySelector('header'),e=md(start()+p-1);
 h.querySelector('small').textContent=c?`${c} / ${p}일${k>1?` · ${k}일째 이어 읽는 중`:` · ${e}에 마침`}`:`${p}일 동안 · ${e}에 마침`;h.querySelector('button').replaceChildren(svg('M6 9.500l6 6 6-6',3),p+'일 1독');h.querySelector('button').setAttribute('aria-label',p+'일 1독, 통독 계획 바꾸기')};
today1=function(v){const p=W.td.plan,D=done(),c=Object.keys(D).length,q=span(p,sd),ok=!!D[sd],n=nowD(),s0=start(),L=lateN(),at=s0+sd-1,he=mk('section','pass'),bar=mk('div','bar'),i=mk('i');
 i.style.width=c/p*100+'%';bar.append(i);he.append(mk('p','',`${sd}일째 · ${at===td0()?'오늘 ':''}${mdw(at)}`),mk('h2','',q.t),mk('p','',`${q.n}장`),bar);
 const wk=mk('div','wk'),w0=at-dow(at);for(let i=0;i<7;i++){const d=w0+i-s0+1,x=mk('button',d===sd?'pk':''),z=st(d);x.append(mk('span','',WD[i]),mk('span','c '+z,new Date((w0+i)*DAY).getUTCDate()));x.disabled=z==='none';x.setAttribute('aria-label',`${mdw(w0+i)} ${say[z]}`);x.onclick=()=>{sd=d;drawRead()};wk.append(x)}
 const go=mk('a','go1');go.href=bible(q);go.target='_blank';go.rel='noopener';go.append(next1('본문 읽기',q.t));
 const ac=mk('div','act'),b=mk('button',ok?'ok':'');b.id='rd';b.append(svg(CHK,3),ok?'읽었습니다':'읽기 완료');b.setAttribute('aria-pressed',ok);b.onclick=()=>mark(sd);ac.append(b);v.append(he,wk,go,ac);
 const la=(t,s,f)=>{const e=mk('div','la'),x=mk('button','',s);x.onclick=f;e.append(mk('b','',t),x);v.append(e)};
 if(L)la(`밀린 날 ${L}일`,'오늘부터 이어 읽기',resume);else if(sd!==n&&n>=1&&n<=p)la(`${sd}일째를 보고 있습니다`,'오늘로 가기',()=>{sd=n;drawRead()});hit=false};
/* 큐티: 아침 빛 */
{const h=$('qt').querySelector('header'),d=mk('div'),a=h.querySelector('a'),g=mk('div');h.className='wh';d.append(mk('small','','매일성경'),mk('h1','','큐티'));h.replaceChildren(d,a);$('qhe').className='pass';g.id='qgo';$('qw').after(g)}
const drawQt0=drawQt;
drawQt=function(){drawQt0();const h=$('qhe'),A=[...h.querySelectorAll('a')],q=QP[qk],n=Date.parse(qk)/DAY,t=q?q.t:md(n),read=A.find(a=>a.classList.contains('m')),he=A.find(a=>a.classList.contains('n')),more=[...h.querySelectorAll('.hl a')],go=read||he,ac=mk('div','act');
 go.className='go1';go.replaceChildren(next1(read?'말씀 읽기':'해설 듣기',t));if(read){he.className='';he.replaceChildren(svg(HP,2),'해설 듣기');ac.append(he)}more[0].textContent='홈페이지';more[0].setAttribute('aria-label','매일성경 홈페이지');more[1].textContent='해설 모음';ac.append(more[1]);$('qgo').replaceChildren(go,ac);
 $('qt').querySelector('small').textContent=`매일성경 · ${qk===iso(td0())?'오늘 ':''}${mdw(n)}`;h.replaceChildren(mk('h2','',t))};
/* 강의: 칠판 */
const drawLec=()=>{const v=OS[(nextN()||1)-1],go=$('lgo');go.replaceChildren(next1('다음 강의 보기',`${D[SK].name} ${lab(v)} · ${v.t}`));go.onclick=()=>location.hash=`note-${nid(v)}-s`};
/* 원스토리 앱(하영이의 한 이야기) 주소: 바뀌면 여기 한 곳만 고친다 */
const OS_APP='https://bjesusss.github.io/jesus/onestory/';
{const L=$('lec'),h=mk('header','wh'),d=mk('div'),b=mk('div','g6'),n=mk('nav','ln'),g=mk('button','go1'),old=$('g');g.id='lgo';n.setAttribute('aria-label','바로가기');{const o=mk('a','osapp','원스토리 앱');o.href=OS_APP;o.setAttribute('aria-label','원스토리 앱 열기: 하영이의 한 이야기 소책자와 오디오');n.append(o)}n.append(...[...L.querySelectorAll('.ln a')].filter(a=>!a.getAttribute('href').startsWith('#')));d.append(mk('small','',`네 시리즈 · ${ALL.length}강`),mk('h1','','강의'));const sb=mk('button','gear');sb.append(svg(SLD,2.2));sb.setAttribute('aria-label','보기 설정');sb.onclick=openSet;h.append(d,sb);
 for(const[t,s,k]of[...SRS.map(([k])=>[D[k].name,D[k].all.length+'강','lec-'+k]),['원스토리 실황',HN.length+'강','hana'],['말씀 시리즈',SR.length+'묶음','series']]){const a=mk('a');a.href='#'+k;a.append(mk('b','',t),mk('span','',s));b.append(a)}
 old.hidden=true;L.replaceChildren(h,g,b,n,old)}
const screen0=screen1;screen1=function(h){screen0(h);const m=['read','qt','lec'].find(k=>!$(k).hidden);document.body.dataset.s=V?{lec:'lec',ser:'lec',qt:'qt'}[V.kind]||'':m||'';if(m==='lec')drawLec()};
/* 목록: 걸음과 나의 이야기만 길로 그린다 */
const draw0=draw;
draw=function(){if(!V)return;const R0=$('rows'),K=V.kind,walk=K==='stage'||K==='mine';R0.className=walk?'rows sun path':'rows';R0.style.background='';draw0();if(!walk)return;const L=look(K==='stage'?SK:'list');paint(R0,L);
 const all=V.items(),part=all.slice(page*per,page*per+per);if(!part.length)return;const nx=K==='stage'?nextN():0,src=[...R0.children],m=mk('div','tm');
 const rows=part.map((v,i)=>{const e=src[i];return{t:e.querySelector('.t b').textContent,s:e.querySelector('.t small').textContent,n:v.i,ok:K==='stage'&&!!rec(v.k).log[v.i],on:K==='stage'&&v.i===nx,go:()=>e.onclick()}});
 R0.replaceChildren(m);trail(m,rows,{two:1,L,at:rows.findIndex(r=>r.on),per})};

/* 보기 설정(밤·낮, 듣기 속도)을 네 화면 모두 오른쪽 위 같은 자리에 둔다 */
setTimeout(()=>{const gb=()=>{const b=mk('button','gear');b.append(svg(SLD,2.2));b.setAttribute('aria-label','보기 설정');b.onclick=()=>openSet();return b};
 document.querySelector('#way>.wh')?.append(...(HL?[lngLink()]:[]),gb());const gx=document.querySelector('#way>.gox');if(gx){const b=gb();b.classList.add('gs');gx.append(b)}
 for(const id of['read','qt']){const h=$(id).querySelector('header');if(!h||h.querySelector('.gear'))continue;const w=mk('div','qr'),rest=[...h.children].slice(1);w.append(...rest,gb());h.append(w)}},0);
