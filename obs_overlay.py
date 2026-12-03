"""
OBS 채팅 화면 (내 컴퓨터 안에서만 열리는 작은 웹 서버)
=====================================================

OBS 에서 쓰는 방법
  - 방송 화면에 채팅 띄우기:  소스 [+] → 브라우저 → http://127.0.0.1:8765/chat   (보기 전용)
  - OBS 창 안에 붙이기:       [독] → 사용자 지정 브라우저 독 → http://127.0.0.1:8765/dock
                             (방송 상태 + 채팅 + 제목 입력칸 + 채팅 입력칸. 스트리머만 봐요)

주소 뒤에 옵션을 붙일 수 있어요. (예: http://127.0.0.1:8765/chat?theme=light&size=24&lines=20)
  theme=dark|light   글자색 (기본 dark = 흰 글자 + 그림자, 투명 배경에 어울려요)
  bg=transparent|solid   배경 (방송 화면용 /chat 은 기본 transparent, OBS 독 /dock 은 기본 solid=어두운 배경)
                     (OBS 독은 투명 배경을 흰색으로 보여줘서, 흰 글씨가 안 보이는 일이 없게 독은 어둡게 칠해요)
  rowalpha=65        theme=dark 일 때 채팅 줄 뒤 어두운 상자의 진하기(0~100, 기본 65). 밝은 게임 화면 위에서 안 보이면 올리세요
  size=20            글자 크기(px, 12~60)
  lines=30           보관하는 줄 수 (5~500). 방송 화면용 /chat 은 기본 30(맨 아래부터 쌓여요),
                     OBS 독 /dock 은 기본 300 이고 위로 스크롤해서 이전 채팅을 볼 수 있어요
  time=0|1           시간 표시 (기본 0)
  donation=0|1       후원 · 구독 카드 표시 (기본 1)
  alert=0            영상 후원 알림 화면을 숨겨요 (기본: [보기] → OBS 영상 후원 알림 주소 설정 에 주소를 넣었으면 위쪽에 같이 나와요)
  altheight=55       영상 후원 알림 화면이 차지할 높이(%, 20~80, 기본 55). 나머지 아래쪽이 채팅이에요
  input=1            OBS 독용 도구 표시: 맨 위 방송 상태(방송 중 · 시청자 · 카테고리 · 제목 · 게임) +
                     맨 아래 제목 입력칸 + 채팅 입력칸. (방송 화면용 브라우저 소스에는 붙이지 마세요)
  status=0 / title=0 input=1 일 때 상태줄 / 제목 입력칸을 숨겨요 (채팅 입력칸만 쓰고 싶을 때)
  backlog=0|1        열 때 지난 채팅도 보여줄지 (기본 0. input=1 독에서는 기본 1)
  hint=1             '채팅 기다리는 중' / '연결 안 됨' 안내 글을 보여줘요 (input=1 독에서는 기본으로 보여요)

영상 후원 (같은 화면에 같이 보기)
  치지직 스튜디오의 '알림 주소'(방송용으로 OBS 브라우저 소스에 넣는 그 주소)를 프로그램에 한 번 넣어 두면,
  이 채팅 화면 위쪽에 그 알림 화면(영상 후원 재생 포함)이 같이 나와요. OBS 소스 하나로 채팅 + 영상 후원이 끝나요.
  - 프로그램이 영상 주소를 받는 게 아니라, 치지직이 주는 알림 화면을 그대로 보여주는 거예요.
  - 알림 주소에는 내 채널 비밀 값이 들어 있어요. 남에게 보여주지 마세요. (init.json 에 저장돼요)
  - 네이버(*.naver.com) 의 https 주소만 허용해요.

안전하게
  - 127.0.0.1(내 컴퓨터)에서만 열려요. 같은 와이파이의 다른 기기에서는 못 봐요.
  - 채팅 · 후원 내용만 내보내요. 키 · 토큰 · 설정은 이 서버가 알지도 못해요.
  - 화면은 글자를 textContent 로만 그려서, 채팅에 이상한 코드가 들어 있어도 실행되지 않아요.
  - 올바른 Host(127.0.0.1 / localhost) 로 온 요청만 받아요. (웹사이트가 몰래 접속하는 걸 막아요)
  - 채팅 보내기(/send) · 제목 바꾸기(/title)는 켤 때마다 새로 만드는 비밀 표(토큰) + JSON + 같은 주소에서 온
    요청일 때만 받아요. (다른 웹사이트가 내 이름으로 채팅을 보내거나 제목을 바꾸지 못하게 막아요.
    채팅은 100자 · 1.5초에 한 번, 제목은 100자 · 3초에 한 번까지)
  - 게임 짝 저장(/pair) · 후보 검색(/pairsearch)도 같은 비밀 표가 있어야 해요. /pair 는 프로그램이 알려 준 후보
    목록에 있는 카테고리만 받아요. (화면이 보낸 아무 값이나 저장하지 않아요)
  - 방송 상태(/status)는 방송 중 여부 · 시청자 수 · 제목 · 카테고리 · 현재 게임만 내보내요. (키 · 토큰 없음)
"""

import hashlib
import json
import secrets
import threading
import time
import urllib.parse
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, Deque, Dict, List, Optional, Tuple

