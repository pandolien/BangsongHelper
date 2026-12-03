"""뽑기 경주 화면 (OBS 브라우저 소스 /race). 닉네임은 canvas 글자로만 그려요."""

STR_RACE_PAGE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>뽑기 경주</title>
<style>html,body{margin:0;height:100%;overflow:hidden;background:transparent;font-family:"Malgun Gothic",sans-serif}
canvas{display:block;margin:auto}</style></head><body><canvas id="c"></canvas><script>
const c=document.getElementById('c'),x=c.getContext('2d'),W=680,H=420;
const PAL=['#E24B4A','#378ADD','#639922','#EF9F27','#7F77DD','#D4537E','#1D9E75','#85B7EB','#993C1D','#888780','#CECBF6','#0FB5C9'],PN=['빨강','파랑','초록','주황','보라','분홍','청록','하늘','갈색','회색','연보라','민트'],
clr=i=>PAL[(G.runners[i].number-1)%12],label=r=>r.number+'번 '+r.bets+'명',V=['추격 시점','하늘 시점','정면 시점'],INK='#2C2C2A';
const COL={swap:'#7F77DD',star:'#FAC775',rocket:'#E24B4A',giant:'#D4537E',boost:'#EF9F27',spring:'#ED93B1',shield:'#85B7EB',banana:'#FAEE5A',mud:'#633806',ice:'#B5D4F4',missile:'#A32D2D',bolt:'#185FA5'};
const BAD=['banana','mud','ice','bolt'];
let G=null,id=0,t0=0,e=0,K,S=1,SX=0,SZ=0,L=300,SC=1;
function fit(){SC=Math.min(innerWidth/W,innerHeight/H);const d=devicePixelRatio||1;c.width=W*SC*d;c.height=H*SC*d;c.style.width=W*SC+'px';c.style.height=H*SC+'px';SC*=d}
addEventListener('resize',fit);fit();
function at(i,t){const r=G.runners[i],f=Math.max(0,t)/G.frameSec,n=Math.min(Math.floor(f),r.frames.length-1),a=r.frames[n],b=r.frames[Math.min(n+1,r.frames.length-1)],j=Math.abs(b[0]-a[0])>6;
return{z:r.finish&&t>r.finish?L+Math.min((t-r.finish)*10,4):j?a[0]:a[0]+(b[0]-a[0])*Math.min(f-n,1),k:t>0?a[1]:null,sh:a[2]}}
// 소리: 파일 없이 브라우저가 직접 만들어요. 주소 뒤에 ?sound=0 (끄기) · ?volume=0~100
const Q=new URLSearchParams(location.search),VOL=Q.get('sound')==='0'?0:Math.max(0,Math.min(100,Number(Q.get('volume')??40)||0))/100;
let AC=null,OUT=null,prev=null,beat=0,heard=0;
function audio(){if(!VOL)return null;try{if(!AC){AC=new AudioContext();OUT=AC.createGain();OUT.gain.value=VOL;OUT.connect(AC.destination)}if(AC.state==='suspended')AC.resume()}catch(_){return null}return AC.state==='running'?AC:null}
addEventListener('pointerdown',audio);
function tone(f,dur,type,vol,delay,to){const a=audio();if(!a)return;heard++;const t=a.currentTime+(delay||0),o=a.createOscillator(),g=a.createGain();o.type=type||'square';o.frequency.setValueAtTime(f,t);if(to)o.frequency.exponentialRampToValueAtTime(to,t+dur);
g.gain.setValueAtTime(vol||.2,t);g.gain.exponentialRampToValueAtTime(.001,t+dur);o.connect(g);g.connect(OUT);o.start(t);o.stop(t+dur)}
const seq=(list,gap,dur,type,vol)=>list.forEach((f,i)=>tone(f,dur,type,vol,i*gap));
const MELODY=[523,659,784,659,587,698,880,698,523,659,784,1047,988,784,659,587],BASS=[131,147,131,196];
const SFX={swap:()=>seq([392,784,392,784],.08,.1,'sine',.3),star:()=>seq([784,988,1175,1568],.07,.12,'triangle',.3),rocket:()=>tone(200,.6,'sawtooth',.18,0,1200),giant:()=>tone(110,.5,'square',.2,0,330),
boost:()=>tone(330,.25,'square',.15,0,990),spring:()=>tone(250,.3,'sine',.3,0,900),shield:()=>seq([660,880],.08,.15,'sine',.25),banana:()=>tone(900,.35,'sine',.25,0,180),mud:()=>tone(160,.35,'triangle',.35,0,60),
ice:()=>seq([1760,1480,1245],.06,.12,'sine',.18),missile:()=>{tone(1200,.55,'sawtooth',.15,0,300);tone(90,.4,'square',.3,.55,40)},bolt:()=>tone(1500,.3,'sawtooth',.22,0,70)};
function itemSound(m){const k=Object.keys(SFX).find(n=>m.includes(G.names[n]));if(m.includes('막음')||m.includes('무적'))SFX.shield();else if(k)SFX[k]()}
function sounds(){if(!G)return;const p=prev;prev=e;if(p===null)return;const cross=t=>p<t&&e>=t;
for(const t of[-3,-2,-1])if(cross(t))tone(440,.18,'square',.25);if(cross(0)){tone(880,.5,'square',.3);beat=0}
G.log.forEach(m=>{if(cross(m.t))itemSound(m.msg)});
const v=G.event;if(v){for(const d of[0,.5,1])if(cross(v.t+d))tone(700,.35,'sawtooth',.2,0,350);if(cross(v.t+1.5)){if(v.kind=='tornado')seq([200,300,450,300,450,675,450,675,900],.25,.3,'sine',.3);else{tone(120,1.2,'sawtooth',.4,0,30);tone(60,1.5,'square',.3,0,25)}}}
if(cross(G.winTime))seq([523,659,784],.1,.2,'square',.25);if(G.backers.length<2&&cross(G.finalTime+2)){seq([523,523,523,659,784,659,784],.16,.22,'square',.25);tone(1047,.9,'triangle',.35,1.12)}
if(e>=0&&e<G.winTime&&!ev()){const n=Math.floor(e/.2);if(n!==beat){beat=n;tone(MELODY[n%16],.14,'triangle',.12);if(n%2==0)tone(BASS[Math.floor(n/8)%4],.18,'square',.07)}}}
function ev(){const v=G.event;if(!v)return null;const d=e-v.t;if(d<0||d>=4)return null;return{kind:v.kind,hit:v.hit,warn:d<1.5,p:Math.max(0,(d-1.5)/2.5),d}}
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2],nz=a=>{const l=Math.hypot(...a);return a.map(v=>v/l)},cr=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
function setCam(p,t,f,w,h){const F=nz(sub(t,p)),r=nz(cr([0,1,0],F));K={p,F,r,u:cr(F,r),f,w,h}}
function poly(pts,col,sh){const q=pts.map(p=>{const d=sub([SX+(p[0]-SX)*S,p[1]*S,SZ+(p[2]-SZ)*S],K.p);return[dot(d,K.r),dot(d,K.u),dot(d,K.F)]}),o=[];
q.forEach((a,i)=>{const b=q[(i+1)%q.length];if(a[2]>1)o.push(a);if((a[2]>1)!=(b[2]>1)){const k=(1-a[2])/(b[2]-a[2]);o.push([a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,1])}});
if(o.length<3)return;x.beginPath();o.forEach(v=>x.lineTo(K.w/2+v[0]*K.f/v[2],K.h/2-v[1]*K.f/v[2]));x.fillStyle=col;x.fill();if(sh){x.fillStyle=sh;x.fill()}}
function box(X,Y,Z,w,h,d,col){const a=X-w/2,b=X+w/2,t=Y+h,n=Z-d/2,f=Z+d/2,p=K.p;
if(p[1]>t)poly([[a,t,n],[b,t,n],[b,t,f],[a,t,f]],col,'rgba(255,255,255,.3)');
if(p[0]<a||p[0]>b){const s=p[0]<a?a:b;poly([[s,Y,n],[s,Y,f],[s,t,f],[s,t,n]],col,'rgba(0,0,0,.3)')}
if(p[2]<n||p[2]>f){const s=p[2]<n?n:f;poly([[a,Y,s],[b,Y,s],[b,t,s],[a,t,s]],col)}}
function face(X,Y,Z,dir,m){const s=Z+dir*.285;if((K.p[2]-s)*dir<=0)return;
const sh=(pts,col)=>poly(pts.map(p=>[X+p[0],Y+p[1],s]),col),q=(u,v,w,h,col)=>sh([[u-w/2,v-h/2],[u+w/2,v-h/2],[u+w/2,v+h/2],[u-w/2,v+h/2]],col),
ln=(a,b,cc,d)=>{const l=Math.hypot(cc-a,d-b),ox=-(d-b)/l*.022,oy=(cc-a)/l*.022;sh([[a+ox,b+oy],[cc+ox,d+oy],[cc-ox,d-oy],[a-ox,b-oy]],INK)};
for(const k of[-1,1]){q(k*.25,.2,.1,.06,'#ED93B1');
if(m==0){q(k*.15,.35,.09,.13,INK);q(k*.15-.015,.38,.035,.035,'#fff')}
if(m==1){q(k*.15,.32,.09,.09,INK);ln(k*.25,.47,k*.07,.4)}
if(m==2){ln(k*.22,.42,k*.09,.35);ln(k*.09,.35,k*.22,.28)}
if(m==3){ln(k*.23,.32,k*.15,.4);ln(k*.15,.4,k*.07,.32)}}
if(m==0){ln(-.1,.19,0,.13);ln(0,.13,.1,.19)}
if(m==1){q(0,.14,.26,.13,INK);q(0,.18,.2,.04,'#fff')}
if(m==2){ln(-.13,.1,-.05,.16);ln(-.05,.16,.05,.1);ln(.05,.1,.13,.16);q(.29,.48,.06,.1,'#85B7EB')}
if(m==3){sh([[-.15,.21],[.15,.21],[.08,.06],[-.08,.06]],INK);q(0,.09,.14,.05,'#ED93B1')}}
function hero(X,Z,col,g,y,m,dir,crown){box(X-.25,y,Z+g*.35,.3,.5,.3,'#444441');box(X+.25,y,Z-g*.35,.3,.5,.3,'#444441');box(X,.45+y,Z,.9,.8,.6,col);box(X,1.28+y,Z,.7,.6,.55,'#FAC775');face(X,1.28+y,Z,dir,m);
if(crown){box(X,1.9+y,Z,.5,.12,.4,'#EF9F27');for(const k of[-.2,0,.2])box(X+k,2.02+y,Z,.1,.18,.1,'#EF9F27')}}
const flat=(a,b,n,f,col)=>poly([[a,0,n],[b,0,n],[b,0,f],[a,0,f]],col);
function tag(t,px,py,col){x.font='500 11px sans-serif';x.textAlign='center';const w=x.measureText(t).width+10;x.fillStyle=col;x.fillRect(px-w/2,py-11,w,15);x.fillStyle='#fff';x.fillText(t,px,py)}
function view(v,ox,oy,w,h){const slots=G.lanes,gap=slots>6?1.6:2,half=slots*gap/2,wide=Math.max(1,half/6),lane=i=>(G.runners[i].number-1-(slots-1)/2)*gap,st=G.runners.map((r,i)=>at(i,e)),z=Math.min(Math.max(...st.map(s=>s.z)),L+3),s=w/W,E=ev();
x.save();x.translate(ox,oy);x.beginPath();x.rect(0,0,w,h);x.clip();
if(v==0)setCam([0,7*wide,z-4-14*wide],[0,1,z-4],600*s,w,h);
if(v==1)setCam([0,40*wide,z-7-7*wide],[0,0,z-7],700*s,w,h);
if(v==2)setCam([2,3.5*wide,z-3+15*wide],[0,1,z-3],660*s,w,h);
if(E&&v==1){const a=st.map(q=>q.z),lo=Math.min(...a),hi=Math.max(...a),m=(lo+hi)/2,u=Math.max(40,(hi-lo)*1.5+20);setCam([0,u,m-u*.35],[0,0,m],620*s,w,h)}
x.fillStyle=v==1?'#639922':'#85B7EB';x.fillRect(0,0,w,h);
if(E&&!E.warn&&E.kind=='shock'){const q=(1-E.p)*8;x.translate(Math.sin(e*55)*q,Math.cos(e*43)*q)}
flat(-60,60,z-60,z+90,'#639922');flat(-half,half,z-60,z+90,'#BA7517');
for(let k=0;k<=slots;k++)flat(-half+k*gap-.05,-half+k*gap+.05,z-60,z+90,'#FAEEDA');
for(let i=0;i<half*2;i++)for(let j=0;j<2;j++)flat(-half+i,Math.min(half,-half+i+1),L+j,L+j+1,(i+j)%2?'#fff':'#222');
if(E&&!E.warn&&E.kind=='shock'){const Z=z-35+E.p*50;flat(-7,7,Z,Z+1,'#fff')}
const items=[];G.runners.forEach((r,i)=>{items.push([lane(i),st[i].z,i,null]);r.items.forEach(m=>{if(e<m.t&&Math.abs(m.z-z)<60)items.push([lane(i),m.z+.6,-1,m])})});
for(let k=Math.floor((z-30)/8);k<(z+40)/8;k++)for(const X of[-half-2.5,-half-6])items.push([X,k*8,-1,null]);
const dp=i=>dot(sub([i[0],0,i[1]],K.p),K.F);items.sort((a,b)=>dp(b)-dp(a));
items.forEach(([X,Z,i,m])=>{if(i<0){if(!m){box(X,0,Z,.4,1,.4,'#854F0B');box(X,1,Z,1.6,1.6,1.6,'#3B6D11');return}
if(m.kind=='banana')box(X,0,Z,.9,.2,.35,COL.banana);else if(m.kind=='mud')box(X,0,Z,1.5,.06,1.2,COL.mud);else{const y=.5+Math.sin(e*4+Z)*.12;box(X,y,Z,.7,.7,.7,COL[m.kind]);box(X,y+.75,Z,.2,.2,.2,'#fff')}return}
const r=G.runners[i],q=st[i],k=q.k,win=i==G.finalists[0]&&e>=G.finalTime;let g=e>0&&e<r.finish&&k!='ice'?Math.sin(e*16+i):0,y=k=='spring'?Math.abs(Math.sin(e*6))*1.3:Math.abs(g)*.25,mood=win?3:k?(BAD.includes(k)?2:1):0;
if(E&&!E.warn){const w2=Math.sin(Math.PI*Math.min(E.p,1));if(E.kind=='tornado'){X+=Math.cos(e*7+i)*3*w2;y+=3.5*w2;mood=2}else if(E.hit.includes(i)){y+=Math.abs(Math.sin(E.p*9.4))*2*(1-E.p);mood=2}}
if(k=='boost'||k=='rocket'||k=='star')for(let j=1;j<(k=='boost'?4:7);j++)box(X,.6,Z-j*.7,.5-j*.06,.5-j*.06,.4,j%2?'#EF9F27':k=='star'?'#fff':'#E24B4A');
SX=X;SZ=Z;S=k=='giant'?1.7:1;hero(X,Z,k=='star'?(Math.floor(e*10)%2?'#FAC775':'#fff'):clr(i),g,y,mood,(k||E)&&v==0?-1:1,win||k=='star');S=1;
if(k=='ice')box(X,0,Z,1.3,2.2,1,'rgba(181,212,244,.5)');
if(k=='bolt'){box(X+.2,3.3,Z,.2,.6,.1,'#FAC775');box(X-.05,2.8,Z,.2,.6,.1,'#FAC775')}
if(q.sh)for(let j=0;j<5;j++){const a=e*5+j*1.26;box(X+Math.cos(a)*.9,1,Z+Math.sin(a)*.9,.18,.18,.18,'#85B7EB')}
const d=sub([X,2.6+y+(k=='giant'?1.4:0)+(i%2)*.6,Z],K.p),p=dot(d,K.F);if(p>1){const px=w/2+dot(d,K.r)*K.f/p,py=h/2-dot(d,K.u)*K.f/p;tag(slots>8?r.number+'번':label(r),px,py,clr(i));if(k&&w>300)tag(G.names[k],px,py-17,INK)}});
G.log.forEach(m=>{if(m.from===undefined)return;const p=(e-m.t)/.6;if(p>0&&p<1){const X=lane(m.from)+(lane(m.to)-lane(m.from))*p,Z=st[m.from].z+(st[m.to].z-st[m.from].z)*p;box(X,2+Math.sin(p*3.14)*2,Z,.35,.35,1,'#A32D2D')}});
tag(V[v],42,20,INK);x.restore()}
function soundHint(){if(VOL&&AC&&AC.state!=='running')tag('화면을 한 번 클릭하면 소리가 나요',W/2,H-30,INK)}
function txt(t,X,Y,s,col){x.font='500 '+s+'px sans-serif';x.textAlign='center';x.fillStyle=col||'#fff';x.fillText(t,X,Y)}
function result(){const i=G.finalists[0],r=G.runners[i],name=G.backers[spin?spin.champion:0];x.fillStyle='#222';x.fillRect(0,0,W,H);txt('최종 우승',W/2,40,28,'#FAC775');
x.save();x.translate(W/2-130,50);setCam([1.2,2.4,-5],[0,1.2,0],370,260,220);box(0,-.3,0,2,.3,1.5,'#EF9F27');hero(0,0,clr(i),0,Math.abs(Math.sin(e*6))*.25,3,-1,true);x.restore();
txt(name.slice(0,14)+' 님',W/2,318,38);txt(r.number+'번 '+PN[r.number-1]+' 말에 건 '+G.backers.length+'명 중 당첨 · 참여 '+G.total+'명',W/2,346,16,'#FAC775');
for(let j=0;j<110;j++){x.fillStyle=PAL[j%6];x.fillRect((j*97+j*j*13)%W,(j*53+e*(70+j%7*18))%H,5,8)}}
function podium(){const i=G.finalists[0],r=G.runners[i],b=G.backers;x.fillStyle='#222';x.fillRect(0,0,W,H);txt(r.number+'번 말 승리!',W/2,40,28,'#FAC775');
if(i!==G.rank[0])txt('앞선 말에는 건 사람이 없었어요',W/2,64,13,'#D3D1C7');
x.save();x.translate(30,90);setCam([1.2,2.4,-5],[0,1.2,0],370,220,240);box(0,-.3,0,2,.3,1.5,'#EF9F27');hero(0,0,clr(i),0,Math.abs(Math.sin(e*6))*.25,3,-1,true);x.restore();
txt('이 말에 건 사람 '+b.length+'명',470,100,18);b.slice(0,27).forEach((n,j)=>txt(n.slice(0,8),340+j%3*130,134+Math.floor(j/3)*25,14,'#D3D1C7'));
if(b.length>27)txt('외 '+(b.length-27)+'명',470,370,13,'#D3D1C7');txt('룰렛을 기다리는 중…',140,370,14,'#D3D1C7')}
// 룰렛: 1등 말에 건 사람들의 칸은 모두 같은 크기. 당첨 칸 번호는 프로그램이 알려줘요.
let spin=null,tick=-1,fan=false;
function roulette(t){const b=G.backers,n=b.length,a=2*Math.PI/n,p=Math.min(t/6,1),end=2*Math.PI*6-(spin.champion*a+a*.62),rot=end*(1-Math.pow(1-p,4)),cx=W/2,cy=225,R=165;
x.fillStyle='#222';x.fillRect(0,0,W,H);txt('최종 룰렛 · '+n+'명',cx,32,22,'#FAC775');
b.forEach((name,j)=>{const s=-Math.PI/2+j*a+rot;x.beginPath();x.moveTo(cx,cy);x.arc(cx,cy,R,s,s+a);x.fillStyle=PAL[j%11+(j==n-1&&j%11==0?1:0)];x.fill();if(n<=60){x.strokeStyle='#fff';x.lineWidth=1;x.stroke()}
if(n<=30){x.save();x.translate(cx,cy);x.rotate(s+a/2);x.font='500 '+(n>16?10:14)+'px sans-serif';x.textAlign='right';x.fillStyle='#fff';x.strokeStyle=INK;x.lineWidth=3;x.strokeText(name.slice(0,8),R-10,4);x.fillText(name.slice(0,8),R-10,4);x.restore()}});
x.beginPath();x.moveTo(cx-16,44);x.lineTo(cx+16,44);x.lineTo(cx,80);x.fillStyle='#fff';x.fill();
const k=((Math.floor((-rot%(2*Math.PI)+2*Math.PI)/a))%n+n)%n;if(n>30){x.fillStyle='rgba(0,0,0,.85)';x.fillRect(cx-120,cy-26,240,52);txt(b[k].slice(0,12),cx,cy+9,24)}
const q=Math.floor(rot/a);if(p<1&&q!==tick){tick=q;tone(900,.04,'square',.15)}}
function draw(){x.setTransform(SC,0,0,SC,0,0);x.clearRect(0,0,W,H);if(!G)return;
requestAnimationFrame(soundHint);
if(e>G.finalTime+2){if(G.backers.length<2){result();return}if(!spin){podium();return}
const t=(performance.now()-spin.at)/1000;if(t<7){roulette(t);return}if(!fan){fan=true;seq([523,523,523,659,784,659,784],.16,.22,'square',.25)}result();return}
const E=ev(),intro=e<0,main=intro?(e<-2?1:e<-1?2:0):E?1:0;view(main,0,0,W,H);
if(!intro&&!E&&e<G.winTime){view(1,W-188,8,180,110);view(2,W-188,124,180,110)}
if(E&&!E.warn&&E.kind=='tornado'){x.fillStyle='rgba(38,33,92,.25)';x.fillRect(0,0,W,H);for(let i=0;i<50;i++){const a=e*6+i*.7,d=20+i*3.2;x.fillStyle=i%2?'#AFA9EC':'#fff';x.fillRect(W/2+Math.cos(a)*d,H/2+Math.sin(a)*d*.45,6,6)}}
x.fillStyle='#222';x.fillRect(150,H-18,380,6);G.runners.forEach((r,i)=>{x.fillStyle=clr(i);x.beginPath();x.arc(150+380*Math.min(at(i,e).z/L,1),H-15,6,0,7);x.fill()});
G.log.filter(m=>e>=m.t&&e<m.t+2).slice(-3).forEach((m,j)=>{x.fillStyle=m.big?'#534AB7':'rgba(0,0,0,.65)';x.fillRect(10,H-52-j*30,330,26);txt(m.msg,175,H-34-j*30,14)});
let banner=intro?String(Math.ceil(-e)):e>=G.winTime&&e<G.winTime+2?'골인!':'';
if(E)banner=E.warn?'경고! '+(E.kind=='tornado'?'회오리':'충격파'):(E.kind=='tornado'?'자리가 섞여요':'뒤로 밀려요');
if(banner){x.fillStyle=E&&E.warn?'#A32D2D':'rgba(0,0,0,.8)';x.fillRect(W/2-130,30,260,52);txt(banner,W/2,66,28)}}
function frame(){if(G)e=(performance.now()-t0)/1000-3;sounds();draw();requestAnimationFrame(frame)}
function poll(){fetch('/racedata?have='+id,{cache:'no-store'}).then(r=>r.json()).then(d=>{if(d.id!==id){if(d.race===undefined)return;id=d.id;G=d.race;prev=null;spin=null;fan=false;if(G){L=G.length;t0=performance.now()-d.elapsed*1000;prev=d.elapsed<1.5?-3.01:null;audio()}}
if(d.spin&&!spin){spin={champion:d.spin.champion,at:performance.now()-d.spin.elapsed*1000};fan=d.spin.elapsed>8}}).catch(()=>{}).then(()=>setTimeout(poll,700))}
poll();frame();
</script></body></html>
"""
