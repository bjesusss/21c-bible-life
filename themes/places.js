/* 시리즈마다 다른 배경과 둥근 그림. 배경은 360x440 그림을 지도 아래에 맞추어 깔고, 둥근 그림은 48x48에 그린다 */
const f=(d,c,x='')=>`<path d="${d}" fill="${c}" ${x}/>`,k=(d,c,w=2.500)=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`,o=(x,y,r,c,a='')=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" ${a}/>`,ov=(x,y,a,b,c,r=0)=>`<ellipse cx="${x}" cy="${y}" rx="${a}" ry="${b}" fill="${c}" transform="rotate(${r} ${x} ${y})"/>`;
const many=(n,g)=>Array.from({length:n},(_,i)=>g(i)).join('');
const leafs=(c,l)=>l.map(([x,y,r])=>ov(x,y,6.500,2.800,c,r)).join('');
const BI={ // 이름: [바탕색, 그림]
olive:['#dfe8c4',k('M12 38Q24 26 37 11','#6b5a34')+leafs('#5d7f43',[[18,24,-80],[25,17,-80],[24,32,0],[32,23,5],[33,12,-70]])+o(17,33,3.600,'#3f4a2a')+o(30,29,3.600,'#3f4a2a')],
moon:['#1c3358',f('M31 9a16 16 0 1 0 8 23A14 14 0 0 1 31 9z','#ffeeb8')+o(35,17,1.500,'#fff')+o(39,24,1.200,'#fff')+o(29,22,1.200,'#fff')],
lamp:['#5b3a26',f('M8 27h25q7 0 8-5l2 1q-1 13-14 14H19Q9 36 8 27z','#e2a25a')+f('M8 28q-5 1-4 5t7 3','none','stroke="#e2a25a" stroke-width="2.500"')+f('M41 21q-5-5 0-12 6 7 0 12z','#ffe27a')],
pray:['#31566b',o(25,13,5,'#fdf3dc')+f('M14 39q-1-18 9-20 6 0 7 6l5-3 2 3-9 7 1 3h7q3 1 2 4z','#fdf3dc')],
hands:['#8a5f7d',f('M23 8q-3 1-3 6l-1 10-6 8 6 8 5-6zM25 8q3 1 3 6l1 10 6 8-6 8-5-6z','#ffe3c4')+k('M24 12v20','#c98f76',1.200)],
rock:['#6d8494',f('M6 38l5-14 10-9 10 4 8 9 3 10z','#d6dcd8')+f('M21 15l-3 13 8 10H42l-3-10-8-9z','#a9b5b5')],
tablets:['#6a86b4',f('M9 38V19q0-8 7-8t7 8v19zM25 38V19q0-8 7-8t7 8v19z','#f2ead7')+k('M13 22h6M13 27h6M13 32h6M29 22h6M29 27h6M29 32h6','#a08e6c',1.800)],
bush:['#4a2f4d',f('M24 40q-15-3-12-15 3 2 4 4-2-10 6-19 0 8 5 10 1-4 4-6 7 9 6 17-1 7-13 9z','#ff9a3d')+f('M24 38q-7-3-5-9 3 2 4 4 0-6 4-9 0 5 3 7 2 6-6 7z','#ffe27a')+k('M24 42v-9M24 38l-6-4M24 37l6-4','#5a3a22',2)],
cloud:['#4e6f9e',f('M5 41L22 19l6 7 5-4 11 19z','#c98a52')+f('M11 21a6 6 0 0 1 4-10 9 9 0 0 1 17-1 6 6 0 0 1 3 11z','#fff')],
tent:['#7d4a3a',f('M5 38l6-18h26l6 18z','#e8c48a')+f('M11 20l2-6h22l2 6z','#b5473c')+f('M20 38V24h8v14z','#4d64a8')+k('M14 38l2-17M34 38l-2-17','#b98f55',1.500)],
scroll:['#a87442',f('M12 12h24v25H12z','#fdf3dc')+f('M8 9h32v5H8zM8 35h32v5H8z','#6e4524')+k('M17 19h14M17 24h14M17 29h9','#b9986a',1.800)],
two:['#e59f62',o(17,14,4.500,'#4a2a18')+o(31,13,4.500,'#4a2a18')+f('M10 39l3-17q4-5 8 0l3 17zM24 39l3-18q4-5 8 0l3 18z','#4a2a18')],
boat:['#8fd0dc',f('M7 30h34q-3 9-9 9H16q-6 0-9-9z','#8a4f2a')+f('M25 7v20h13Q36 14 25 7z','#fff8e6')+f('M22 12v15H11q2-10 11-15z','#ffe0a8')+k('M4 42q5-3 10 0t10 0 10 0 10 0','#2d7f96',2)],
fish:['#2b7f9a',f('M7 24q12-14 26 0 4-4 8-6-3 6 0 13-4-2-8-6-14 13-26-1z','#ffe7b8')+o(15,22,1.800,'#23525f')+k('M22 17q4 7 0 14','#d9a860',1.600)],
sandal:['#d9b382',f('M17 41q-6-1-5-9 0-6-1-11 0-12 8-13 8 1 8 11 0 5 1 11 1 11-11 11z','#7a4a2a')+k('M12 21l7-7 8 8M13 30q6-5 14 0','#ffe7b8',2.400)+k('M34 14v5M37 23v5M35 33v5','#a77b4a',2.600)],
bread:['#b86a45',ov(24,28,17,10,'#f0c07a')+k('M15 24l4 6M22 22l4 7M29 23l4 6','#b57a37',2.200)+k('M17 14q3-3 0-6M25 13q3-3 0-6M33 14q3-3 0-6','#ffe9c9',1.800)],
well:['#7fa9a0',f('M10 25h28v15H10z','#c9b89a')+k('M10 32h28M17 25v7M29 25v7M23 32v8M34 32v8','#95805f',1.500)+k('M13 25V11M35 25V11','#6e4524',3)+f('M8 13l16-7 16 7z','#a5553c')+k('M24 12v9','#6e4524',1.500)],
sun:['#f4a650',o(24,24,9,'#fff3c4')+many(8,i=>`<path d="M24 5v6" stroke="#fff3c4" stroke-width="3" stroke-linecap="round" transform="rotate(${i*45} 24 24)"/>`)],
net:['#3b6f86',k('M10 12h28M12 12q-3 20 12 27 15-7 12-27','#ffe7b8',2)+k('M18 12q-1 16 6 27M30 12q1 16-6 27M11 20h26M13 28h22','#ffe7b8',1.200)]};
/* 큰 배경 */
const tree=(x,y,s,c1,c2,t)=>`<g transform="translate(${x} ${y}) scale(${s})">${f('M-9 0q8-22 0-46l-16-22 5-2 16 16 2-28 6 0 0 28 16-18 5 3-17 26q-6 24 6 43z',t)}${ov(-24,-76,30,20,c1)}${ov(22,-80,32,22,c1)}${ov(-2,-98,34,22,c1)}${ov(-14,-104,20,12,c2)}${ov(26,-90,18,10,c2)}${ov(-30,-82,16,9,c2)}</g>`;
let gn=0;const glowc=(x,y,r,c,a=1)=>{const u='gw'+gn++;return`<defs><radialGradient id="${u}"><stop stop-color="${c}" stop-opacity="${Math.min(1,.85*a)}"/><stop offset=".35" stop-color="${c}" stop-opacity="${.4*a}"/><stop offset="1" stop-color="${c}" stop-opacity="0"/></radialGradient></defs>`+o(x,y,r*1.3,`url(#${u})`)};
const stars=(n,h)=>many(n,i=>o((i*137.5)%360,(i*53)%h,i%3?1:1.700,'#fff','opacity=".75"'));
const BG={
geth:()=>stars(34,230)+glowc(27,168,76,'#fff1c0')+o(27,168,18,'#fff6d8')+o(21,163,4,'#eadfb4','opacity=".6"')+o(32,174,3,'#eadfb4','opacity=".6"')+f('M0 300q70-40 150-18t210-26v184H0z','#275a63','opacity=".75"')+f('M40 282h64v-9h9v9h20v-13h11v13h26v10H40z','#1c4753','opacity=".8"')+f('M0 340q110-34 210-8t150-14v122H0z','#1b4a46')+tree(322,392,1.550,'#2f6650','#4c8763','#2a2b26')+tree(28,372,.8,'#28584a','#417858','#25261f')+f('M0 384q120-22 220-4t140-8v68H0z','#123631')+f('M246 422l8-20 20-10 22 6 12 24z','#8fa3a0')+f('M274 392l-6 18 12 12h28l-12-24z','#6d8483')+`<g transform="translate(212 382) scale(.95)">${BI.pray[1]}</g>`,
sinai:()=>stars(14,90)+`<g transform="translate(350 44) scale(-1 1)">`+glowc(222,106,150,'#fff0bd',1.100)+f('M0 330L64 246l34 30 46-84 28 22 46-104 36 74 22-18 48 100 36-20v194H0z','#8a5b57')+f('M218 110l36 74 22-18 48 100 36-20v194H190l30-120-24-60z','#6b4350')+f('M218 110l-20 46 14 26-16 40 26-22 8-46z','#c98768')+f('M144 192l-22 40 16 22 14-30z','#b0756a')+f('M168 128a13 13 0 0 1 10-20 21 21 0 0 1 38-13 17 17 0 0 1 32 6 14 14 0 0 1 14 27z','#fff7e4','opacity=".95"')+'</g>'+f('M0 350q100-28 200-6t160-14v110H0z','#d99a5c')+f('M0 392q120-22 230-2t130-10v60H0z','#b87440')+[[206,404,1],[250,398,.8],[290,408,1.150],[330,400,.8]].map(([x,y,s])=>`<g transform="translate(${x} ${y}) scale(${s})">${f('M-18 14L0-12l18 26z','#fff0d2')}${f('M-4 14L0-1l5 15z','#8a4f35')}</g>`).join(''),
galilee:()=>glowc(268,92,130,'#fffbe0',1.300)+o(268,92,24,'#fffdf0')+[[60,70],[96,54],[126,78]].map(([x,y])=>k(`M${x-9} ${y}q5-7 9 0 4-7 9 0`,'#fff',2)).join('')+f('M0 246q60-42 120-14t110-24 130 22v60H0z','#7f9fc0')+f('M0 262q90-22 170-6t190-14v40H0z','#6f9a9c')+f('M0 268h360v172H0z','#4aa3b5')+f('M0 306h360v134H0z','#2f8ba3')+many(16,i=>k(`M${(i*83)%340} ${282+(i*29)%92}h${14+(i*7)%22}`,i%3?'#8fd3da':'#fff6cf',2))+`<g transform="translate(252 294) scale(1.700)">${f('M4 30h38q-3 10-10 10H14q-7 0-10-10z','#7a4326')}${f('M25 0v27h17Q39 9 25 0z','#fffaf0')}${f('M22 7v20H8Q11 14 22 7z','#ffe0a8')}</g>`+f('M0 392q110-32 210-8t150-10v66H0z','#f2d8a0')+f('M0 418q130-18 360-2v24H0z','#dcb878')+many(6,i=>ov(206+i*15,408+(i%2)*7,3.600,2,'#a77b4a',-10))+`<g transform="translate(156 372)">${BI.two[1]}</g>`};
/* 두 모양: room 노을, bloom 계절(seasons.js). sky 하늘색, bg 큰 배경, gr 배경 아래로 이어지는 땅의 색, ic 구간 순서대로 둥근 그림(없으면 원래 그림), end 길 끝의 이름 */
BG.home=()=>stars(26,200)+glowc(84,384,120,'#fffdf0')+f('M0 440v-38q108-28 216-11t144-7v56z','#e3a994');
const PLACE={bloom:{},room:{
onestory:{sky:'#10163a,#343670 20%,#6b5082 40%,#a96a82 58%,#dc8f80 75%,#f4bb8d 89%,#ffe6bb',bg:'home',gr:'#e3a994',end:'본향'},
prayer:{sky:'#06122a,#0f2a4c 28%,#1c4d63 58%,#3a7568 82%,#6e9a7c',bg:'geth',gr:'#123631',ic:['olive','moon','hands','pray','lamp','rock'],end:'겟세마네'},
knowledge:{sky:'#1b2d62,#40598f 24%,#8a86ad 44%,#e6a886 64%,#f7cf92 84%,#e2a764',bg:'sinai',gr:'#b87440',ic:['scroll','bush','tablets','tent','cloud'],end:'시내산'},
walk:{sky:'#2c7db3,#5fabcf 26%,#a3d6de 50%,#fbe9c0 72%,#f7dba8',bg:'galilee',gr:'#dcb878',ic:['two','net','lamp','sandal','boat','bread','well','fish','sun'],end:'갈릴리'}}};
PLACE.room.list=PLACE.room.onestory; // 나의 이야기의 배경
let LK=document.documentElement.dataset.look;const look=(s=SK)=>PLACE[LK][s];
const medal=(n,x,y,fr)=>`<svg x="${x-15*fr}" y="${y-15*fr}" width="${30*fr}" height="${30*fr}" viewBox="0 0 48 48"><circle cx="24" cy="24" r="24" fill="${BI[n][0]}"/><g transform="translate(4.800 4.800) scale(.8)">${BI[n][1]}</g></svg>`;
/* 하늘과 풍경은 화면 전체에 깔고, 풍경의 아래 끝을 길이 그려진 곳(m)의 아래 끝에 맞춘다. 그 밑은 땅의 색으로 채운다 */
const drawSky=(L,m)=>{const a=$('app').getBoundingClientRect(),y=Math.round(m.getBoundingClientRect().bottom-a.top),h=Math.round(Math.min(y,a.width*1.35));
 $('sky').style.background=`linear-gradient(${L.gr},${L.gr}) 0 ${y-1}px no-repeat,linear-gradient(180deg,${L.sky}) 0 0/100% ${y}px no-repeat`;
 $('sky').innerHTML=`<svg style="top:${y-h}px" width="100%" height="${h}" viewBox="0 0 360 440" preserveAspectRatio="xMidYMax slice">${BG[L.bg]()}</svg>`};