from race_page import STR_RACE_PAGE

N_DEFAULT_PORT = 8765
N_KEEP_EVENTS = 500        # 독이 위로 스크롤해서 볼 수 있는 이전 채팅 수 (lines 옵션 최대와 같게)
STR_HOST = "127.0.0.1"
N_MAX_POLL_EVENTS = 500
TUPLE_ALERT_SUFFIXES = ("naver.com",)   # 영상 후원 알림 주소로 허용하는 도메인 (그 아래 주소 포함)
N_MAX_ALERT_URL = 800
N_MAX_TITLE_CHARS = 100
F_TITLE_INTERVAL_SEC = 3.0
N_MAX_PAIR_CHARS = 200             # 후보 열쇠("종류|아이디") 또는 검색어 길이
F_PAIR_INTERVAL_SEC = 1.0
N_MAX_SEND_CHARS = 100          # 치지직 채팅 한 번에 보낼 수 있는 길이
N_MAX_BODY_BYTES = 2048
F_SEND_INTERVAL_SEC = 1.5

STR_CSP = ("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
           "img-src https://*.pstatic.net https://*.naver.net https://*.naver.com; connect-src 'self'")

def IsAllowedAlertUrl(strUrl: str) -> bool:
    """영상 후원 알림 주소로 써도 되는지: https + 네이버 도메인 + 아이디/비밀번호(user@) 없음 + 공백 · 따옴표 없음."""
    if not isinstance(strUrl, str) or not strUrl or len(strUrl) > N_MAX_ALERT_URL:
        return False
    if any(ch.isspace() or ch in "\"'<>\\`" for ch in strUrl) or not strUrl.isascii():
        return False
    try:
        objParsed = urllib.parse.urlparse(strUrl)
        strHost = (objParsed.hostname or "").lower().rstrip(".")
        objParsed.port  # 포트 숫자가 이상하면 여기서 에러
    except ValueError:
        return False
    if objParsed.scheme != "https" or objParsed.username is not None or objParsed.password is not None:
        return False
    return any(strHost == strSuffix or strHost.endswith("." + strSuffix) for strSuffix in TUPLE_ALERT_SUFFIXES)


STR_PAGE = r"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><title>OBS chat</title>
<style>
html,body{margin:0;padding:0;background:transparent;overflow:hidden;font-family:"Malgun Gothic","Apple SD Gothic Neo",sans-serif}
body.solid{background:#101114}
#log{position:fixed;left:0;right:0;bottom:0;padding:6px 10px;display:flex;flex-direction:column;justify-content:flex-end}
/* 맨 아래부터 쌓이게(justify-content:flex-end): 칸보다 많아지면 오래된 위쪽이 잘리고 새 채팅은 항상 보여요 */
.row{flex:0 0 auto;display:flex;margin:0 0 5px 0;border-radius:6px;overflow:hidden;animation:in .25s ease-out;word-break:break-word}
.bar{flex:0 0 4px}
.body{padding:4px 9px;line-height:1.35}
.nick{font-weight:700;margin-right:6px}
.time{opacity:.65;font-size:.75em;margin-right:6px}
.badge{font-size:.7em;color:#fff;padding:1px 5px;border-radius:4px;margin-right:6px;vertical-align:middle}
#tools{position:fixed;left:0;right:0;bottom:0;display:none;flex-direction:column;gap:6px;padding:6px 10px;background:rgba(20,20,24,.94)}
#tools form{display:flex;gap:6px}
#tools input{flex:1;min-width:0;font-size:15px;padding:6px 8px;border-radius:6px;border:1px solid #555;background:#1e1f24;color:#fff}
#tools button{font-size:14px;padding:6px 12px;border-radius:6px;border:0;color:#fff;cursor:pointer;white-space:nowrap}
#go{background:#2f9e44}#tgo{background:#1971c2}
#tools button:disabled{opacity:.5}
#stat{position:fixed;left:0;right:0;top:0;display:none;padding:6px 10px;background:rgba(20,20,24,.94);color:#e9ecef;font-size:14px;line-height:1.5}
#stat .chip{display:inline-block;padding:1px 9px;border-radius:10px;background:#495057;color:#fff;margin-right:6px;font-size:13px}
#stat .live{background:#e03131}#stat .t{font-weight:700;display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#stat .sub{color:#adb5bd;font-size:12px}
#notice{display:none;margin-top:6px;padding:5px 8px;background:#f59f00;color:#1f2937;border-radius:6px;font-size:13px;font-weight:600;line-height:1.4}
#nclose{float:right;margin-left:8px;border:0;background:transparent;color:#1f2937;font-size:15px;cursor:pointer}
#ncands{margin-top:4px}
#ncands button{margin:3px 4px 0 0;padding:3px 10px;border:0;border-radius:12px;background:#1f2937;color:#fff;font-size:13px;cursor:pointer}
#ncands button:disabled{opacity:.5}
#nform{display:flex;gap:4px;margin-top:5px}
#nform input{flex:1;min-width:0;font-size:13px;padding:3px 6px;border-radius:6px;border:1px solid #b27800;background:#fff8e1;color:#1f2937}
#nform button{padding:3px 10px;border:0;border-radius:6px;background:#1f2937;color:#fff;font-size:13px;cursor:pointer}
#log.scroll{justify-content:flex-start;overflow-y:auto;overflow-x:hidden;scrollbar-width:thin}
#log.scroll>.row:first-child{margin-top:auto}   /* 채팅이 적을 땐 아래쪽에 모여요 */
#log.scroll::-webkit-scrollbar{width:8px}#log.scroll::-webkit-scrollbar-thumb{background:#5c5f66;border-radius:4px}
#newbtn{position:fixed;left:50%;transform:translateX(-50%);bottom:90px;display:none;padding:5px 14px;border:0;border-radius:14px;background:#1971c2;color:#fff;font-size:13px;cursor:pointer;box-shadow:0 2px 6px rgba(0,0,0,.5)}
#hint{white-space:pre-line;position:fixed;left:12px;right:12px;top:42%;text-align:center;font-size:14px;color:#adb5bd;text-shadow:0 1px 2px #000;display:none}
#hint.err{color:#ffa8a8}
#msg{position:fixed;left:12px;right:12px;bottom:90px;font-size:13px;color:#ffa8a8;text-shadow:0 1px 2px #000;display:none}
.dark .row{background:rgba(0,0,0,var(--rowalpha,.65))}
.dark .txt{color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.9),0 0 2px rgba(0,0,0,.9)}
.light .row{background:rgba(255,255,255,.80)}
.light .txt{color:#1f2937}
.sys{justify-content:center;opacity:.7;font-size:.75em;background:transparent!important;color:#9ca3af}
.don{background:#fff3bf!important;color:#1f2937}
.don .bar{flex-basis:6px;background:#f08c00}
.don .kind{font-weight:700;color:#d9480f;font-size:1.1em;margin-right:6px}
.don .nick{color:#1f2937!important}
img.em{height:1.5em;vertical-align:middle;margin:0 1px}
@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
</style></head>
<body><div id="log"></div>
<div id="alertbox"></div>
<div id="stat"><span id="chips"></span><span class="t" id="ttext"></span><span class="sub" id="sub"></span><div id="notice"><button id="nclose" type="button" title="닫기">✕</button><span id="ntext"></span><div id="ncands"></div><form id="nform" autocomplete="off"><input id="nq" maxlength="100" placeholder="맞는 이름이 없으면 다른 이름으로 검색 (예: 다크 소울 2)"><button type="submit">검색</button></form></div></div>
<div id="hint"></div>
<button id="newbtn" type="button"></button>
<div id="msg"></div>
<div id="tools">
<form id="tform" autocomplete="off"><input id="ttl" maxlength="100" placeholder="방송 제목 (바꾸려면 입력 후 Enter)"><button id="tgo" type="submit">제목 변경</button></form>
<form id="bar" autocomplete="off"><input id="txt" maxlength="100" placeholder="채팅 입력 후 Enter (최대 100자)"><button id="go" type="submit">보내기</button></form>
</div>
<script>
(function(){
var q=new URLSearchParams(location.search);
if(location.pathname==='/dock'&&!q.has('input'))q.set('input','1');  // /dock 주소는 input=1 을 따로 안 붙여도 돼요
function num(k,d,lo,hi){var v=parseInt(q.get(k),10);if(isNaN(v))v=d;return Math.max(lo,Math.min(hi,v));}
var isDock=q.get('input')==='1';
var size=num('size',20,12,60),maxLines=num('lines',isDock?300:30,5,500);
var showTime=q.get('time')==='1',showDon=q.get('donation')!=='0',backlog=q.get('backlog')==='1'||(q.get('input')==='1'&&q.get('backlog')!=='0');
var theme=q.get('theme')==='light'?'light':'dark';
var log=document.getElementById('log');
log.className=theme;log.style.fontSize=size+'px';
log.style.setProperty('--rowalpha',(num('rowalpha',65,0,100)/100).toString());
// 독(input=1)은 기본으로 어두운 배경 (OBS 독은 투명 배경을 흰색으로 보여줘서 흰 글씨가 안 보여요). 방송 화면은 기본 투명.
if(q.get('bg')==='solid'||(q.get('input')==='1'&&q.get('bg')!=='transparent'))document.body.className='solid';
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function fill(box,parts){
  (parts||[]).forEach(function(p){
    if(p[0]==='e'){var i=el('img','em');i.alt=p[2]||'';i.src=p[1];box.appendChild(i);}
    else box.appendChild(document.createTextNode(p[1]));
  });
}
function add(ev){
  var row=el('div','row'),bar=el('div','bar'),body=el('div','body');
  if(ev.type==='system'){row.className='row sys';body.textContent='— '+ev.text+' —';row.appendChild(body);}
  else if(ev.type==='donation'){
    if(!showDon)return;
    row.className='row don';bar.style.background='';
    body.appendChild(el('span','kind',ev.kind+(ev.amount?' '+ev.amount:'')));
    body.appendChild(el('span','nick',ev.nick));
    if(ev.parts&&ev.parts.length){body.appendChild(el('br'));fill(body,ev.parts);}
    row.appendChild(bar);row.appendChild(body);
  }else{
    bar.style.background=ev.color||'#888';
    if(showTime&&ev.time)body.appendChild(el('span','time txt',ev.time));
    if(ev.type==='youtube'){var y=el('span','badge','YT');y.style.background='#ff0000';body.appendChild(y);}
    if(ev.role){var b=el('span','badge',ev.role);b.style.background=ev.roleColor||'#495057';body.appendChild(b);}
    var n=el('span','nick',ev.nick);n.style.color=ev.color||'#fff';body.appendChild(n);
    body.appendChild(el('br'));
    var t=el('span','txt');fill(t,ev.parts);body.appendChild(t);
    row.appendChild(bar);row.appendChild(body);
  }
  var atBottom=!isDock||(log.scrollHeight-log.scrollTop-log.clientHeight<60);
  log.appendChild(row);
  while(log.children.length>maxLines)log.removeChild(log.firstChild);
  if(isDock){
    if(atBottom){log.scrollTop=log.scrollHeight;setUnread(0);}
    else setUnread(unread+1);   // 이전 채팅을 보는 중이면 끌어내리지 않고 "새 채팅 N개" 로 알려요
  }
}
var unread=0,newbtn=document.getElementById('newbtn');
function setUnread(n){unread=n;newbtn.style.display=n>0?'block':'none';if(n>0)newbtn.textContent='새 채팅 '+n+'개 ↓';}
function toBottom(){log.scrollTop=log.scrollHeight;setUnread(0);}
newbtn.addEventListener('click',toBottom);
if(isDock){
  log.classList.add('scroll');
  log.addEventListener('scroll',function(){if(log.scrollHeight-log.scrollTop-log.clientHeight<60)setUnread(0);});
}
var ALERT=@@ALERT@@;
if(ALERT&&q.get('alert')!=='0'&&(q.get('input')!=='1'||q.get('alert')==='1')){
  var altH=num('altheight',55,20,80),f=document.createElement('iframe');
  f.src=ALERT;f.setAttribute('sandbox','allow-scripts allow-same-origin');f.referrerPolicy='no-referrer';f.allow='autoplay';
  f.style.cssText='position:fixed;left:0;top:0;width:100%;height:'+altH+'%;border:0;background:transparent;pointer-events:none';
  document.getElementById('alertbox').appendChild(f);log.style.maxHeight=(100-altH)+'%';if(!isDock)log.style.overflow='hidden';
}
var TOKEN="@@TOKEN@@",VER="@@VER@@";
var dock=q.get('input')==='1';
if(dock){
  var tools=document.getElementById('tools'),stat=document.getElementById('stat'),msg=document.getElementById('msg');
  var showStat=q.get('status')!=='0',showTitle=q.get('title')!=='0';
  tools.style.display='flex';
  if(!showTitle)document.getElementById('tform').style.display='none';
  if(showStat)stat.style.display='block';
  function layout(){
    log.style.bottom=(tools.offsetHeight+4)+'px';msg.style.bottom=(tools.offsetHeight+8)+'px';
    log.style.top=showStat?(stat.offsetHeight+4)+'px':'0px';newbtn.style.bottom=(tools.offsetHeight+10)+'px';
  }
  layout();window.addEventListener('resize',layout);
  function note(t){msg.textContent=t;msg.style.display=t?'block':'none';if(t)setTimeout(function(){msg.style.display='none';},4000);}
  function post(path,text,btn,input,okFn){
    if(!text||btn.disabled)return;btn.disabled=true;
    fetch(path,{method:'POST',cache:'no-store',headers:{'Content-Type':'application/json','X-Overlay-Token':TOKEN},body:JSON.stringify({text:text})})
      .then(function(r){return r.json().then(function(d){return [r.ok,d];});})
      .then(function(x){if(x[0]){note('');if(okFn)okFn();}else note(x[1].error||'보내지 못했어요');})
      .catch(function(){note('프로그램에 연결할 수 없어요');})
      .then(function(){btn.disabled=false;input.focus();});
  }
  var txt=document.getElementById('txt'),go=document.getElementById('go'),ttl=document.getElementById('ttl'),tgo=document.getElementById('tgo');
  document.getElementById('bar').addEventListener('submit',function(e){
    e.preventDefault();post('/send',txt.value.trim(),go,txt,function(){txt.value='';});});
  document.getElementById('tform').addEventListener('submit',function(e){
    e.preventDefault();post('/title',ttl.value.trim(),tgo,ttl,function(){ttl.blur();note('');});});
  var firstStat=true;
  function chip(text,cls){var c=el('span','chip'+(cls?' '+cls:''),text);return c;}
  var dismissed='';
  document.getElementById('nclose').addEventListener('click',function(){
    dismissed=document.getElementById('ntext').textContent;document.getElementById('notice').style.display='none';layout();
    postJson('/noticeclose','x',function(){});   // 프로그램 쪽 알림도 같이 꺼요 (어느 쪽에서 닫아도 둘 다 꺼져요)
  });
  var lastCands='';
  function showCands(list){   // 후보 카테고리 버튼들. 버튼을 누르면 이 게임의 짝으로 저장해요. (모양이 바뀔 때만 다시 그려요)
    var key=JSON.stringify(list||[]);if(key===lastCands)return;lastCands=key;
    var box=document.getElementById('ncands');box.textContent='';
    (list||[]).forEach(function(c){
      var b=el('button','',c.name);b.type='button';b.title='이 게임의 치지직 카테고리를 이걸로 저장하고 바꿔요';
      b.addEventListener('click',function(){
        b.disabled=true;
        postJson('/pair',c.key,function(ok,err){b.disabled=false;if(ok){note('짝을 저장했어요: '+c.name);setTimeout(pollStatus,500);}else note(err||'저장하지 못했어요');});
      });
      box.appendChild(b);
    });
  }
  function postJson(path,text,done){
    fetch(path,{method:'POST',cache:'no-store',headers:{'Content-Type':'application/json','X-Overlay-Token':TOKEN},body:JSON.stringify({text:text})})
      .then(function(r){return r.json().then(function(d){return [r.ok,d];});})
      .then(function(x){done(x[0],(x[1]||{}).error);})
      .catch(function(){done(false,'프로그램에 연결할 수 없어요');});
  }
  document.getElementById('nform').addEventListener('submit',function(e){
    e.preventDefault();var q=document.getElementById('nq').value.trim();if(!q)return;
    postJson('/pairsearch',q,function(ok,err){if(ok){note('검색하는 중…');setTimeout(pollStatus,1500);}else note(err||'검색하지 못했어요');});
  });
  function showNotice(t,cands){   // 프로그램이 알려주는 주의 (예: 게임 카테고리를 못 찾았어요). 같은 알림은 닫으면 다시 안 떠요.
    var box=document.getElementById('notice');
    if(t&&t!==dismissed){document.getElementById('ntext').textContent=t;box.style.display='block';showCands(cands);}
    else{box.style.display='none';if(!t){dismissed='';lastCands='';}}
  }
  function showStatus(d){
    showNotice((d&&d.notice)||'',(d&&d.candidates)||[]);
    var chips=document.getElementById('chips');chips.textContent='';
    if(!d||d.live===undefined){document.getElementById('ttext').textContent='방송 상태를 아직 못 받았어요 (프로그램에서 [새로고침])';layout();return;}
    chips.appendChild(chip(d.live?'● 방송 중':'방송 꺼짐',d.live?'live':''));
    if(d.live)chips.appendChild(chip('시청자 '+Number(d.viewers||0).toLocaleString()+'명'));
    if(d.category)chips.appendChild(chip(d.category));
    document.getElementById('ttext').textContent=d.title||'(제목 없음)';
    var sub=[];if(d.game)sub.push('게임: '+d.game);sub.push(d.loggedIn?'치지직 로그인됨':'치지직 로그인 필요');if(d.at)sub.push('갱신 '+d.at);
    document.getElementById('sub').textContent=sub.join('  ·  ');
    if(firstStat&&showTitle&&d.title&&!ttl.value){ttl.value=d.title;}
    firstStat=false;layout();
  }
  function pollStatus(){jf('/status').then(function(r){return r.json();}).then(showStatus).catch(function(){});}
  pollStatus();setInterval(pollStatus,3000);
}
var last=backlog?0:-1,busy=false;
function jf(url){var c=new AbortController();setTimeout(function(){c.abort();},4000);return fetch(url,{cache:'no-store',signal:c.signal});}
var hint=document.getElementById('hint'),showHint=q.get('input')==='1'||q.get('hint')==='1';
function setHint(t,err){if(!showHint)return;hint.textContent=t;hint.className=err?'err':'';hint.style.display=t?'block':'none';}
function poll(){
  if(busy)return;busy=true;
  jf('/events?after='+last).then(function(r){if(!r.ok)throw new Error('http');return r.json();}).then(function(d){
    if(d.ver&&d.ver!==VER){location.reload();return;}   // 프로그램이 업데이트돼 화면 모양이 바뀌었으면 OBS 독 · 소스가 스스로 새로고침해요
    (d.events||[]).forEach(add);last=d.last;
    setHint(log.children.length?'':'채팅을 기다리는 중… (연결됨)',false);
  }).catch(function(){setHint('프로그램에 연결할 수 없어요.\n방송 도우미 → [보기] → OBS 채팅 화면 켜기 가 체크돼 있는지, 주소의 포트 번호가 맞는지 확인해 주세요.',true);}).then(function(){busy=false;});
}
setInterval(poll,600);poll();
})();
</script></body></html>
"""

# 화면 모양(STR_PAGE)이 바뀌면 달라지는 번호. 열려 있는 OBS 독 · 소스가 이 번호가 달라진 걸 보고 스스로 새로고침해요.
STR_PAGE_VERSION = hashlib.sha1(STR_PAGE.encode("utf-8")).hexdigest()[:8]


class _Handler(BaseHTTPRequestHandler):
    server_version = "BangsongOverlay"
    protocol_version = "HTTP/1.0"

    def log_message(self, strFormat, *args):  # 콘솔에 찍지 않아요.
        pass

    def _Send(self, nCode: int, baBody: bytes, strType: str, strFrameSrc: str = "") -> None:
        self.send_response(nCode)
        self.send_header("Content-Type", strType)
        self.send_header("Content-Length", str(len(baBody)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", STR_CSP + (f"; frame-src https://{strFrameSrc}" if strFrameSrc else ""))
        self.end_headers()
        self.wfile.write(baBody)

    def do_GET(self):  # noqa: N802 (표준 이름)
        objOverlay: "OverlayServer" = self.server.objOverlay
        # 올바른 Host 로 온 요청만 (다른 웹사이트가 내 주소로 몰래 접속하는 걸 막아요)
        if not objOverlay.IsAllowedHost(self.headers.get("Host", "")):
            self._Send(403, b"forbidden", "text/plain; charset=utf-8")
            return
        objUrl = urllib.parse.urlparse(self.path)
        if objUrl.path in ("/", "/chat", "/dock"):
            strAlert = objOverlay.strAlertUrl if IsAllowedAlertUrl(objOverlay.strAlertUrl) else ""
            strPage = (STR_PAGE.replace("@@TOKEN@@", objOverlay.strToken).replace("@@VER@@", STR_PAGE_VERSION)
                       .replace("@@ALERT@@", json.dumps(strAlert).replace("</", "<\\/")))
            self._Send(200, strPage.encode("utf-8"), "text/html; charset=utf-8",
                       strFrameSrc=urllib.parse.urlparse(strAlert).netloc if strAlert else "")
        elif objUrl.path == "/race":
            self._Send(200, STR_RACE_PAGE.encode("utf-8"), "text/html; charset=utf-8")
        elif objUrl.path == "/racedata":
            strHave = urllib.parse.parse_qs(objUrl.query).get("have", [""])[0]
            self._SendJson(200, objOverlay.GetRace(strHave))
        elif objUrl.path == "/status":
            self._SendJson(200, objOverlay.GetStatus())
        elif objUrl.path == "/events":
            try:
                nAfter = int(urllib.parse.parse_qs(objUrl.query).get("after", ["0"])[0])
            except ValueError:
                nAfter = 0
            baBody = json.dumps(dict(objOverlay.EventsAfter(nAfter), ver=STR_PAGE_VERSION), ensure_ascii=False).encode("utf-8")
            self._Send(200, baBody, "application/json; charset=utf-8")
        else:
            self._Send(404, b"not found", "text/plain; charset=utf-8")

    def _SendJson(self, nCode: int, dictBody: dict) -> None:
        self._Send(nCode, json.dumps(dictBody, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_POST(self):  # noqa: N802 — 채팅 보내기(/send) · 제목 바꾸기(/title)만 받아요.
        objOverlay: "OverlayServer" = self.server.objOverlay
        strPath = urllib.parse.urlparse(self.path).path
        if strPath not in ("/send", "/title", "/pair", "/pairsearch", "/noticeclose"):
            self._Send(405, b"method not allowed", "text/plain; charset=utf-8")
            return
        if not objOverlay.IsAllowedHost(self.headers.get("Host", "")):
            self._Send(403, b"forbidden", "text/plain; charset=utf-8")
            return
        # 다른 웹사이트가 만든 요청 막기: 같은 주소에서 온 것 + JSON + 비밀 표(토큰)가 모두 맞아야 해요.
        strOrigin = (self.headers.get("Origin") or "").lower()
        if strOrigin and strOrigin not in (f"http://{STR_HOST}:{objOverlay.nPort}", f"http://localhost:{objOverlay.nPort}"):
            self._SendJson(403, {"error": "허용되지 않은 요청이에요"})
            return
        if (self.headers.get("Content-Type") or "").split(";")[0].strip().lower() != "application/json":
            self._SendJson(415, {"error": "JSON 만 받아요"})
            return
        if not secrets.compare_digest(self.headers.get("X-Overlay-Token") or "", objOverlay.strToken):
            self._SendJson(403, {"error": "허용되지 않은 요청이에요"})
            return
        try:
            nLength = int(self.headers.get("Content-Length") or "0")
        except ValueError:
            nLength = -1
        if not (0 < nLength <= N_MAX_BODY_BYTES):
            self._SendJson(400, {"error": "요청이 너무 크거나 비어 있어요"})
            return
        try:
            strText = json.loads(self.rfile.read(nLength).decode("utf-8")).get("text", "")
        except (ValueError, UnicodeDecodeError, AttributeError):
            self._SendJson(400, {"error": "요청 모양이 맞지 않아요"})
            return
        if strPath == "/title":
            bOk, strMessage = objOverlay.RequestTitle(strText)
        elif strPath == "/pair":
            bOk, strMessage = objOverlay.RequestPair(strText, "pair")
        elif strPath == "/pairsearch":
            bOk, strMessage = objOverlay.RequestPair(strText, "search")
        elif strPath == "/noticeclose":
            bOk, strMessage = objOverlay.RequestPair(strText, "close")
        else:
            bOk, strMessage = objOverlay.RequestSend(strText)
        self._SendJson(200 if bOk else 400, {"ok": True} if bOk else {"error": strMessage})


class _Server(ThreadingHTTPServer):
    allow_reuse_address = False  # 윈도우에서는 켜 두면 이미 쓰는 포트에도 겹쳐 열려서, 끄고 열어요.
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass  # OBS 가 창을 닫거나 새로고침해서 연결이 끊기는 건 흔한 일이라 조용히 넘어가요.


class OverlayServer:
    def __init__(self):
        self.objLock = threading.Lock()
        self.dequeEvents: Deque[dict] = deque(maxlen=N_KEEP_EVENTS)
        self.nNextId = 1
        self.objHttpd: Optional[_Server] = None
        self.objThread: Optional[threading.Thread] = None
        self.nPort = 0
        self.strToken = secrets.token_urlsafe(16)   # 켤 때마다 새로 만들어요. (채팅 보내기 허가증)
        self.strAlertUrl = ""   # 치지직 스튜디오의 '알림 주소' (영상 후원 알림 화면). 비어 있으면 안 보여줘요.
        self.fnSend: Optional[Callable[[str], None]] = None  # 채팅 보내기를 처리하는 곳 (메인 창이 연결)
        self.fLastSendAt = 0.0
        self.fnSetTitle: Optional[Callable[[str], None]] = None  # 방송 제목 바꾸기를 처리하는 곳 (메인 창이 연결)
        self.fLastTitleAt = 0.0
        self.fnPair: Optional[Callable[[str], None]] = None         # 후보를 골라 짝 저장 (메인 창이 연결)
        self.fnPairSearch: Optional[Callable[[str], None]] = None   # 다른 이름으로 후보 검색 (메인 창이 연결)
        self.fnNoticeClose: Optional[Callable[[str], None]] = None  # 알림 닫기 (프로그램 쪽 알림도 같이 꺼요)
        self.fLastPairAt = 0.0
        self.dictStatus: Dict = {}   # 방송 상태 (메인 창이 새로고침할 때마다 갱신)
        self.nRaceId = 0             # 뽑기 경주 번호 (새 경주마다 올라가요)
        self.dictRace: Optional[dict] = None
        self.fRaceStartAt = 0.0
        self.nChampion = -1
        self.fSpinAt = 0.0

    @property
    def bIsRunning(self) -> bool:
        return self.objHttpd is not None

    def SetRace(self, dictRace: Optional[dict]) -> None:
        """새 경주를 올리거나(None 이면 화면 지우기)."""
        with self.objLock:
            self.nRaceId = max(self.nRaceId + 1, int(time.time()))
            self.dictRace = dictRace
            self.fRaceStartAt = time.monotonic()
            self.nChampion = -1
            self.fSpinAt = 0.0

    def StartSpin(self, nChampion: int) -> None:
        """룰렛 시작. 최종 우승 칸은 이때 처음 화면에 알려줘요."""
        with self.objLock:
            self.nChampion = nChampion
            self.fSpinAt = time.monotonic()

    def RaceUrl(self) -> str:
        return f"http://{STR_HOST}:{self.nPort}/race" if self.bIsRunning else ""

    def GetRace(self, strHave: str = "") -> dict:
        """화면이 이미 가진 번호면 번호만, 아니면 경주 전체. 중간에 새로고침해도 같은 경주를 이어서 보여줘요."""
        with self.objLock:
            dictOut: Dict = {"id": self.nRaceId}
            if strHave != str(self.nRaceId):
                dictOut.update({"race": self.dictRace, "elapsed": time.monotonic() - self.fRaceStartAt})
            if self.nChampion >= 0:
                dictOut["spin"] = {"champion": self.nChampion, "elapsed": time.monotonic() - self.fSpinAt}
            return dictOut

    def Url(self) -> str:
        """방송 화면용(OBS 브라우저 소스) 주소. 보기 전용이에요."""
        return f"http://{STR_HOST}:{self.nPort}/chat" if self.bIsRunning else ""

    def DockUrl(self) -> str:
        """OBS 독용 주소. 방송 상태 · 제목 입력칸 · 채팅 입력칸이 같이 나와요. (/chat?input=1 과 같아요)"""
        return f"http://{STR_HOST}:{self.nPort}/dock" if self.bIsRunning else ""

    def IsAllowedHost(self, strHostHeader: str) -> bool:
        return (strHostHeader or "").lower() in (f"{STR_HOST}:{self.nPort}", f"localhost:{self.nPort}")

    def Start(self, nPort: int = N_DEFAULT_PORT) -> Tuple[bool, str]:
        """켜요. 이미 켜져 있으면 그대로. 성공 여부와 메시지를 돌려줘요."""
        if self.bIsRunning:
            return True, self.Url()
        if not (1024 <= int(nPort) <= 65535):
            return False, f"포트 번호가 올바르지 않아요: {nPort} (1024~65535)"
        try:
            objHttpd = _Server((STR_HOST, int(nPort)), _Handler)
        except OSError as objError:
            return False, f"포트 {nPort} 를 열 수 없어요 (이미 다른 프로그램이 쓰는 중일 수 있어요): {objError}"
        objHttpd.objOverlay = self
        self.strToken = secrets.token_urlsafe(16)
        self.objHttpd = objHttpd
        self.nPort = int(nPort)
        self.objThread = threading.Thread(target=objHttpd.serve_forever, name="obs-overlay", daemon=True)
        self.objThread.start()
        return True, self.Url()

    def StartWithFallback(self, nPort: int = N_DEFAULT_PORT, nTries: int = 10) -> Tuple[bool, str]:
        """nPort 를 못 열면(다른 프로그램이 쓰는 중) 바로 다음 번호들을 차례로 시도해요. 열린 번호는 self.nPort."""
        if self.bIsRunning:
            return True, self.Url()
        strLastError = ""
        for nOffset in range(max(1, nTries)):
            nTry = int(nPort) + nOffset
            if nTry > 65535:
                break
            bOk, strMessage = self.Start(nTry)
            if bOk:
                return True, strMessage
            strLastError = strMessage
            if "올바르지 않아요" in strMessage:   # 번호 자체가 틀리면 다음 번호를 시도해도 소용없어요.
                break
        return False, strLastError

    def Stop(self) -> None:
        objHttpd, self.objHttpd = self.objHttpd, None
        if objHttpd is not None:
            objHttpd.shutdown()
            objHttpd.server_close()
        self.objThread = None

    def RequestSend(self, strText: str) -> Tuple[bool, str]:
        """OBS 독 입력칸에서 온 채팅. 길이 · 속도를 확인하고 연결된 곳(fnSend)으로 넘겨요."""
        if not isinstance(strText, str):
            return False, "글자만 보낼 수 있어요"
        strText = "".join(ch for ch in strText if ch.isprintable()).strip()
        if not strText:
            return False, "보낼 글자가 없어요"
        if len(strText) > N_MAX_SEND_CHARS:
            return False, f"{N_MAX_SEND_CHARS}자까지만 보낼 수 있어요"
        if self.fnSend is None:
            return False, "채팅 보내기가 준비되지 않았어요"
        with self.objLock:
            fNow = time.monotonic()
            if fNow - self.fLastSendAt < F_SEND_INTERVAL_SEC:
                return False, "너무 빨리 보내고 있어요. 잠깐 뒤에 다시 보내 주세요"
            self.fLastSendAt = fNow
        self.fnSend(strText)
        return True, ""

    def RequestTitle(self, strText: str) -> Tuple[bool, str]:
        """OBS 독의 제목 입력칸에서 온 요청. 길이 · 속도를 확인하고 연결된 곳(fnSetTitle)으로 넘겨요."""
        if not isinstance(strText, str):
            return False, "글자만 보낼 수 있어요"
        strText = "".join(ch for ch in strText if ch.isprintable()).strip()
        if not strText:
            return False, "제목이 비어 있어요"
        if len(strText) > N_MAX_TITLE_CHARS:
            return False, f"제목은 {N_MAX_TITLE_CHARS}자까지만 쓸 수 있어요"
        if self.fnSetTitle is None:
            return False, "제목 바꾸기가 준비되지 않았어요"
        with self.objLock:
            fNow = time.monotonic()
            if fNow - self.fLastTitleAt < F_TITLE_INTERVAL_SEC:
                return False, "너무 빨리 바꾸고 있어요. 잠깐 뒤에 다시 해 주세요"
            self.fLastTitleAt = fNow
        self.fnSetTitle(strText)
        return True, ""

    def RequestPair(self, strText: str, strKind: str) -> Tuple[bool, str]:
        """OBS 독의 '짝 지정' 요청. strKind: "pair"(후보 하나를 골라 저장) / "search"(다른 이름으로 후보 검색).
        길이 · 속도만 확인하고 메인 창으로 넘겨요. (실제로 저장해도 되는 값인지는 메인 창이 후보 목록과 대조해요)"""
        if not isinstance(strText, str):
            return False, "글자만 보낼 수 있어요"
        strText = "".join(ch for ch in strText if ch.isprintable()).strip()
        if not strText:
            return False, "비어 있어요"
        if len(strText) > N_MAX_PAIR_CHARS:
            return False, "너무 길어요"
        fnTarget = {"pair": self.fnPair, "search": self.fnPairSearch, "close": self.fnNoticeClose}.get(strKind)
        if fnTarget is None:
            return False, "준비되지 않았어요"
        with self.objLock:
            fNow = time.monotonic()
            if fNow - self.fLastPairAt < F_PAIR_INTERVAL_SEC:
                return False, "너무 빨라요. 잠깐 뒤에 다시 눌러 주세요"
            self.fLastPairAt = fNow
        fnTarget(strText)
        return True, ""

    def SetStatus(self, dictStatus: dict) -> None:
        """방송 상태를 새로 알려요. (live · viewers · title · category · channel · game · loggedIn · at)"""
        with self.objLock:
            self.dictStatus = dict(dictStatus)

    def GetStatus(self) -> Dict:
        with self.objLock:
            return dict(self.dictStatus)

    def Publish(self, dictEvent: dict) -> None:
        """새 채팅 · 후원을 OBS 화면으로 보낼 목록에 넣어요. (꺼져 있으면 아무것도 안 해요)"""
        if not self.bIsRunning:
            return
        with self.objLock:
            dictEvent = dict(dictEvent, id=self.nNextId)
            self.nNextId += 1
            self.dequeEvents.append(dictEvent)

    def EventsAfter(self, nAfter: int) -> Dict:
        """nAfter 보다 새 이벤트들. nAfter 가 -1 이면 지난 것은 건너뛰고 지금 번호만 알려줘요."""
        with self.objLock:
            nLast = self.nNextId - 1
            if nAfter < 0:
                return {"events": [], "last": nLast}
            if nAfter > nLast:  # 프로그램을 다시 켜서 번호가 처음부터 시작된 경우
                nAfter = 0
            listEvents: List[dict] = [dictItem for dictItem in self.dequeEvents if dictItem["id"] > nAfter]
        return {"events": listEvents[-N_MAX_POLL_EVENTS:], "last": nLast}
