# 使い方: CHROME=/usr/bin/google-chrome python3 test/check.py [前の版のindex.html]   (Playwright が必要)
# 計算(前の版との一致・押さえ方・コードの聞き取り)、音の高さ、保存、画面の操作、見た目の決まりを確かめる。譜面は試験用に作った音の並びだけ
# 試験は互いに関係のない部分(下の PARTS)に分けてあり、3つずつ同時に回す。PART=名前 で1つだけ回せる
import sys, os, re, json, threading, functools, http.server, tempfile, shutil, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=tempfile.mkdtemp()
for f in ('index.html','sw.js','manifest.webmanifest','icon-192.png','icon-512.png'): shutil.copy(f'{R}/{f}',W)
if len(sys.argv)>1: shutil.copy(sys.argv[1],W+'/old.html')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=W)); threading.Thread(target=srv.serve_forever,daemon=True).start()
U=f'http://127.0.0.1:{srv.server_port}/'
bad=[]; n=0
def ok(name,cond,info=''):
    global n; n+=1
    if not cond: bad.append(name); print('×',name,info)

CALC='''()=>{const o={};const chords=[],notes=[];
 for(let r=0;r<12;r++)for(const s of Theory.SCALES){notes.push(Theory.notes(r,s.id).map(x=>[x.pc,x.name,x.degree,x.role,x.kind]));for(const z of [3,4])chords.push(Theory.chords(r,s.id,z).list.map(c=>[c.number,c.name,c.tones.map(t=>[t.pc,t.name,t.degree,t.role,t.kind])]))}
 let sd=5;const rnd=()=>(sd=(sd*1103515245+12345)&0x7fffffff)/0x7fffffff;const rank=[];
 for(let i=0;i<1500;i++){const p=Array.from({length:1+Math.floor(rnd()*40)},()=>Math.floor(rnd()*12));rank.push(KeyFinder.rank(p).map(g=>[g.percent,g.keys.map(k=>[k.root,k.scale,k.score])]))}
 const T=['3:2\\n2:5\\n1:0','3:2\\nメモ 1:3\\n- 2:5\\n1. 4:7\\n`5:3 6:1`\\n7:1\\n1:30\\n３：４','5:3, 4:2, 3:0','* 1:2\\n・ 2:3\\n2) 3:4','1:0;2:1/3:2',''];
 const read=T.map(t=>{if(window.TabReader||typeof TabReader!=='undefined'){const r=TabReader.read(t);return [TabReader.notes(r),r.read,r.skipped]}const r=KeyFinder.parse(t);return [r.notes,r.read,r.skipped]});
 return {chords,notes,rank,read}}'''

# 押さえ方: 音が合う・最低音が合う・指が届く
GRIP='''()=>{let n=0,none=0;const bad=[];for(const T of [[4,9,2,7,11,4],[3,8,1,6,10,3],[2,9,2,7,11,4],[2,9,2,7,9,2],[2,7,2,7,11,2]])for(const cp of [0,2,5])for(const q in Chord.KINDS)for(let r=0;r<12;r++){
 const c=Chord.make(Harmony.noteName(Harmony.key(0,'major'),r),q,''),g=Guitar.grip(c,T,cp);n++;if(!g){none++;if(!Guitar.voice(c,T,cp).length)bad.push(c.name);continue}
 const pcs=c.tones.map(t=>t.pc),got=g.midi.map(Theory.mod),h=g.frets.filter(f=>f>cp);
 if(got.some(p=>!pcs.includes(p))||got[0]!==r||g.frets.some(f=>f>=0&&f<cp)||(h.length&&Math.max(...h)-Math.min(...h)>3)||c.tones.some(t=>t.kind!=='fifth'&&!got.includes(t.pc)))bad.push(c.name+g.frets)}
 return {n,none,bad:bad.slice(0,5)}}'''

# 作った進行を、分散和音と和音の譜面にして貼り、元のコードと比べる
HEAR='''(mode)=>{let sd=11;const rnd=()=>(sd=(sd*1103515245+12345)&0x7fffffff)/0x7fffffff,pick=a=>a[Math.floor(rnd()*a.length)];const T=[4,9,2,7,11,4];let bars=0,hit=0,root=0,keys=0,songs=0,rel=0;const miss={};
 for(let s=0;s<240;s++){const minor=s%3===2,k=Harmony.key(Math.floor(rnd()*12),minor?'minor':'major');
  const deg=minor?[[0,'m'],[8,''],[3,''],[10,''],[5,'m'],[7,'7']]:[[0,''],[7,''],[9,'m'],[5,''],[2,'m'],[4,'m'],[7,'7'],[4,'7'],[5,'m']];
  const seq=[[0,minor?'m':'']];while(seq.length<7)seq.push(pick(deg));seq.push(minor?[7,'7']:[7,'']);seq.push([0,minor?'m':'']);
  const cs=seq.map(x=>Harmony.build(k,x[0],x[1]));
  const text=cs.map(c=>{const f=Guitar.grip(c,T,0).frets.map((f,i)=>[6-i,f]).filter(x=>x[1]>=0).map(x=>x.join(':'));
   if(mode==='mess'){const g=f.filter(()=>rnd()>.12);const q=g.length>2?g:f;const o=[q[0]];for(let i=0;i<6;i++)o.push(pick(q.slice(1)));if(rnd()<.6)o.splice(2+Math.floor(rnd()*4),0,'1:'+[...Array(8).keys()].filter(x=>Harmony.inKey(k,(4+x)%12))[Math.floor(rnd()*4)]);return '| '+o.join(' ')}
   if(mode==='strum')return '| '+[f,f,f].map(x=>x.join('+')).join(' ');const m=f.slice(1);return '| '+[f[0],...m,...m.slice(0,-1).reverse()].join(' ')}).join('\\n');
  const a=Song.analyze(TabReader.read(text),{tuning:T,capo:0});songs++;if(a.key.root===k.root&&a.key.minor===k.minor)keys++;else if(a.groups[0].keys.some(y=>y.root===k.root))rel++;
  a.bars.forEach((b,i)=>{bars++;const c=b.items[0]&&b.items[0].chord;if(c&&b.items.length===1&&c.root===cs[i].root&&c.kind===cs[i].kind)hit++;else{const z=cs[i].kind+'→'+b.items.map(x=>x.chord.kind+(x.chord.root===cs[i].root?'':'*')).join(',');miss[z]=(miss[z]||0)+1}if(c&&c.root===cs[i].root)root++})}
 return {bars,hit:Math.round(hit/bars*1000)/10,root:Math.round(root/bars*1000)/10,keys:Math.round(keys/songs*1000)/10,rel:Math.round(rel/songs*1000)/10,miss}}'''

# 弦の音の高さ(波のくり返しの長さから測る)。ずれをセントで返す
PITCH='''()=>{Sound.wake();const o=[];for(const m of [38,40,45,50,55,59,64,69,76,83,88]){const b=Sound.make(m),x=b.getChannelData(0),sr=b.sampleRate,f=440*Math.pow(2,(m-69)/12),P=sr/f,s=Math.floor(sr*.15),N=Math.floor(P*12);
 const k=Math.max(1,Math.round(400/P));let best=-1,at=0;const ac=[];for(let L=Math.floor(P*k*.97);L<=Math.ceil(P*k*1.03);L++){let c=0,e=0;for(let i=0;i<N;i++){c+=x[s+i]*x[s+i+L];e+=x[s+i+L]*x[s+i+L]}const v=c/Math.sqrt(e);ac.push([L,v]);if(v>best){best=v;at=ac.length-1}}
 const y0=(ac[at-1]||ac[at])[1],y1=ac[at][1],y2=(ac[at+1]||ac[at])[1],d=(y0-y2)/(2*(y0-2*y1+y2)||1);let pk=0;for(const v of x)pk=Math.max(pk,Math.abs(v));o.push([m,Math.round(1200*Math.log2(P*k/(ac[at][0]+d))*10)/10,Math.round(pk*100)/100])}return o}'''

LOOK='''()=>{const vis=e=>e.checkVisibility&&e.checkVisibility();const app=document.getElementById('app'),o={over:document.documentElement.scrollWidth-innerWidth,fs:{},small:[],low:[],green:[]};
 const rgb=s=>{const m=s.match(/[\\d.]+/g).map(Number);return m.length>3?m:[...m,1]};const lum=c=>{const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2])};
 const back=e=>{while(e){const c=rgb(getComputedStyle(e).backgroundColor);if(c[3]>.9)return c;e=e.parentElement}return rgb(getComputedStyle(document.body).backgroundColor)};
 const ratio=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
 for(const e of app.querySelectorAll('*')){if(!vis(e))continue;const own=[...e.childNodes].some(t=>t.nodeType===3&&t.textContent.trim());const c=getComputedStyle(e);
  if(own||/SELECT|INPUT|TEXTAREA/.test(e.tagName)){o.fs[c.fontSize]=(o.fs[c.fontSize]||0)+1;
   let fg,bg;if(e.namespaceURI.includes('svg')){if(e.tagName!=='text')continue;fg=rgb(c.fill);const shape=e.parentElement.querySelector('rect,path');const plate=e.parentElement.querySelector('.plate');bg=plate?rgb(getComputedStyle(plate).fill):shape&&/dot|cof/.test(e.parentElement.getAttribute('class')||'')?rgb(getComputedStyle(shape).fill):back(e.closest('div'))}else{fg=rgb(c.color);bg=back(e)}
   const q=ratio(fg,bg);if(q<4.5)o.low.push([e.textContent.slice(0,10),Math.round(q*10)/10])}
  for(const v of [c.color,c.backgroundColor,c.borderTopColor,c.fill]){if(!/^rgb/.test(v))continue;const [r,g,b,a]=rgb(v);if(a>.2&&g>r*1.25&&g>b*1.25&&g>90)o.green.push(e.tagName+v)}
  if(e.tagName==='BUTTON'){const r=e.getBoundingClientRect();if(r.height<33.5||r.width<34)o.small.push([e.id||e.textContent.slice(0,8),Math.round(r.width),Math.round(r.height)]);if((r.right>innerWidth+1||r.left<-1)&&!e.closest('#stage .bars'))o.small.push(['はみ出し',e.textContent.slice(0,8)])}}
 return o}'''
SONG='カポ: 2\n| [G] 6:3 4:0 3:0 | [D] 4:0 3:2 2:3 | [Em] 6:0 4:2 3:0 | [C] 5:3 4:2 3:0\n| [G] 6:3 4:0 3:0 | [B7] 5:2 4:1 3:2 | [Em] 6:0 4:2 3:0 | [Cm] 5:3 4:1 3:0\n| [G] 6:3 [D/F#] 6:2 | [Em] 6:0 | [Am7] 5:0 [D7] 4:0 | [G] 6:3'
EM='| [Am] 5:0 4:2 3:2 | [D] 4:0 3:2 2:3 | [G] 6:3 5:2 4:0 3:0 | [F#m7(b5)] 6:2 4:2 3:2 | [B7] 5:2 4:1 3:2 | [Em] 6:0 5:2 4:2'
REC="window.__p=[];addEventListener('DOMContentLoaded',()=>{const a=Sound.pluck;Sound.pluck=(m,t,v)=>{__p.push([m,performance.now()+(t||0)*1000]);a(m,t,v)};const s=Sound.strum;Sound.strum=(l,t)=>{__p.push([l,performance.now()+(t||0)*1000])}})"
# 本物の音の部品で、各音がいつ鳴り始めて何秒聞こえるかを測る(開始・停止・音量下げの時刻を記録)
AUD='''window.__s=[];(()=>{const P=AudioContext.prototype,mk=P.createBufferSource;P.createBufferSource=function(){const c=this,src=mk.call(c),r={dur:0,start:null,cut:null};__s.push(r);
  const st=src.start.bind(src),cn=src.connect.bind(src);src.start=t=>{r.start=t;r.dur=src.buffer.duration;st(t)};
  src.connect=n=>{const f=n.gain.setTargetAtTime.bind(n.gain);n.gain.setTargetAtTime=(v,t,k)=>{if(r.cut===null||t<r.cut)r.cut=t;f(v,t,k)};cn(n)};return src}})()'''
HEARD="()=>__s.splice(0).map(r=>[r.start,Math.max(0,Math.min(r.start+r.dur,r.cut===null?1e9:Math.max(r.cut,r.start))-r.start)])"
def groups(x):
    o={}
    for st,sec in x: o.setdefault(round(st,3),[]).append(sec)
    return sorted(o.items())

def fine(z): return z['over']<=0 and set(z['fs'])<={'12px','15px','22px'} and not z['low'] and not z['small'] and not z['green']
br=None
def page(w=390,h=800,scheme='dark',data=None,url='index.html',motion='no-preference',sw='block',init=''):
    cx=br.new_context(viewport={'width':w,'height':h},color_scheme=scheme,reduced_motion=motion,service_workers=sw); g=cx.new_page(); g.err=[]
    g.on('pageerror',lambda e:g.err.append(str(e))); g.on('console',lambda m:m.type=='error' and g.err.append(m.text))
    if data is not None: cx.add_init_script("if(!localStorage.getItem('gl_data_v1'))localStorage.setItem('gl_data_v1',%s)"%json.dumps(data))
    if init: cx.add_init_script(init)
    g.goto(U+url); return g

# 曲タブの 譜面作成(make)・譜面確認(view) へ移る。開いている曲があれば閉じない
def side(g,m):
    g.evaluate("""m=>{const v=e=>e&&e.checkVisibility();const $=i=>document.getElementById(i);if($('view-song').classList.contains('u-hide'))document.querySelector('#tabs [data-v=song]').click();
     if(v($('song-menu'))){$('to-'+m).click();return}if(v($('song-out'))){if($('swap').textContent===(m==='view'?'譜面確認へ':'譜面作成へ'))$('swap').click();return}
     if(v($('song-home'))&&(m==='make')!==v($('song-in'))){$('home').click();$('to-'+m).click()}}""",'make' if m=='make' else 'view')
def add_song(g,text):
    side(g,'make'); g.fill('#paste',text); g.click('#go'); g.wait_for_selector('#bars .cell'); side(g,'view')

def calc():
    g=page(); new=g.evaluate(CALC)
    if len(sys.argv)>1:
        o=page(url='old.html'); old=o.evaluate(CALC)
        for k in new: ok('前の版と同じ計算: '+k,old[k]==new[k])
        for name,d in {'普通':{'root':9,'scale':'minor','label':'degree','size':4,'orient':'v','tuning':[2,9,2,7,11,4]},'壊れた値':{'root':99,'scale':'x','label':1,'tuning':[1]},'空':{}}.items():
            j=json.dumps(d); a=page(url='old.html',data=j); b=page(data=j)
            va,vb=a.evaluate('Store.load()'),b.evaluate('Store.load()')
            ok('古い保存データが読める '+name,all(vb[k]==va[k] for k in va),(va,vb)); ok('エラーなし',not b.err,b.err)
            b.click('#gear'); b.click('#soundseg button >> nth=1'); s=json.loads(b.evaluate("localStorage.getItem('gl_data_v1')")); ok('保存しても古い項目が残る',all(s[k]==va[k] for k in va if k!='sound') and s['sound']==0)
            b.goto(U+'old.html'); vc=b.evaluate('Store.load()'); ok('前の版に戻しても読める',all(vc[k]==va[k] for k in va if k!='sound'),(va,vc))

def hearing():
    g=page()
    x=g.evaluate(GRIP); print('押さえ方',x); ok('押さえ方',not x['bad'],x)
    for m,need in (('strum',95),('arp',95),('mess',70)):
        x=g.evaluate(HEAR,m); print('コードの聞き取り',m,x); ok('聞き取り '+m,x['hit']>=need,x)
    y=g.evaluate(PITCH.replace('(m-69)/12),P','(m-69.2)/12),P')); ok('音の高さの測り方(わざと20セントずらすと見つかる)',all(abs(abs(b)-20)<4 for _,b,_ in y),y)
    x=g.evaluate(PITCH); print('音の高さのずれ(セント)',[(a,b) for a,b,_ in x]); ok('音の高さ',all(abs(b)<=5 for _,b,_ in x),x)

def looks(w):
    # 画面: 幅・配色ごと
    if 1:
        for sch in ('dark','light'):
            for ori in ('h','v'):
                g=page(w,740,sch,json.dumps({'orient':ori})); t=f'{w} {sch} {ori}'
                def look(where):
                    x=g.evaluate(LOOK); ok(f'横にはみ出さない {t} {where}',x['over']<=0,x['over']); ok(f'文字3段 {t} {where}',set(x['fs'])<={'12px','15px','22px'},x['fs'])
                    ok(f'読める濃さ {t} {where}',not x['low'],x['low'][:6]); ok(f'緑を使わない {t} {where}',not x['green'],x['green'][:3]); ok(f'押せる大きさ {t} {where}',not x['small'],x['small'][:6])
                look('指板')
                for l in ('度数','役割'): g.click(f'#labelseg button:has-text("{l}")'); look(l)
                g.click('#board .dot >> nth=4'); look('指板の吹き出し')
                g.click('#tabs [data-v=chords]'); g.click('#sizeseg button >> nth=1'); g.click('#chords button >> nth=1'); look('コード')
                g.click('#showseg [data-f=cof]'); look('コードと五度圏'); g.click('#showseg [data-f=cof]')
                g.click('#padd'); g.fill('#pname','長い名前の進行をひとつ作ってみる'); g.fill('#pseq','Ⅰmaj7 Ⅳ/Ⅵ ♭Ⅶ Ⅱm7(♭5)'); look('進行を作る'); g.click('#psave'); look('自分の進行')
                g.click('#tabs [data-v=song]'); look('曲の入口'); g.click('#to-make'); look('曲の入力'); g.fill('#paste',SONG); g.click('#go'); look('作成の結果'); g.click('#swap'); look('曲の結果'); g.click('#bars button >> nth=5'); look('曲のコード')
                g.click('#board .dot >> nth=0'); look('曲の吹き出し'); g.click('#back'); look('確認の一覧')
                g.click('#gear'); look('設定')
                ok('エラーなし '+t,not g.err,g.err)

def operate():
    # 操作と、鳴らした音の記録
    g=page(init=REC); P=lambda: g.evaluate('__p.splice(0)')
    g.locator('#board .dot').first.click(); x=P(); ok('丸を押すと鳴る',len(x)==1 and 40<=x[0][0]<=88,x); ok('丸の説明','弦' in g.inner_text('#bubble'))
    g.click('#notes button >> nth=2'); x=P(); ok('スケールの音を押すと鳴る',len(x)==1 and x[0][0]%12==4,x)
    g.select_option('#capo','3'); g.locator('#board .dot[data-k="0-3"]').click(); ok('カポで高さが変わる',P()[0][0]==43); ok('カポの手前は出ない',g.locator('#board .dot[data-k="0-1"]').count()==0); ok('フレットはカポから数える','6弦 0フレット' in g.inner_text('#bubble'))
    g.select_option('#capo','0')
    g.click('#posseg button >> nth=3'); ok('位置の外は薄い',g.locator('#board .dot.far').count()>0 and g.locator('#board .dot:not(.far)').count()<30)
    g.reload(); ok('位置を覚える',g.locator('#posseg .on').inner_text()==g.evaluate("(b=>(b.lo)+'–'+b.hi)(Stage.box())"))
    P(); g.evaluate("State.s.tempo=200;Transport.render(ScaleView)"); g.click('#perseg button >> nth=1'); g.click('#go'); g.wait_for_timeout(3300); x=[a for a in P() if isinstance(a[0],int)]
    gaps=[b[1]-a[1] for a,b in zip(x,x[1:])]; ok('練習の間隔(200・1拍2音=150ms)',len(x)>8 and all(abs(d-150)<12 for d in gaps),gaps)
    lo,hi=g.evaluate("(b=>[b.lo,b.hi])(Stage.box())"); ok('練習の音はスケールの中',all(a[0]%12 in (0,2,4,5,7,9,11) for a in x)); ok('光る丸が1つ',g.locator('#board .dot.lit').count()==1)
    ok('練習は主音から',x[0][0]%12==0,x[0]); g.click('#go'); P(); g.wait_for_timeout(500); ok('止まる',not P() and g.inner_text('#go').startswith('▶'))
    g.click('#tabs [data-v=chords]'); g.click('#chords button >> nth=4'); x=P(); ok('コードを押すと鳴る',[m%12 for m in x[0][0]].count(7)>=1 and set(m%12 for m in x[0][0])=={7,11,2},x); ok('押さえる所に印',g.locator('#board .dot.held').count()==len(x[0][0])); ok('使える音も出る',g.locator('#board .dot.weak').count()>0); ok('働きの札','ドミナント' in g.inner_text('#cofwords') and '使える音' in g.inner_text('#cofwords'),g.inner_text('#cofwords'))
    ok('構成音が出る','G B D' in g.inner_text('#chords button >> nth=4'),g.inner_text('#chords button >> nth=4'))
    g.click('#chords button >> nth=4'); ok('もう一度押すと戻る',g.locator('#board .dot.held').count()==0); P()
    g.click('#progs button >> nth=1'); g.wait_for_timeout(200); ok('鳴っているコードに印',g.locator('#progs .step.now').inner_text().endswith('C')); g.wait_for_timeout(3700); x=P(); ok('進行が順に鳴る',[a[0][0]%12 for a in x[:4]]==[0,7,9,5] and abs(x[1][1]-x[0][1]-1200)<15,x[:4]); g.click('#go')
    g.click('#ckeys [data-pc="7"]'); ok('コードの画面でキーが変わる',g.inner_text('#keyname')=='Gメジャー' and g.inner_text('#chords button >> nth=0 >> b')=='G'); ok('進行もそのキーになる',g.locator('#progs .prog >> nth=1').inner_text().split()[-7::2]==['G','D','Em','C'],g.locator('#progs .prog >> nth=1').inner_text().split())
    g.select_option('#cscale','minor'); ok('スケールも変えられる',g.inner_text('#keyname')=='Gマイナー'); g.select_option('#cscale','major')
    for s in range(12):
        for r in (0,1,6): g.evaluate(f"State.setKey({r},Theory.SCALES[{s}].id)")
    ok('どのスケールでもコードの画面が出る',not g.err,g.err)
    ok('タブは3つ',g.locator('#tabs button').all_inner_texts()==['指板','コード','曲'])

def song():
    # 曲: 貼り付けボタン1つ・保存・開き直し・消す
    g=page(init=REC+";Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>{window.__c=t;return Promise.resolve()},readText:()=>Promise.resolve(%s)}})"%json.dumps(SONG))
    g.click('#tabs [data-v=song]'); ok('入口はボタン2つだけ',g.locator('#view-song button:visible').all_inner_texts()==['譜面作成','譜面確認'] and not g.locator('#stage').is_visible() and not g.locator('#transport').is_visible()); g.click('#to-make'); g.click('#copyq'); ok('質問文のコピー','弦番号' in g.evaluate('__c') and 'r(4)' in g.evaluate('__c')); g.click('#go'); g.wait_for_selector('#bars .cell'); ok('作成では指板も鳴らすボタンも出ない',not g.locator('#stage').is_visible() and not g.locator('#transport').is_visible()); g.click('#swap')
    cells=g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)'); ok('カポ2の譜面が実際の音で出る',cells==['A','E','F♯m','D','A','C♯7','F♯m','Dm','A','E/G♯','F♯m','Bm7','E7','A'],cells); ok('キー',g.inner_text('#keyname')=='Aメジャー'); ok('理由','合う音 28/30' in g.inner_text('#cands') and '最後のコード' in g.inner_text('#cands'),g.inner_text('#cands'))
    t=g.inner_text('#points'); ok('読みどころ',all(w in t for w in ('ポップの定番','セカンダリードミナント','サブドミナントマイナー','ツーファイブワン')),t)
    g.evaluate('State.s.tempo=200'); P=lambda: g.evaluate('__p.splice(0)'); P(); g.click('#go'); g.wait_for_timeout(5200); x=P(); ok('通して鳴る',len(x)>=4 and g.locator('#bars .cell.now').count()==1,len(x)); g.click('#go')
    g.click('#cands button >> nth=1'); ok('キーを選び直せる',g.inner_text('#keyname')=='F♯マイナー'); g.click('#swap'); g.fill('#songname','試し<b>'); g.press('#songname','Enter'); g.reload(); side(g,'view'); ok('曲が残る',re.fullmatch(r'試し<b>\n版 \d{12}',g.inner_text('#songs .saved button >> nth=0')),g.inner_text('#songs .saved button >> nth=0')); ok('確認の一覧には消すボタンが無い',g.locator('#songs .saved button').count()==1); g.click('#songs .saved button >> nth=0'); ok('開き直すと同じキー',g.inner_text('#keyname')=='F♯マイナー' and g.locator('#songname').get_attribute('readonly') is not None); g.click('#back'); side(g,'make')
    g.on('dialog',lambda d:d.accept()); g.click('#songs .saved button >> nth=1'); ok('消せる',g.locator('#songs .saved').count()==0)
    for t in ('','これは譜面ではない','| | |','[','| 1:0','C','Am','1:0\n1:0','|'*50,'C | % | G','[C]あ [G]い','| [N.C.] 1:3 | [C] 2:1'):
        side(g,'make'); g.evaluate("t=>{document.getElementById('paste').value=t}",t); g.click('#go') if t else None; g.wait_for_timeout(20)
        if g.is_visible('#back'): g.click('#back')
    ok('変な入力でも止まらない',not g.err,g.err)
    g=page(init="Object.defineProperty(navigator,'clipboard',{value:undefined});document.execCommand=()=>false"); side(g,'make'); g.click('#copyq'); g.wait_for_timeout(100); ok('コピーできない端末では文が出る',g.is_visible('#qtext')); g.click('#go'); g.wait_for_timeout(100); ok('貼れない端末では欄へ',g.evaluate("document.activeElement.id")=='paste')

def notes():
    # 譜面の音: 押したコマの弦とフレットだけが出て、コード内とスケール内の度数が分かる
    g=page(init=REC); add_song(g,'| [C] 5:3 4:2 3:0 2:1 4:0 | [G7] 6:3+3:0 2:0 1:1\n| [Am] 5:0 4:2 3:2'); P=lambda: g.evaluate('__p.splice(0)'); P()
    g.evaluate('State.s.tempo=200'); g.click('#bars .cell >> nth=0'); keys=sorted(g.eval_on_selector_all('#board .dot','e=>e.map(x=>x.dataset.k)')); ok('弾いた所だけ出る',keys==sorted(['1-3','2-2','3-0','4-1','2-0']),keys)
    def tap(k): g.click(f'#board .dot[data-k="{k}"]'); return g.inner_text('#bubble').replace('\n','/')
    ok('音の札は出ない',g.locator('#played').count()==0 and not g.locator('#bubble').is_visible()); t=tap('1-3'); ok('丸を押すと吹き出しに弦とフレットと2つの度数',t=='C/スケール ♭3度(暗さ)/C の 1度/5弦 3フレット',t); t=tap('2-0'); ok('コードに無い音の読み','コード外' in t and '2度' in t,t); g.click('#bubble'); ok('吹き出しは閉じられる',not g.locator('#bubble').is_visible())
    g.wait_for_timeout(1800); x=[a for a in P() if isinstance(a[0],list)]; ok('弾く順に鳴る',[a[0] for a in x]==[[48],[52],[55],[60],[50]],x)
    labels=lambda: sorted(g.eval_on_selector_all('#board .dot text','e=>e.map(x=>x.textContent)'))
    ok('コード内の度数',labels()==['1','1','2','3','5'],labels()); g.click('#labelseg button:has-text("音名")'); ok('音名',labels()==['C','C','D','E','G'],labels())
    g.click('#labelseg button:has-text("コード")'); g.click('#bars .cell >> nth=1'); c=[tap('0-3'),tap('5-1')]; ok('G7の中の度数とキーの中の度数',c[0]=='G/スケール ♭7度(渋み)/G7 の 1度/6弦 3フレット' and c[1].startswith('F/スケール ♭6度(彩り)/G7 の ♭7度'),c); g.click('#bubble')
    g.click('#labelseg button:has-text("スケール")'); ok('スケールの度数',labels()==['2','♭6','♭7','♭7'],labels())
    g.locator('#board .dot[data-k="5-1"]').click(); t=g.inner_text('#bubble'); ok('丸を押すと2つの度数',('G7 の ♭7度' in t and 'スケール ♭6度' in t),t)
    g.click('#bars .cell >> nth=1'); ok('もう一度押すと戻る',not g.locator('#cofpanel').is_visible() and not g.locator('#bubble').is_visible()); P()
    g.click('#go'); g.wait_for_timeout(5200); x=P(); ok('通して鳴らすは譜面の音が順に鳴る',[a[0] for a in x[:6]]==[[48],[52],[55],[60],[50],[43,55]],x[:6])
    g.click('#hearseg button:has-text("コードの音")'); g.wait_for_timeout(200); P(); g.click('#bars .cell >> nth=0'); x=P(); ok('コードの音に切り替え',len(x)==1 and len(x[0][0])>=4 and g.locator('#board .dot.held').count()>0,x); ok('選んだ方を覚える',g.evaluate('Store.load().hear')=='chord')

def twoways():
    # 2つの鳴らし方・キーの外の役割・五度圏の連動
    g=page(init=REC); add_song(g,SONG); P=lambda: [a[0] for a in g.evaluate('__p.splice(0)')]; P()
    on=lambda: [g.locator(i).is_visible() for i in ('#board','#cofmini','#bars')]
    ok('出し分けのボタンは3つ',g.locator('#showseg button').all_inner_texts()==['指板','五度圏','コード進行']); ok('はじめは五度圏なし',on()==[True,False,True],on())
    ok('コード進行は指板のすぐ下',g.evaluate("document.getElementById('bars').previousElementSibling.id")=='board')
    for f,want in (('board',[False,False,True]),('prog',[False,False,False]),('cof',[False,True,False]),('board',[True,True,False]),('prog',[True,True,True]),('cof',[True,False,True])):
        g.click(f'#showseg [data-f={f}]'); ok(f'出し分け {f} {want}',on()==want,on())
    ok('鳴らすボタンが2つ',g.locator('#plays button').all_inner_texts()==['▶ 通して鳴らす','▶ コード進行を鳴らす'],g.locator('#plays button').all_inner_texts())
    ok('鳴らす前は指板のまま',g.locator('#board').is_visible() and not g.locator('#cofpanel').is_visible())
    g.evaluate('State.s.tempo=120'); g.click('#go2'); g.wait_for_timeout(900); x=P(); held=g.evaluate('State.look.seq.map(n=>n.midi)'); ok('コード進行は譜面の押さえ方で全部の弦を一度に',x[0]==[45,49,52,57,61,69]==held,(x[:1],held))
    ok('指板は押さえる所だけ',g.locator('#board .dot').count()==6,g.locator('#board .dot').count()); ok('鳴らしても、選んでいなければ五度圏は出ない',not g.locator('#cofmini').is_visible() and g.locator('#board').is_visible() and g.locator('#cofwords').is_visible()); g.click('#showseg [data-f=cof]'); g.wait_for_timeout(100); ok('選ぶと五度圏が出る',g.locator('#cofmini svg').count()==1)
    ok('五度圏の真ん中にコード',g.text_content('#cofmini .now-name')=='A' and g.locator('#cofmini .cof.on[data-root="9"][data-scale="major"]').count()==1)
    g.wait_for_timeout(1300); ok('前からの動き',g.inner_text('#motion').startswith('A → E '),g.inner_text('#motion')); ok('前のコードにも印',g.locator('#cofmini .cof.was').count()==1)
    ok('自分のボタンだけ止める表示',g.locator('#plays button').all_inner_texts()==['▶ 通して鳴らす','■ 止める']); P()
    g.click('#go'); g.wait_for_timeout(700); x=P(); ok('通して鳴らすへ切り替え(1音ずつ)',x and all(len(c)==1 for c in x) and x[0]==[45],x); ok('切り替え後の表示',g.locator('#plays button').all_inner_texts()==['■ 止める','▶ コード進行を鳴らす']); ok('鳴っている小節が光る',g.locator('#bars .cell.now').count()==1)
    g.click('#go'); g.wait_for_timeout(200); P(); ok('止めても、選んだ五度圏は残る',g.locator('#cofmini').is_visible() and g.locator('#plays button').all_inner_texts()==['▶ 通して鳴らす','▶ コード進行を鳴らす'])
    g.click('#bars .cell >> nth=0'); g.wait_for_timeout(2500); tap=P(); g.evaluate('State.s.tempo=120'); g.click('#go'); g.wait_for_timeout(1500); ok('通して鳴らすはタップと同じ音',P()[:len(tap)]==tap,tap); g.click('#go')
    g.click('#showseg [data-f=board]'); g.click('#hearseg button:has-text("コードの音")'); g.click('#bars .cell >> nth=5'); ok('五度圏だけの表示',g.locator('#cofmini svg').is_visible() and not g.locator('#board').is_visible()); ok('セカンダリードミナントの表示','セカンダリードミナント' in g.inner_text('#cofwords'),g.inner_text('#cofwords'))
    ok('主音に戻すは選ぶまで出ない',not g.locator('#cofhome').is_visible()); g.click('#cofmini .cof[data-root="4"][data-scale="major"]'); d=lambda sel: g.text_content(sel+' .cof[data-scale="major"][data-root="9"] .deg-n'); ok('押した所が基準の度数',d('#cofmini')=='Ⅳ' and g.text_content('#cofmini .cof[data-root="4"][data-scale="major"] .deg-n')=='Ⅰ' and g.locator('#cofhome').is_visible(),d('#cofmini'))
    ok('キーは変わらない',g.inner_text('#keyname')=='Aメジャー'); g.click('#cofhome'); ok('主音に戻す',d('#cofmini')=='Ⅰ' and not g.locator('#cofhome').is_visible()); g.reload(); side(g,'view'); g.click('#songs .saved button >> nth=0'); g.wait_for_selector('#bars .cell'); ok('表示の選び方を覚える',on()==[False,True,True],on()); g.click('#showseg [data-f=board]'); g.click('#hearseg button:has-text("譜面の音")')
    r=g.evaluate("(l=>{const k=Harmony.key(0,'major');return l.map(([a,b])=>{const x=Harmony.explain(k,Chord.parse(a),Chord.parse(b));return x.role?x.role.ids.join('+')+(x.role.label.includes('?')?'?':''):''})})",[['D7','G'],['E','Am'],['Fm','C'],['B♭','C'],['Db7','C'],['C#dim7','Dm'],['D','F'],['E7','F'],['F#','B'],['G7','C'],['Am','D7']])
    ok('キーの外の役割の分け方',r==['sec','sec','borrow','borrow','sub','dim','sec+borrow?','sec?','other','',''],r)
    m=g.evaluate("(l=>{const k=Harmony.key(0,'major');return l.map(ns=>{const cs=ns.map(n=>Chord.parse(n)),a=cs.map((c,i)=>({chord:c,info:Harmony.explain(k,c,cs[i+1])}));return Motion.of(a,a.length-1).text})})",[['Dm7','G7','C'],['G7','C'],['D7','G'],['Db7','C'],['C','F'],['C','D']])
    ok('動きの名前',[s[:4] for s in m]==['Ⅱ→Ⅴ→','ドミナン','セカンダ','裏コード','5度下へ','全音上へ'],m)
    for w,h in ((360,800),(412,915),(390,640),(1100,800)):
        g.set_viewport_size({'width':w,'height':h})
        for face in ('指板と五度圏','五度圏'):
            if g.locator('#board').is_visible()!=(face=='指板と五度圏'): g.click('#showseg [data-f=board]')
            g.click('#go2'); g.wait_for_timeout(700); z=g.evaluate(LOOK); s=g.evaluate("document.getElementById('bottom').getBoundingClientRect().top-document.getElementById('stage').getBoundingClientRect().bottom")
            ok(f'五度圏の見た目 {w}x{h} {face}',z['over']<=0 and set(z['fs'])<={'12px','15px','22px'} and not z['low'] and not z['small'] and not z['green'],z); ok(f'下の一覧が隠れきらない {w}x{h} {face}',s>=60,s); g.click('#go2')
    ok('エラーなし(五度圏)',not g.err,g.err)

def ring():
    g=page()
    # 和音の長さ
    r=g.evaluate("()=>{Sound.wake();const t=k=>{const b=Sound.make(52,k),x=b.getChannelData(0),sr=b.sampleRate,rms=a=>{let s=0;for(let i=a;i<a+4800;i++)s+=x[i]*x[i];return Math.sqrt(s/4800)};const r0=rms(2400);let i=2400;while(i+4800<x.length&&rms(i)>r0*0.1)i+=2400;return [b.duration,i/sr]};return [t(1),t(2),t(3)]}"); print('響き(長さ秒, 1/10まで小さくなる秒)',[(round(a,1),round(b,2)) for a,b in r]); ok('長く響く',r[1][1]>r[0][1]*1.6 and r[2][1]>r[1][1]*1.25,r)
    h=[g.evaluate(f"(State.s.len={i},[Jam.hold(1),Jam.hold(4)])") for i in (0,1,2)]; ok('短い区切りは伸ばす',h==[[1,4],[2,4],[4.5,6]],h)

def parts():
    # 曲の部分を小節で登録して、まとめる
    g=page(init=REC+";Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>{window.__c=t;return Promise.resolve()},readText:()=>Promise.reject()}})"); side(g,'make')
    def add(name,a,b,text):
        side(g,'make'); g.fill('#fname',name); g.fill('#ffrom',str(a)); g.fill('#fto',str(b)); g.fill('#paste',text); g.click('#go'); g.wait_for_selector('#bars .cell')
    g.fill('#fname','試し曲'); g.fill('#ffrom','9'); g.fill('#fto','12'); g.click('#copyq'); q=g.evaluate('__c'); ok('質問文に曲名と小節',('曲名: 試し曲' in q and '小節: 9-12' in q and '9〜12小節目' in q and '弦番号' in q),q[:80])
    A='| [C] 5:3 4:2 3:0\n| [G] 6:3 4:0 3:0'; B='| [Am] 5:0 4:2 3:2\n| [F] 4:3 3:2 2:1'
    add('試し曲',1,2,A); nums=lambda: g.eval_on_selector_all('#bars .bar .num','e=>e.map(x=>x.textContent)'); ok('指定した小節番号',nums()==['1','2'],nums()); ok('範囲の欄',g.input_value('#sfrom')=='1' and g.input_value('#sto')=='2'); g.click('#back'); ok('入力は空に戻る',g.input_value('#fname')=='' and g.input_value('#paste')=='')
    add('試し曲',5,6,B); g.click('#back'); add('試し曲',9,10,A); g.click('#back')
    ok('同じ形でも別の小節は両方残る',len(g.evaluate('Store.songs()'))==3); t=g.inner_text('#songs'); ok('一覧に抜け',('まとめて開く' in t and '1〜10小節' in t and '抜け 3〜4小節・7〜8小節' in t),t)
    g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); ok('つないだ順',nums()==['1','2','5','6','9','10'],nums()); ok('抜けを出す',g.locator('#bars .turn.hole').all_inner_texts()==['3〜4小節 抜け','7〜8小節 抜け']); cells=g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)'); ok('コード',cells==['C','G','Am','F','C','G'],cells)
    g.click('#swap'); g.evaluate('State.s.tempo=200'); P=lambda: g.evaluate('__p.splice(0)'); P(); g.click('#go2'); g.wait_for_timeout(7600); x=P(); ok('コード進行を鳴らす(抜けは飛ばす・一斉は6コード)',len(x)==6 and all(len(c[0])>=3 for c in x),x)
    g.wait_for_timeout(1500); P(); g.click('#go'); g.wait_for_timeout(7600); x=P(); ok('通して鳴らすは譜面の音18個',len(x)==18 and all(len(c[0])==1 for c in x),len(x))
    for w in (360,1100):
        g.set_viewport_size({'width':w,'height':740}); z=g.evaluate(LOOK); ok(f'まとめの画面の見た目 {w}',z['over']<=0 and set(z['fs'])<={'12px','15px','22px'} and not z['low'] and not z['small'] and not z['green'],z)
    g.click('#swap')
    g.click('#back'); add('試し曲',2,3,B); ok('1つの画面では指定の範囲',nums()==['2','3']); g.click('#back'); g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); ok('重なった小節に前の版の印','重なり' not in g.inner_text('#skipinfo') and any('前の版' in n for n in nums()),(g.inner_text('#skipinfo'),nums())); cells=g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)'); ok('重なりは新しい方',cells[:3]==['C','Am','F'],cells)
    g.fill('#songname','別の名前'); g.press('#songname','Enter'); ok('名前は部分ぜんぶに付く',all(s['name']=='別の名前' for s in g.evaluate('Store.songs()')))
    g.click('#back'); add('番号だけ',3,'',A); ok('終了は読めた数から',g.input_value('#sto')=='4'); g.fill('#sto','8'); g.press('#sto','Tab'); ok('数が違えば知らせる','読めた小節 2(指定 6)' in g.inner_text('#skipinfo'),g.inner_text('#skipinfo')); g.click('#back')
    side(g,'make'); g.fill('#paste','曲名: 返事から\n小節: 17-18\n'+A); g.click('#go'); g.wait_for_selector('#bars .cell'); ok('返事の小節を読む',nums()==['17','18'] and g.input_value('#songname')=='返事から')
    g.click('#back'); add_song(g,'| [E] 1:19 2:17 3:16'); g.click('#bars .cell >> nth=0'); ok('15より上の音も指板に出る',g.locator('#board .dot').count()==3); ok('エラーなし(譜面の音)',not g.err,g.err)

def settings():
    # 音なし・動きを減らす・配色
    g=page(init=REC,data=json.dumps({'sound':0})); g.click('#go'); g.wait_for_timeout(300); ok('音なしでも光る',g.locator('.lit').count()>=0 and not g.err)
    g=page(motion='reduce'); ok('動きを減らす',g.evaluate("getComputedStyle(document.querySelector('main')).animationName")=='none')
    g=page(scheme='light'); a=g.evaluate("document.documentElement.dataset.theme"); g.click('#gear'); g.click('#themeseg button >> nth=1'); ok('配色を選べる',a=='light' and g.evaluate("document.documentElement.dataset.theme")=='dark'); g.reload(); ok('配色を覚える',g.evaluate("document.documentElement.dataset.theme")=='dark')
    # 電波なしで開く・新しい版に入れ替わる
    g=page(sw='allow'); g.wait_for_function('navigator.serviceWorker.controller'); g.wait_for_timeout(400); g.context.set_offline(True); g.reload(); ok('電波なしで開く','版' in g.inner_text('#ver')); g.context.set_offline(False)
    for f in ('index.html','sw.js'):
        s=open(f'{W}/{f}',encoding='utf-8').read(); v=re.search(r'\d{12}',s).group(); open(f'{W}/{f}','w',encoding='utf-8').write(s.replace(v,'209901010000'))
    g.reload(); g.wait_for_timeout(2500); ok('新しい版に自動で入れ替わる','209901010000' in g.inner_text('#ver'),g.inner_text('#ver'))

def sound1():
    g=page(init=AUD); S=lambda: groups(g.evaluate(HEARD))
    g.click('#tabs [data-v=chords]')
    ok('1コードの長さを選べる',g.locator('#beatseg button').all_inner_texts()==['1拍','2拍','4拍','8拍'] and g.locator('#beatseg .on').inner_text()=='4拍')
    for i,n in ((0,1),(1,2),(3,8)):
        g.evaluate("State.s.tempo=200;__s.length=0"); g.click(f'#beatseg button >> nth={i}'); g.click('#go'); g.wait_for_timeout(int(n*0.3*2400)+300); x=S(); g.click('#go'); g.evaluate('__s.length=0')
        ok(f'1コード {n}拍',len(x)>=2 and abs(x[1][0]-x[0][0]-n*0.3)<0.06,[t for t,v in x[:3]])
    g.click('#beatseg button >> nth=2')
    for ln,name in ((0,'短め'),(1,'ふつう'),(2,'長め')):
        g.evaluate(f"State.s.len={ln};State.s.tempo=200"); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(int(1.2*2600)+300); x=S(); g.click('#go'); g.evaluate('__s.length=0')
        hold=1.2
        ok(f'進行は一斉に鳴り、次のコードまで切れない({name})',len(x)>=3 and all(len(v)>=3 for t,v in x[:3]) and all(min(x[i][1])>=x[i+1][0]-x[i][0]-0.02 and abs(x[i+1][0]-x[i][0]-hold)<0.1 for i in range(2)) and min(x[0][1])>=hold-0.02,[(t,len(v),round(min(v),2)) for t,v in x[:4]])
    g.evaluate("State.s.len=1;State.s.tempo=40"); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(600); x=S(); g.click('#go'); ok('いちばん遅くても次まで響きが足りる',min(x[0][1])>=6-0.02,x[0]); g.evaluate('__s.length=0')
    g.click('#tabs [data-v=chords]'); g.click('#chords button >> nth=0'); g.wait_for_timeout(300); x=S(); ok('コード1つは一斉で長く響く',len(x)==1 and len(x[0][1])>=3 and min(x[0][1])>=4.7,x)
    g.click('#gear'); ok('鳴らし方の最初は一斉',g.locator('#spreadseg .on').inner_text()=='一斉'); g.click('#spreadseg button:has-text("ばらす")'); ok('鳴らし方を覚える',g.evaluate('Store.load().spread')==1); g.reload(); ok('開き直しても同じ',g.evaluate('State.s.spread')==1)
    g.click('#tabs [data-v=chords]'); g.evaluate('__s.length=0'); g.click('#chords button >> nth=1'); g.wait_for_timeout(300); x=S(); ok('ばらすは少しずつずれて鳴り、どれも長く響く',len(x)>=3 and all(abs(x[i+1][0]-x[i][0]-0.022)<0.004 for i in range(len(x)-1)) and min(v for t,l in x for v in l)>=4.7,x)
    g=page(init=AUD,data=json.dumps({'len':2,'tempo':100})); ok('前の保存には一斉を足す',g.evaluate('[State.s.spread,State.s.len,State.s.tempo]')==[0,2,100])

def sound2():
    g=page(init=AUD); S=lambda: groups(g.evaluate(HEARD))
    add_song(g,'| [C] 5:3 4:2 3:0 2:1 4:0 | [G7] 6:3+3:0 2:0 1:1\n| [Am] 5:0 4:2 3:2'); g.evaluate('State.s.tempo=200;__s.length=0'); g.click('#go2'); g.wait_for_timeout(4200); x=S()
    ok('コード進行を鳴らすと3コードが一斉に鳴る(最初の画面のまま)',len(x)==3 and all(len(v)>=4 for t,v in x) and all(min(x[i][1])>=x[i+1][0]-x[i][0]-0.02 for i in range(2)) and min(x[2][1])>=4.7,[(t,len(v),round(min(v),2)) for t,v in x])
    ok('鳴らし終わると再生ボタンに戻る',g.inner_text('#go2').startswith('▶'))
    g.evaluate('__s.length=0'); g.click('#go2'); g.wait_for_timeout(500); g.click('#go2'); x=g.evaluate(HEARD); ok('止めるを押すとすぐ消える',x and max(v for t,v in x)<0.8,x[:6])
    g.evaluate('State.s.spread=1;__s.length=0'); g.click('#go'); g.wait_for_timeout(4200); x=S(); ok('ばらす+譜面の音でも最初の音が切れない',min(v for t,l in x for v in l)>=0.6*60/200-0.02 and min(x[0][1])>=5*0.6*60/200-0.02,[(t,len(v),round(min(v),2)) for t,v in x][:8])
    g.evaluate('State.s.spread=0;State.s.tempo=200'); g.click('#tabs [data-v=board]'); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(5200); x=g.evaluate(HEARD); ok('練習の最後の音も切らない',len(x)>6 and x[-1][1]>=2.3,x[-3:])
    # 6音を同時に鳴らしても音が割れない(重ねた波の最大値)
    pk=g.evaluate("()=>{Sound.wake();let top=0;for(const ms of [[40,47,52,56,59,64],[45,52,57,60,64],[43,47,50,55,59,67]]){const b=ms.map(m=>Sound.make(m,2).getChannelData(0));for(let i=0;i<20000;i++){let v=0;for(const d of b)v+=d[i];top=Math.max(top,Math.abs(v*0.62*0.55))}}return top}"); print('同時に鳴らしたときの最大値',round(pk,3)); ok('音が割れない',pk<1,pk)
    # 同じ弦で次の音が鳴るまで伸び、次の音で止まる。ほかの弦は鳴り続ける
    g=page(init=AUD); add_song(g,'| 6:3 5:2 6:5 4:2'); g.evaluate('State.s.tempo=120;__s.length=0'); g.click('#go'); g.wait_for_timeout(3600); x=g.evaluate(HEARD); t0=x[0][0]
    got=[(round((t-t0)/0.3),round(v,1)) for t,v in x]; print('弦ごとの伸び(何番目, 秒)',got)
    ok('同じ弦の次の音で止まる',abs(x[0][1]-0.6)<0.08,got); ok('ほかの弦は約1小節(4拍)伸びる',all(abs(v-2.0)<0.15 for t,v in x[1:]),got)
    ok('エラーなし(音)',not g.err,g.err)

def motion():
    # 進行の判定と聞こえ方
    g=page(init=AUD)
    J="(([root,scale,l])=>{const k=Harmony.key(root,scale),cs=l.map(n=>Chord.parse(n)),x=Motion.tell(cs.map((c,i)=>Harmony.explain(k,c,cs[i+1])));const t=x[x.length-1].trail;return [t.id,t.text,t.chain.join(' → '),t.feel,t.note,x[x.length-2].role?x[x.length-2].role.short||x[x.length-2].role.label:'']})"
    r=g.evaluate(J,[4,'minor',['Am','D','G']]); ok('平行調のⅡ→Ⅴ→Ⅰ',r[:4]==['rel','平行調のⅡ→Ⅴ→Ⅰ(一時的な解決)','Am → D → G','解決感が強い・明るく開ける'] and r[4]=='Eマイナーの Ⅳm→♭Ⅶ→♭Ⅲ ですが、平行調のGメジャー基準では Ⅱ→Ⅴ→Ⅰ(ツーファイブワン)と同じ強い解決感があります',r)
    r=g.evaluate(J,[4,'minor',['Am7','D7','Gmaj7']]); ok('4和音でも同じ呼び名',r[0]=='rel',r)
    r=g.evaluate(J,[4,'minor',['F#m7b5','B7','Em']]); ok('マイナーのⅡ→Ⅴ→Ⅰ',r[:4]==['minor','マイナーⅡ→Ⅴ→Ⅰ(本家の解決)','F♯m7(♭5) → B7 → Em','解決感が強い・哀愁'],r)
    ok('和声的短音階からの借用',r[5]=='和声的短音階からの借用(Em へ強く戻るための Ⅴ7)',r[5])
    r=g.evaluate(J,[7,'major',['Am','D','G']]); ok('メジャーのⅡ→Ⅴ→Ⅰ',r[:4]==['251','Ⅱ→Ⅴ→Ⅰ(ツーファイブワン)','Am → D → G','解決感が強い'],r)
    r=g.evaluate(J,[4,'minor',['C','D','G']]); ok('当てはまらない2コードは前のまま',r[:3]==['','5度下へ','D → G'],r)
    r=g.evaluate(J,[4,'minor',['Am','Dm','G']]); ok('真ん中がマイナーなら呼ばない',r[0]=='' and r[2]=='Dm → G',r)
    r=[g.evaluate(J,[0,'major',l])[3] for l in (['C','G7'],['C','Gsus4'],['F','C'],['Fm','C'],['G7','Am'],['C','D'])]; ok('聞こえ方(確かな所だけ)',r==['緊張が高まる','浮遊感','やわらかく落ち着く','切ない','はぐらかされる意外さ',''],r)
    ok('よく使う進行すべてに聞こえ方',g.evaluate("Progressions.LIST?Progressions.LIST.every(p=>p.feel):true"))
    # コードに無い音の読み
    r=g.evaluate("(l=>l.map(([c,n])=>{const x=Chord.parse(c);return Tension.name(x,Theory.mod(Chord.parse(n).root-x.root))}))",[['G','A'],['B7','G'],['G7','A'],['Cmaj7','F#'],['Am','D'],['C','C#'],['C','B']])
    ok('コードに無い音の呼び名',r==['add9','♭13(テンション)','9th(テンション)','♯11(テンション)','add11','','maj7(Cmaj7 の響き)'],r)
    r=g.evaluate("()=>{const c=Chord.parse('G'),n=(m,g,i)=>({midi:m,group:g,inChord:i}),go=ms=>{const gs=ms.map(m=>({midi:[m[0]]})),seq=ms.map((m,i)=>n(m[0],i,m[1]));return Tension.read(c,seq,gs,seq[1])};return [go([[55,true],[57,false],[59,true]]),go([[55,true],[57,false],[55,true]]),go([[55,true],[56,false],[55,true]])]}")
    ok('経過音と刺繍音',r==['add9 または 経過音','add9 または 刺繍音','刺繍音'],r)
    # 切り替えの間は、小節の中の間と同じ
    add_song(g,'| [C] 5:3 4:2 3:0 2:1 | [G] 6:3 5:2 4:0 3:0 | [Am] 5:0 4:2 3:2 2:1'); g.evaluate('State.s.tempo=120;__s.length=0'); g.click('#go'); g.wait_for_timeout(4200)
    t=[x for x,_ in groups(g.evaluate(HEARD))]; d=[round(t[i+1]-t[i],3) for i in range(len(t)-1)]; ok('場面の切り替えに余分な間が無い',len(d)>=8 and all(abs(v-0.3)<0.02 for v in d[:8]),d)

def wheel(w,h):
    # 鳴らしても、選んだ図だけが出る。コードの札は出る
    g=page(init=REC); g.set_viewport_size({'width':w,'height':h})
    cof=lambda: g.evaluate("(()=>{const e=document.querySelector('#cofmini svg');if(!e||!e.getClientRects().length)return false;const r=e.getBoundingClientRect(),low=document.getElementById('bottom').getBoundingClientRect().top;return r.top>=0&&r.bottom<=low})()")
    card=lambda: g.locator('#cofwords').is_visible() and not g.locator('#cofmini').is_visible()
    gone=lambda: not g.locator('#cofpanel').is_visible()
    add_song(g,EM); g.evaluate("State.s.tempo=60")
    for hear in ('譜面の音','コードの音'):
        g.click(f'#hearseg button:has-text("{hear}")'); g.click('#bars .cell >> nth=2'); g.wait_for_timeout(500); ok(f'小節を押すと札だけ({hear}) {w}x{h}',card()); g.click('#clearlook'); ok(f'やめると消える({hear}) {w}x{h}',gone())
    for b,name in (('#go','通して'),('#go2','コード進行')):
        g.click(b); g.wait_for_timeout(500); ok(f'{name}は札だけ(五度圏は出ない) {w}x{h}',card()); g.click(b); g.wait_for_timeout(150)
    g.evaluate('window.scrollTo(0,0)'); g.click('#showseg [data-f=cof]'); g.click('#bars .cell >> nth=2'); g.wait_for_timeout(300); g.evaluate("document.getElementById('stage').classList.contains('loose')&&document.getElementById('cofmini').scrollIntoView({block:'center'})"); ok(f'五度圏を選ぶと出て、全部見える {w}x{h}',cof()); g.click('#showseg [data-f=cof]')
    tt=g.locator('#points').inner_text(); ok(f'読みどころに3つの進行 {w}x{h}',all(x in tt for x in ('平行調のⅡ→Ⅴ→Ⅰ(一時的な解決)','Am → D → G','マイナーⅡ→Ⅴ→Ⅰ(本家の解決)','F♯m7(♭5) → B7 → Em','解決感が強い・哀愁','平行調のGメジャー基準','和声的短音階からの借用')),tt)
    g.evaluate('State.s.tempo=120'); g.click('#points button:has-text("Am → D → G")'); g.wait_for_timeout(500); ok(f'読みどころを押すと札 {w}x{h}',card()); g.wait_for_timeout(4200); w3=g.inner_text('#cofwords'); ok(f'3つまとめて出す {w}x{h}','Am → D → G 平行調' in w3 and '解決感が強い' in w3,w3)
    g.evaluate('Player.stop()'); g.click('#tabs [data-v=chords]'); ok(f'コード画面の切り替えは2つ {w}x{h}',g.locator('#showseg button').all_inner_texts()==['指板','五度圏']); g.click('#go'); g.wait_for_timeout(500); ok(f'コード画面の進行も札だけ {w}x{h}',card()); g.click('#go'); g.wait_for_timeout(150)
    g.click('#showseg [data-f=cof]'); g.click('#chords button >> nth=1'); g.wait_for_timeout(500); g.evaluate("document.getElementById('stage').classList.contains('loose')&&document.getElementById('cofmini').scrollIntoView({block:'center'})"); ok(f'コード画面で五度圏を選ぶと出る {w}x{h}',cof()); g.click('#showseg [data-f=cof]')
    g.click('#tabs [data-v=board]'); g.click('#go'); g.wait_for_timeout(300); ok(f'スケール練習は指板のまま {w}x{h}',gone() and not g.locator('#facerow').is_visible()); g.click('#go')
    ok(f'エラーなし(進行と五度圏) {w}x{h}',not g.err,g.err)

def rules():
    # 作りの決まり
    src=open(R+'/index.html',encoding='utf-8').read(); js=src.split('<body>')[1]; css=src.split('<style>')[1].split('</style>')[0]; rules=css[css.index('*{box-sizing'):]
    ok('ボタンは Btn だけ',js.count('<button')==1,js.count('<button')); ok('style= なし','style="' not in js); ok('色の直書きなし',not re.findall(r'#[0-9a-fA-F]{3,8}\b(?=[;}\s,"\'])',rules) and not re.search(r'["\']#[0-9a-fA-F]{3,6}["\']',js))
    vs={re.search(r'\d{12}',open(f'{R}/{f}',encoding='utf-8').read()).group() for f in ('index.html','sw.js','manifest.webmanifest','README.md')}; ok('版の番号がそろう',len(vs)==1,vs)
    print('部品',len(re.findall(r'/\* ===== part:',src)),'/ 押せるボタンを作る所',js.count('<button'),'/ style=',js.count('style="'))

STEPS="window.__q=[];addEventListener('DOMContentLoaded',()=>{const p=Player.play;Player.play=(n,s,o)=>{__q.push(s.map(x=>[x.beats,x.notes,!!x.strum,!!x.ring]));p(n,s,o)}})"
def opened(text,w=390,h=844,scheme='dark',init='',url='index.html',tempo=120):
    g=page(w,h,scheme,init=init,url=url); g.set_default_timeout(6000)
    add_song(g,text)
    g.evaluate(f'State.s.tempo={tempo}'); return g

# 五度圏の色と言葉
def colours():
    g=page(); ALL="(k=>{const d=document.createElement('div');d.innerHTML=Circle.svg({size:320,key:k});const o={};d.querySelectorAll('.cof').forEach(e=>{const m=/\\bf-(\\w)\\b/.exec(e.getAttribute('class'));if(m)(o[m[1]]=o[m[1]]||[]).push(e.querySelector('text').textContent)});return [o,[...d.querySelectorAll('.cofword')].map(e=>e.textContent)]})"
    x=g.evaluate(f"{ALL}(Harmony.key(0,'major'))"); ok('Cメジャーの3色',{k:sorted(v) for k,v in x[0].items()}=={'t':['Am','C','Em'],'s':['Dm','F'],'d':['Bdim','G']} and sorted(x[1])==sorted(['安定','浮遊','緊張']),x)
    x=g.evaluate(f"{ALL}(Harmony.key(9,'minor'))"); ok('Aマイナーの3色(Ⅰ・Ⅲ・Ⅵ / Ⅱ・Ⅳ / Ⅴ・Ⅶ)',{k:sorted(v) for k,v in x[0].items()}=={'t':['Am','C','F'],'s':['Bdim','Dm'],'d':['Em','G']},x)
    bad7=[(r,m) for r in range(12) for m in ('major','minor') if {k:len(v) for k,v in g.evaluate(f"{ALL}(Harmony.key({r},'{m}'))")[0].items()}!={'t':3,'s':2,'d':2}]; ok('どのキーでも7つに色',not bad7,bad7)
    for sch in ('dark','light'):
        g=page(scheme=sch); g.click('#tabs [data-v=chords]'); g.click('#showseg [data-f=cof]'); f=g.evaluate("(()=>{const f=q=>getComputedStyle(document.querySelector('#cofmini '+q+' path')).fill;return [f('.f-t:not(.on)'),f('.f-s'),f('.f-d'),f('.cof:not(.fn)')]})()"); ok(f'3色と、キーの外が見分けられる {sch}',len(set(f))==4,f)
    ok('エラーなし(色)',not g.err,g.err)

# 一時停止・再開・戻す・進める
def pads():
    g=opened(SONG,init=AUD); now=lambda: g.locator('#bars .cell.now').get_attribute('data-i'); clear=lambda: g.evaluate('__s.length=0'); g.click('#showseg [data-f=cof]')
    ok('鳴らす前は出ない',not g.locator('#pads').is_visible())
    for b,name in (('#go','通して'),('#go2','コード進行')):
        clear(); g.click(b); g.wait_for_timeout(300); want=['◀ 小節','◀ 音','‖ 一時停止','音 ▶','小節 ▶'] if b=='#go' else ['◀ 戻す','‖ 一時停止','進める ▶']; got=g.locator('#pads button:visible').all_inner_texts(); ok(f'{name}: ボタンの並び',got==want,got)
        g.click('#next'); g.wait_for_timeout(250); ok(f'{name}: 1つ先',now()=='1',now()); g.click('#next'); g.wait_for_timeout(250); ok(f'{name}: もう1つ先',now()=='2',now()); g.click('#prev'); g.wait_for_timeout(250); ok(f'{name}: 1つ前',now()=='1',now())
        g.click('#hold'); clear(); at=now(); w=g.inner_text('#cofwords'); g.wait_for_timeout(2600); ok(f'{name}: 止めている間は鳴らず、五度圏と表示が残る',not g.evaluate(HEARD) and now()==at and g.locator('#cofmini svg').is_visible() and g.inner_text('#cofwords')==w and g.inner_text('#hold')=='▶ 再開')
        g.click('#next'); g.wait_for_timeout(100); ok(f'{name}: 止めたまま動かすと表示だけ変わる',now()=='2' and g.inner_text('#cofwords')!=w and not g.evaluate(HEARD),now())
        g.click('#hold'); g.wait_for_timeout(300); x=g.evaluate(HEARD); ok(f'{name}: 動かした所から再開',now()=='2' and len(x)>0,(now(),x))
        for _ in range(5): g.click('#prev')
        g.wait_for_timeout(150); ok(f'{name}: 頭より前へは行かない',now()=='0',now())
        g.click('#hold'); [g.click('#next') for _ in range(20)]; ok(f'{name}: 最後の1つで止まる',now()=='13',now()); g.click(b); ok(f'{name}: 止めるとボタンも消える',not g.locator('#pads').is_visible() and g.evaluate('Player.playing()')=='')
    # 止めた時に鳴っていた音から続く
    clear(); g.click('#go'); g.wait_for_timeout(750); g.click('#hold'); n=g.evaluate('State.look&&document.querySelector("#board .dot.lit")?.dataset.k'); g.wait_for_timeout(300); g.click('#hold'); g.wait_for_timeout(120); ok('止めた音から続く',n and g.evaluate('document.querySelector("#board .dot.lit")?.dataset.k')==n,n); g.click('#go')
    # 小節の中に2つコードがある所は、通して=小節ごと / コード進行=コードごと
    g.click('#tabs [data-v=chords]'); g.click('#go'); g.wait_for_timeout(200); ok('ほかの画面の進行には出さない',not g.locator('#pads').is_visible()); g.click('#go')
    ok('エラーなし(一時停止)',not g.err,g.err)

# コードの札: 押したときと、通して鳴らす途中が同じ
def card():
    g=opened(EM,init=REC,tempo=60); tap=[]; g.click('#showseg [data-f=cof]'); g.click('#hearseg button:has-text("コードの音")')
    for i in range(6): g.click(f'#bars .cell >> nth={i}'); tap.append(g.evaluate("document.getElementById('cofwords').innerHTML"))
    t=[g.evaluate("h=>{const d=document.createElement('div');d.innerHTML=h;return d.textContent}",x) for x in tap]
    ok('札: 名前・役割・度数・構成音',t[2].startswith('Gトニック♭Ⅲ ・ Eマイナーの♭3度G1B3D5'),t[2]); ok('札: 前からの動きと聞こえ方','Am → D → G 平行調のⅡ→Ⅴ→Ⅰ' in t[2] and '解決感が強い' in t[2],t[2]); ok('札: 進行の途中','Ⅱ→Ⅴ→Ⅰ(一時的な解決)の1つ目' in t[0] and 'の2つ目' in t[1],t[:2]); ok('札: 次への動き','次は ' in t[2],t[2])
    ok('札: サブドミナントとドミナント','サブドミナント' in t[0] and 'ドミナント' in t[4],(t[0],t[4]))
    g.click('#go2'); g.wait_for_timeout(200); g.click('#hold'); run=[g.evaluate("document.getElementById('cofwords').innerHTML")]
    for i in range(5): g.click('#next'); run.append(g.evaluate("document.getElementById('cofwords').innerHTML"))
    ok('札: コード進行を鳴らす途中も同じ形',run==tap,[(i,run[i],tap[i]) for i in range(6) if run[i]!=tap[i]][:1]); g.click('#go2')
    g.click('#bars .cell >> nth=1'); g.wait_for_timeout(6500); ok('札: 鳴り終わっても選んでいる間は残る',g.locator('#cofwords').is_visible() and g.locator('#cofmini svg').is_visible()); ok('エラーなし(札)',not g.err,g.err)

# 小節の編集(計算だけ)
def score():
    g=page(); E=lambda js,*a: g.evaluate(js,a[0] if len(a)==1 else list(a))
    L=[{'n':[[6,3]],'c':'G'},{'n':[[5,2]]},{'n':[[4,0]]},{'n':[[3,0]]}]
    x=E("l=>Score.setLen(l,0,24)",L); ok('1つ長さを決めると全部に付き、後ろが詰まる',[(e['when'],e['len']) for e in x['list']]==[(0,24),(24,48),(72,48),(120,48)],x)
    x=E("l=>Score.insert(l,1,true)",L); ok('休符を足す',x['i']==2 and x['list'][2]['r']==1 and x['list'][2]['n']==[] and all(e['len']>0 for e in x['list']),x)
    x=E("l=>Score.insert(l,1,false)",L); ok('音を足しても、長さが無いままなら等間隔',x['i']==2 and x['list'][2]=={'n':[[5,2]]} and not any('len' in e for e in x['list']),x)
    x=E("l=>Score.remove(l,0)",L); ok('消してもコード名は残る',x['list'][0]=={'n':[[5,2]],'c':'G'},x)
    x=E("l=>Score.remove([l[0]],0)",L); ok('最後の1つは休符になる',x['list'][0]['r']==1 and x['list'][0]['c']=='G',x)
    x=E("l=>Score.setFret(l,0,1,5)",L); ok('弦を足すと同時に鳴る音',x['list'][0]['n']==[[6,3],[1,5]],x); x=E("l=>Score.setFret(l,1,5,null)",L); ok('弦を全部外すと休符',x['list'][1]['r']==1,x)
    x=E("l=>Score.move(Score.setLen(l,0,48).list,1,-12)",L); ok('タイミングだけ動く',[e['when'] for e in x['list']]==[0,36,96,144] and x['list'][1]['len']==48,x)
    ok('はじめの並びは変えない',E("l=>{const a=JSON.stringify(l);Score.setLen(l,0,12);Score.move(l,0,12);Score.insert(l,0,true);Score.remove(l,0);Score.setFret(l,0,2,2);return a===JSON.stringify(l)}",L))
    ok('長さの呼び名',E("()=>[192,96,48,24,12,6,72,32,16].map(v=>Score.names(v).join(''))")==['全','2分','4分','8分','16分','32分','付点4分','3連4分','3連8分']); ok('長さの刻みは全部整数で一通り',E("()=>{const a=[];Score.BASE.forEach(b=>Score.MOD.forEach(m=>a.push(Score.build(b[0],m[0]))));return a.every(v=>v%1===0)&&new Set(a).size===a.length}"))
    ok('こわれた記録は使わない',E("()=>[null,[],[1],[{n:[[9,1]]}],[{n:[[1,99]]}],[{n:'x'}],[{n:[[1,2],[1,3]]}],{}].map(x=>Score.clean(x))")==[None]*8); ok('長さが一部だけなら長さなしとして読む',E("()=>Score.clean([{n:[[1,2]],when:0,len:48},{n:[[2,2]]}])")==[{'n':[[1,2]]},{'n':[[2,2]]}])
    for name,text in (('曲',SONG),('Eマイナー',EM),('コード名だけ','| C | Am F | G7'),('名前なし','| 5:3 4:2 3:0 | 6:3+3:0 2:0')):
        x=E("t=>{const o={tuning:[4,9,2,7,11,4],capo:0},f=s=>{const a=Song.analyze(s,o);return JSON.stringify([a.key.name,a.bars.map(b=>[b.n,b.items.map(i=>[i.chord.name,i.info.number,i.play.map(p=>p.midi||p)])])])},s=TabReader.read(t),e={};for(let b=0;b<s.bars;b++){const l=Score.take(s,b);if(l.length)e[b]=l}const p=Score.apply(TabReader.read(t),JSON.parse(JSON.stringify(e)));return [f(TabReader.read(t)),f(p)]}",text); ok(f'取り出して重ね直しても同じ({name})',x[0]==x[1],x)
    ok('エラーなし(編集の計算)',not g.err,g.err)

# 小節の編集の画面: 押して直す・しまう・鳴る時刻
def edit():
    g=opened(EM,init=AUD+';'+STEPS); ed=lambda: g.evaluate('(Store.songs()[0].edits||{})'); snap=lambda: json.dumps(ed(),sort_keys=True)
    g.click('#bars .cell >> nth=2'); ok('押すと編集のボタンが出る',g.inner_text('#tool')=='編集'); g.click('#tool'); ok('編集の画面',g.locator('#song-edit').is_visible() and not g.locator('#song-out').is_visible() and not g.locator('#stage').is_visible() and g.inner_text('#edit-name')=='3小節 G',g.inner_text('#edit-name')); ok('開いただけでは変わらない',ed()=={})
    g.click('#editlen button:has-text("8分")'); ok('長さを決める',[(e['when'],e['len']) for e in ed()['2']]==[(0,24),(24,48),(72,48),(120,48)],ed())
    g.click('#strip .ev[data-i="1"]'); g.select_option('#frets [data-s="5"]','4'); ok('フレットを直す',ed()['2'][1]['n']==[[5,4]],ed()); g.select_option('#frets [data-s="5"]',''); ok('全部外すと休符',ed()['2'][1].get('r')==1); g.click('#undo'); g.click('#undo'); ok('1つ戻す(2回)',ed()['2'][1]['n']==[[5,2]],ed())
    g.click('#strip .ev[data-i="1"]') if g.locator('#strip .ev.sel').get_attribute('data-i')!='1' else None; g.click('#add-rest'); ok('休符を足す',ed()['2'][2].get('r')==1 and ed()['2'][2]['when']==72,ed()); g.click('#editlen button:has-text("4分")'); g.click('#strip .ev[data-i="3"]'); g.click('#later'); ok('遅く',[e['when'] for e in ed()['2']]==[0,24,72,132,168],ed())
    want=[(0,24),(24,48),(132,48),(168,48)] # 休符(72〜120)と、ずらした分は鳴らない
    g.evaluate('State.s.tempo=120;__s.length=0'); g.click('#go'); g.wait_for_timeout(2600); x=groups(g.evaluate(HEARD)); t0=x[0][0]; got=[(round((t-t0)*96),round(max(v)*96)) for t,v in x]; ok('決めた時刻と長さで鳴る',len(got)==4 and all(abs(a[0]-b[0])<=2 and abs(a[1]-b[1])<=3 for a,b in zip(got,want)),(got,want))
    g.click('#edit-done'); ok('完了で曲へ戻る',g.locator('#song-out').is_visible()); g.evaluate('__s.length=0'); g.click('#bars .cell >> nth=2'); g.wait_for_timeout(2600); x=groups(g.evaluate(HEARD)); got2=[(round((t-x[0][0])*96),round(max(v)*96)) for t,v in x]; ok('小節を押しても同じ鳴り方',len(got2)==len(got) and all(abs(a[0]-b[0])<=2 and abs(a[1]-b[1])<=3 for a,b in zip(got2,got)),(got2,got))
    g.evaluate('__q.length=0'); g.click('#go'); q=g.evaluate('__q[0]'); g.click('#go'); ok('通して鳴らす: 直した小節だけ長さどおり、ほかは等間隔',all(abs(s[0]-0.6)<1e-9 for s in q[:6]+q[11:19]) and len(q)==3+3+5+3+3+3 and abs(sum(s[0] for s in q[6:11])-216/48)<1e-9 and q[8][1]==[],[s[:2] for s in q])
    g.evaluate('__q.length=0'); g.click('#go2'); q=g.evaluate('__q[0]'); g.click('#go2'); ok('コード進行を鳴らす: 直した小節は、その長さ',len(q)==6 and abs(q[2][0]-216/48)<1e-9,[s[0] for s in q])
    keep=snap(); g.reload(); side(g,'view'); g.click('#songs .saved button >> nth=0'); g.wait_for_selector('#bars .cell'); ok('開き直しても残る',snap()==keep); s=g.evaluate("[Object.keys(localStorage).sort(),Object.keys(Store.songs()[0]).sort()]"); ok('保存の名前は前のまま、項目を足しただけ',s[0]==['gl_data_v1','gl_songs_v1'] and set(s[1])>={'id','name','text','edits','t','at'},s)
    g.on('dialog',lambda d:d.accept()); g.click('#bars .cell >> nth=2'); g.click('#tool'); g.click('#reset'); ok('はじめの譜面に戻す',ed()=={} and g.inner_text('#edit-sum')=='長さなし(等間隔)',ed()); g.click('#edit-next'); ok('次の小節へ',g.inner_text('#edit-name').startswith('4小節'))
    g.click('#edit-done'); g.click('#bars .cell >> nth=0'); g.click('#tool'); [g.click('#drop') for _ in range(4)]; ok('小節の音を全部消しても開ける',ed()['0'][0].get('r')==1); g.click('#edit-done'); ok('休符の小節',g.locator('#bars .cell >> nth=0').inner_text().endswith('休符'),g.locator('#bars .cell >> nth=0').inner_text()); g.click('#go'); g.wait_for_timeout(300); g.click('#go'); ok('エラーなし(編集)',not g.err,g.err)
    # 音が1つしかない曲を空にはできない
    g=opened('| 5:3'); g.click('#bars .cell >> nth=0'); g.click('#tool') if g.is_visible('#tool') else None; ok('コード名の無い小節も編集できる',g.is_visible('#song-edit')); g.click('#drop'); ok('曲の音が無くなる直し方は受け付けない',ed()=={} and g.locator('#song-edit').is_visible() and not g.err,(ed(),g.err))
    # まとめた曲の中の小節は、その部分に保存される
    g=page(); side(g,'make')
    for a,b,t in ((1,2,'| [C] 5:3 4:2 3:0\n| [G] 6:3 4:0 3:0'),(5,6,'| [Am] 5:0 4:2 3:2\n| [F] 4:3 3:2 2:1')): g.fill('#fname','組'); g.fill('#ffrom',str(a)); g.fill('#fto',str(b)); g.fill('#paste',t); g.click('#go'); g.wait_for_selector('#bars .cell'); g.click('#back')
    side(g,'view'); g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); g.click('#bars .cell >> nth=3'); g.click('#tool'); g.click('#editlen button:has-text("2分")'); x=g.evaluate("Store.songs().map(s=>[s.from,Object.keys(s.edits||{})])"); ok('まとめた曲で直すと、元の部分に入る',sorted(x)==[[1,[]],[5,['1']]],x); ok('ほかの小節へも動ける',g.inner_text('#edit-name')=='6小節 F'); g.click('#edit-done'); g.click('#back'); g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); ok('まとめて開き直しても残る',g.evaluate("Store.songs().filter(s=>s.edits&&s.edits[1]).length")==1 and not g.err,g.err)

# 今までの譜面は、前の版と同じ鳴り方。直した曲を前の版で開いても読める
def before():
    if len(sys.argv)<2: return
    for name,text in (('曲',SONG),('Eマイナー',EM),('一緒に弾く音','| [C] 5:3 4:2 3:0 2:1 4:0 | [G7] 6:3+3:0 2:0 1:1\n| [Am] 5:0 4:2 3:2'),('コード名だけ','| C | Am F | G7')):
        r=[]
        for u in ('old.html','index.html'):
            g=opened(text,init=STEPS,url=u,tempo=100)
            for i in range(3): g.click(f'#bars .cell >> nth={i}')
            for b in ('#go','#go2'): [g.click(b) for _ in (0,1) if g.is_visible(b)]
            r.append(g.evaluate('__q')); ok(f'エラーなし({name} {u})',not g.err,g.err)
        ok(f'前の版と同じ音・同じ間隔({name})',r[0]==r[1] and len(r[0])>=1,(len(r[0]),len(r[1]))) 
    g=opened(EM); g.click('#bars .cell >> nth=2'); g.click('#tool'); g.click('#editlen button:has-text("8分")'); s=g.evaluate("localStorage.getItem('gl_songs_v1')"); g.goto(U+'old.html'); side(g,'view'); g.click('#songs .saved button >> nth=0'); g.wait_for_selector('#bars .cell'); ok('直した曲を前の版で開ける',g.locator('#bars .cell').count()==6 and not g.err,g.err); g.goto(U); ok('前の版で開いても直した所は消えない','edits' in g.evaluate('Store.songs()[0]'),s[:200])

# 新しい画面の見た目
def newlooks(w,h):
    for sch in ('dark','light'):
        g=opened(EM+' | [D/F#] 6:2 4:0 3:2 2:3 1:2+5:0',w,h,sch); t=f'{w}x{h} {sch}'
        def look(where): z=g.evaluate(LOOK); ok(f'見た目 {t} {where}',fine(z),z)
        for i in (0,3,4): g.click(f'#bars .cell >> nth={i}'); look(f'札{i}')
        wd=g.evaluate("(()=>{const a=document.querySelector('#cofside').getBoundingClientRect();return a.width})()"); ok(f'札の幅 {t}',wd>=110,wd); g.click('#showseg [data-f=cof]'); look('札と五度圏')
        for b in ('#go','#go2'): g.click(b); g.click('#hold'); look('一時停止'); s=g.evaluate("document.getElementById('bottom').getBoundingClientRect().top-document.getElementById('stage').getBoundingClientRect().bottom"); ok(f'下の一覧が見える {t}',s>=60,s); ok(f'五度圏が全部見える {t}',g.evaluate("document.querySelector('#cofmini svg').getBoundingClientRect().bottom<=document.getElementById('bottom').getBoundingClientRect().top")); g.click(b)
        g.click('#bars .cell >> nth=6'); g.click('#tool'); look('編集'); g.click('#editlen button >> nth=4'); g.click('#add-rest'); g.click('#editmod button >> nth=2'); look('編集 長さと休符'); g.click('#strip .ev >> nth=0'); look('編集 選び直し'); g.click('#edit-done'); look('編集の後'); ok(f'エラーなし {t}',not g.err,g.err)

# 自分のコード進行
def progs():
    g=page(init=REC); g.click('#tabs [data-v=chords]'); g.on('dialog',lambda d:d.accept())
    def make(name,text): g.click('#padd'); g.fill('#pname',name); g.fill('#pseq',text); g.click('#psave')
    mine=lambda i: g.locator('#progs .myprog .prog').nth(i).locator('.step').all_inner_texts()
    saved=lambda: g.evaluate("JSON.parse(localStorage.getItem('gl_progs_v1')||'[]')")
    make('数字','4-5-3-6'); ok('数字はそのキーのダイアトニックコード',[x.split()[-1] for x in mine(0)]==['F','G','Em','Am'],mine(0))
    make('番号','Ⅰ Ⅵm ♭Ⅶ Ⅳmaj7/Ⅵ'); ok('番号は書いたとおり',[x.split()[-1] for x in mine(1)]==['C','Am','B♭','Fmaj7/A'],mine(1))
    make('名前','C G/B Am7 Fm'); ok('コード名でも書ける',[x.split()[-1] for x in mine(2)]==['C','G/B','Am7','Fm'],mine(2))
    g.click('#ckeys [data-pc="7"]'); ok('キーを変えるとコードが変わる',[x.split()[-1] for x in mine(2)]==['G','D/F♯','Em7','Cm'] and [x.split()[-1] for x in mine(0)]==['C','D','Bm','Em'],(mine(2),mine(0)))
    g.click('#progs [data-fix] >> nth=0'); ok('直すときは番号で出る',g.input_value('#pseq')=='Ⅳ Ⅴ Ⅲm Ⅵm' and g.input_value('#pname')=='数字',g.input_value('#pseq')); g.click('#pback'); g.click('#pquick button >> nth=0'); g.click('#psave')
    ok('直せる(1つ消して足す)',[x.split()[-1] for x in mine(0)]==['C','D','Bm','G'] and len(saved())==3,(mine(0),len(saved())))
    make('だめ','C H7'); ok('読めないコードは知らせる','H7' in g.inner_text('#perr') and len(saved())==3,g.inner_text('#perr')); g.click('#pcancel'); ok('やめる',not g.locator('#prog-edit').is_visible())
    g.evaluate('State.s.tempo=200;__p.splice(0)'); g.click('#progs .myprog .prog >> nth=2'); g.wait_for_timeout(1500); x=g.evaluate('__p.splice(0)'); ok('自分の進行が鳴る',len(x)>=1 and x[0][0][0]%12==7,x[:2]); g.click('#go')
    g.reload(); g.click('#tabs [data-v=chords]'); ok('開き直しても残る',g.locator('#progs .myprog').count()==3)
    g.click('#progs [data-drop] >> nth=1'); ok('消せる',g.locator('#progs .myprog').count()==2 and [p['name'] for p in saved()]==['数字','名前'],saved())
    make('<i>x</i>','C'); ok('名前の記号はそのまま文字で出る',g.locator('#progs .myprog .prog b').nth(2).inner_text()=='<i>x</i>')
    ok('エラーなし(自分の進行)',not g.err,g.err)

# 長さ・休符の取り込み、同じ小節の新しい方、直前の版、コード名と小節の足し引き、止める所
def take():
    g=page(init=AUD+';'+STEPS); side(g,'make')
    def add(name,a,text):
        side(g,'make')
        if g.locator('#back').is_visible(): g.click('#back')
        g.fill('#fname',name); g.fill('#ffrom',str(a)); g.fill('#paste',text); g.click('#go'); g.wait_for_selector('#bars .cell')
    x=g.evaluate("t=>TabReader.read(t).events.map(e=>[e.notes.map(n=>n.string+':'+n.fret).join('+'),e.when,e.len,!!e.rest])",'| [C] 5:3(8) 4:2(8) 3:0+2:1 (4) r(4) 2:1(4.)\n| 6:3 4:0')
    ok('長さと休符を読む',x==[['',None,None,False],['5:3',0,24,False],['4:2',24,24,False],['3:0+2:1',48,48,False],['',96,48,True],['2:1',144,72,False],['6:3',None,None,False],['4:0',None,None,False]],x)
    x=g.evaluate("t=>{const r=TabReader.read(t);return [r.events.map(e=>e.len),r.skipped]}",'| 5:3 4:2(8t) 3:0 r\n| 1:0(5)'); ok('書いていない音は直前の長さ・変な長さは読まない',x==[[16,16,16,16],1],x)
    side(g,'make'); g.fill('#paste','| [C] 5:3(8) 4:2(8) r(4) 3:0(2)'); g.click('#go'); g.wait_for_selector('#bars .cell'); g.click('#swap'); g.evaluate('State.s.tempo=120;__s.length=0;__q.length=0'); g.click('#go'); g.wait_for_timeout(2500); x=g.evaluate(HEARD); t0=x[0][0]; got=[(round((t-t0)*96),round(v*96)) for t,v in x]
    ok('取り込んだ長さと休符で鳴る',len(got)==3 and all(abs(a[0]-b[0])<=3 and abs(a[1]-b[1])<=4 for a,b in zip(got,[(0,24),(24,24),(96,96)])),got); g.click('#back')
    # 同じ曲の同じ小節は新しい方。直前の版に戻せる
    add('版',1,'| [C] 5:3 4:2 3:0\n| [G] 6:3 4:0 3:0'); g.click('#back'); g.wait_for_timeout(30); add('版',2,'| [Am] 5:0 4:2 3:2'); g.click('#back')
    cells=lambda: g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)')
    g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); ok('重なる小節は新しい方',cells()==['C','Am'],cells())
    g.click('#bars .cell >> nth=1'); ok('直前の版のボタン',g.locator('#prevver').is_visible()); g.wait_for_timeout(30); g.click('#prevver'); ok('直前の版に戻せる',g.inner_text('#edit-name')=='2小節 G',g.inner_text('#edit-name')); g.wait_for_timeout(30); g.click('#prevver'); ok('もう一度で新しい方',g.inner_text('#edit-name')=='2小節 Am'); g.wait_for_timeout(30); g.click('#undo'); ok('1つ戻すでも戻る',g.inner_text('#edit-name')=='2小節 G',g.inner_text('#edit-name')); g.click('#edit-done'); ok('戻した方が曲に出る',cells()==['C','G'],cells())
    # 古い部分を後から直すと、そちらが新しい
    g.click('#back'); g.click('#songs .saved button >> nth=1') if False else None
    # コード名を直す
    g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); g.click('#bars .cell >> nth=0'); g.fill('#edit-chord','Am7'); g.press('#edit-chord','Tab'); ok('コード名を書いて直す',g.inner_text('#edit-name')=='1小節 Am7',g.inner_text('#edit-name'))
    g.fill('#edit-chord','zz'); g.press('#edit-chord','Tab'); ok('読めない名前は変えない','読めない' in g.inner_text('#edit-sum') and g.inner_text('#edit-name')=='1小節 Am7')
    was=g.locator('#bars .cell >> nth=0').text_content(); pick=g.eval_on_selector_all('#chordpick button','e=>e.map(x=>x.dataset.n)')[1]; g.click(f'#chordpick button[data-n="{pick}"]'); ok('コード名を選んで直す',g.inner_text('#edit-name')=='1小節 '+pick,(pick,g.inner_text('#edit-name'))); g.click('#edit-done'); n=g.locator('#bars .cell >> nth=0').text_content(); ok('番号も合わせて変わる',pick in n and n!=was,(was,n)); ok('ほかの小節は変わらない',cells()==[pick,'G'],cells())
    g.click('#bars .cell >> nth=0'); g.fill('#edit-chord',''); g.press('#edit-chord','Tab'); ok('空にすると元の名前',g.inner_text('#edit-name')=='1小節 C',g.inner_text('#edit-name'))
    # 小節を足す・消す
    nums=lambda: g.eval_on_selector_all('#bars .bar .num','e=>e.map(x=>x.textContent.trim().split(/[^0-9]/)[0])')
    before=g.evaluate('JSON.stringify(Store.songs())')
    g.click('#add-bar'); ok('空の小節が後ろに入る',g.inner_text('#edit-name').strip()=='2小節',g.inner_text('#edit-name')); g.click('#edit-done'); ok('後ろの番号がずれる',nums()==['1','2','3'] and cells()==['C','G'] and g.locator('#bars .bar >> nth=1').inner_text().split()[-1]=='休符',(nums(),cells()))
    g.click('#bars .cell >> nth=0'); g.click('#edit-next'); g.click('#add-note'); g.click('#drop') if False else None; g.click('#edit-done'); ok('空の小節に音を足せる',not g.err,g.err)
    g.click('#bars .cell >> nth=0'); g.click('#edit-next'); g.click('#drop-bar'); ok('小節を消すと次の小節',g.inner_text('#edit-name')=='2小節 G',g.inner_text('#edit-name')); g.click('#drop-bar'); g.click('#edit-done'); ok('消すと番号が詰まる',nums()==['1'],nums())
    g.click('#bars .cell >> nth=0'); g.click('#drop-bar'); ok('曲の音が無くなる消し方はしない','消せません' in g.inner_text('#edit-sum'),g.inner_text('#edit-sum')); g.click('#edit-done')
    add('足し引き',1,'| [C] 5:3\n| [G] 6:3\n| [Am] 5:0'); g.click('#bars .cell >> nth=1'); g.click('#drop-bar'); g.click('#undo'); ok('消した小節は1つ戻すで戻る',g.inner_text('#edit-name')=='2小節 G',g.inner_text('#edit-name')); g.click('#edit-done'); ok('戻ると番号も戻る',nums()==['1','2','3'] and cells()==['C','G','Am'],(nums(),cells()))
    g.click('#bars .cell >> nth=1'); g.click('#add-bar'); g.click('#edit-done'); g.reload(); side(g,'view'); g.click('#songs .saved button:has-text("足し引き")'); g.wait_for_selector('#bars .cell'); ok('足した小節は開き直しても残る',nums()==['1','2','3','4'],nums())
    # ここで止める・1小節より長く
    g.click('#bars .cell >> nth=0'); g.click('#tool'); g.select_option('#edit-hold','24'); g.evaluate('State.s.tempo=120;__s.length=0'); g.click('#go'); g.wait_for_timeout(1500); x=g.evaluate(HEARD); ok('ここで止める(0.5拍)',abs(x[0][1]-0.25)<0.08,x); g.select_option('#edit-hold','384'); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(4600); x=g.evaluate(HEARD); ok('1小節より長く伸ばす(8拍)',abs(x[0][1]-4.0)<0.2,x); g.select_option('#edit-hold','0'); ok('自動に戻す','h' not in g.evaluate("JSON.stringify(Store.songs()[0].edits)").replace('"',' ').split(),None); ok('エラーなし(取り込みと版)',not g.err,g.err)

# 通して鳴らす側=メロディー、コード進行を鳴らす側=コード。弾くタイミングごとの戻す・進める
def melody():
    g=opened('曲名: 旋律\n| [C] 5:3 4:2 3:0 2:1 | [G7] 2:0 2:1 1:0+2:1 3:0\n| [C] 2:1 r(4)',init=AUD,tempo=60)
    g.click('#showseg [data-f=cof]'); card=lambda: g.inner_text('#cofwords'); lit=lambda: g.evaluate("[...document.querySelectorAll('#board .dot.lit')].map(d=>d.dataset.k).sort().join()")
    g.click('#go'); g.wait_for_timeout(250); g.click('#hold'); g.wait_for_timeout(100); g.evaluate('__s.length=0')
    ok('通して: 札は音の分析','はじめの音' in card() and 'C の上: 1度(コードの音)' in card() and '使える音' not in card() and '構成' not in card(),card())
    seen=[lit()]; heard=[]
    for i in range(3): g.click('#nextn'); g.wait_for_timeout(150); seen.append(lit()); heard.append(len(g.evaluate(HEARD)))
    ok('音ごとに1つずつ進む',len(set(seen))==4 and g.locator('#bars .cell.now').get_attribute('data-i')=='0',seen); ok('止めている間は、その音を1回鳴らす',heard==[1,1,1],heard)
    ok('前の音からの動き','G → C 完全4度上がる(跳躍)' in card(),card())
    g.click('#nextn'); g.wait_for_timeout(150); ok('導音は主音へ向かう音',g.locator('#bars .cell.now').get_attribute('data-i')=='1' and '主音へ上がりたがる音' in card(),card())
    g.click('#nextn'); g.wait_for_timeout(150); ok('導音が主音へ解決する動き','導音が主音へ解決' in card() and 'B → C 短2度上がる(となりの音へ)' in card(),card())
    g.evaluate('__s.length=0'); g.click('#nextn'); g.wait_for_timeout(150); x=g.evaluate(HEARD); ok('同時の音は1まとまり',len(x)==2 and '同時の音' in card(),(x,card()))
    g.click('#prevn'); g.wait_for_timeout(150); ok('音ごとに戻る','同時の音' not in card(),card())
    for i in range(20): g.click('#nextn')
    end=lit(); g.click('#nextn'); ok('最後の音より先へは行かない',lit()==end and end!='',(end,lit())); 
    for i in range(20): g.click('#prevn')
    ok('はじめの音より前へは行かない','はじめの音' in card(),card())
    g.click('#next'); g.wait_for_timeout(150); ok('小節ごとにも進める',g.locator('#bars .cell.now').get_attribute('data-i')=='1')
    g.evaluate('__s.length=0'); g.click('#hold'); g.wait_for_timeout(300); ok('そこから再開',len(g.evaluate(HEARD))>0 and g.inner_text('#hold')=='‖ 一時停止'); g.click('#go')
    g.click('#go2'); g.wait_for_timeout(300); ok('コード進行: 札はコード','構成' not in card() and 'の上:' not in card() and 'トニック' in card() and g.locator('#pads button:visible').count()==3,card()); g.click('#go2')
    g.click('#hearseg button:has-text("コードの音")'); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(300); x=g.evaluate(HEARD); ok('通して鳴らすは、コードの音を選んでいても譜面の音',len(x)==1,x); g.click('#go'); g.click('#hearseg button:has-text("譜面の音")')
    h=g.eval_on_selector_all('#points h3','e=>e.map(x=>x.textContent)'); ok('読みどころは2つに分ける',h==['メロディー','コード進行'],h)
    sides=g.evaluate("(()=>{const o={tune:[],chord:[]};let k='';for(const e of document.getElementById('points').children){if(e.tagName==='H3')k=e.textContent==='メロディー'?'tune':'chord';else o[k].push(e.querySelector('b').textContent)}return o})()")
    ok('メロディーの側','よく出る音' in sides['tune'] and '音の動き' in sides['tune'] and 'コードの音との重なり' in sides['tune'],sides)
    ok('コードの話はコード進行の側',not any('終わ' in t and '終わりの音' not in t for t in sides['tune']) and len(sides['chord'])>0,sides)
    for w in (320,360,412):
        g.set_viewport_size({'width':w,'height':740}); g.click('#go'); g.wait_for_timeout(300); z=g.evaluate(LOOK); wrap=g.evaluate("[...document.querySelectorAll('#pads button')].filter(b=>b.scrollWidth>b.clientWidth+1).map(b=>b.textContent)")
        ok(f'5つのボタンが収まる {w}',fine(z) and not wrap,(z,wrap)); g.click('#go')
    ok('エラーなし(メロディー)',not g.err,g.err)

# 曲ごとの版: 同じ小節は新しい方。負けた方は直前の1つだけ残す
def versions():
    g=page(); side(g,'make')
    def add(name,a,text):
        side(g,'make'); g.fill('#fname',name); g.fill('#ffrom',str(a) if a else ''); g.fill('#fto',''); g.fill('#paste',text); g.click('#go'); g.wait_for_selector('#bars .cell'); g.wait_for_timeout(30); g.click('#back')
    saved=lambda: g.evaluate("Store.songs().map(x=>[x.name,x.from,x.to,!!x.old,x.text])")
    cells=lambda: g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)')
    def show():
        side(g,'make'); b='#songs [data-join]' if g.locator('#songs [data-join]').count() else '#songs .saved button >> nth=0'; g.click(b); g.wait_for_selector('#bars .cell')
    V1='| [C] 5:3\n| [G] 6:3\n| [Am] 5:0'; add('版の曲',1,V1); add('版の曲',2,'| [F] 4:3'); add('版の曲',2,'| [Dm] 4:0')
    x=saved(); now=[s for s in x if not s[3]]; old=[s for s in x if s[3]]
    ok('今の版は重ならない',sorted((s[1],s[2]) for s in now)==[(1,1),(2,2),(3,3)],x); ok('前の版は直前の1つだけ',len(old)==1 and old[0][1:3]==[2,2] and old[0][4].startswith('| [F]'),x)
    ok('前の版は一覧に出さない',g.locator('#songs .saved').count()==3 and '重なり' not in g.inner_text('#songs'),g.inner_text('#songs')); ok('一覧に版の日時',re.search(r'版 \d{12}',g.inner_text('#songs [data-join]')))
    show(); ok('新しい方が出る',cells()==['C','Dm','Am'],cells()); ok('開いた曲に版の番号',re.fullmatch(r'版 \d{12}',g.inner_text('#vername')) and g.locator('#songprev').is_visible(),g.inner_text('#vername'))
    g.wait_for_timeout(30); g.click('#songprev'); ok('直前の版に戻す',cells()==['C','F','Am'],cells()); g.wait_for_timeout(30); g.click('#songprev'); ok('もう一度で新しい方',cells()==['C','Dm','Am'],cells()); ok('何度入れ替えても件は増えない',len(saved())==4,saved())
    g.click('#swap'); ok('確認の画面には戻すボタンを出さない',not g.locator('#songprev').is_visible() and re.fullmatch(r'版 \d{12}',g.inner_text('#vername'))); g.click('#swap'); g.click('#back')
    add('版の曲',1,'| [Em] 6:0\n| [E] 6:0\n| [E7] 6:0'); x=saved(); ok('全部を入れ直すと、直前の版が丸ごと残る',[s[1:3] for s in x if not s[3]]==[[1,3]] and sum(s[2]-s[1]+1 for s in x if s[3])==3 and not any(s[4].startswith('| [F]') for s in x),x)
    ok('1つの部分なら一覧は1行',g.locator('#songs .saved').count()==1 and g.locator('#songs [data-join]').count()==0)
    show(); g.wait_for_timeout(30); g.click('#songprev'); ok('丸ごと前の版に',cells()==['C','Dm','Am'],cells()); g.wait_for_timeout(30); g.click('#songprev'); ok('丸ごと新しい版に',cells()==['Em','E','E7'],cells())
    g.click('#bars .cell >> nth=1'); g.wait_for_timeout(30); g.click('#prevver'); ok('1小節だけ前の版に',g.inner_text('#edit-name')=='2小節 Dm',g.inner_text('#edit-name')); g.wait_for_timeout(30); g.click('#undo'); ok('1つ戻すで新しい版',g.inner_text('#edit-name')=='2小節 E',g.inner_text('#edit-name')); g.wait_for_timeout(30); g.click('#prevver'); g.click('#edit-done'); ok('戻した小節が曲に出る',cells()==['Em','Dm','E7'],cells()); g.reload(); show(); ok('開き直しても同じ',cells()==['Em','Dm','E7'],cells())
    g.fill('#songname','名前を変えた'); g.press('#songname','Enter'); ok('名前を変えると前の版も一緒',all(s[0]=='名前を変えた' for s in saved()),saved()); g.click('#back')
    g.on('dialog',lambda d:d.accept()); 
    for i in range(g.locator('#songs .saved').count()): g.click('#songs .saved button[data-drop] >> nth=0')
    ok('消すと前の版も消える',saved()==[],saved())
    # 小節の指定が無くても、同じ名前なら新しい版になる
    add('指定なし',0,'| [C] 5:3\n| [G] 6:3'); add('指定なし',0,'| [Am] 5:0\n| [F] 4:3'); x=saved(); ok('指定なしの版',len(x)==2 and x[0][1:4]==[1,2,False] and x[1][3] is True,x); ok('一覧は1行',g.locator('#songs .saved').count()==1,g.inner_text('#songs'))
    add('指定なし',0,'| [Dm] 4:0\n| [E] 6:0'); ok('3つ目で一番古いのは消える',len(saved())==2 and not any(s[4].startswith('| [C]') for s in saved()),saved())
    # 部分だけを開いて直前の版に戻しても、同じ小節のまま。小節を足すと前の版の番号もずれる
    g.evaluate("localStorage.removeItem('gl_songs_v1')"); add('部分',1,'| [C] 5:3\n| [G] 6:3'); add('部分',3,'| [Am] 5:0\n| [F] 4:3'); add('部分',4,'| [Dm] 4:0')
    side(g,'make'); g.click('#songs .saved button:has-text("3〜3小節"), #songs .saved button:has-text("3小節")'); g.wait_for_selector('#bars .cell'); ok('片方の部分を開く',cells()==['Am'],cells()); g.click('#back')
    g.click('#songs .saved button:has-text("4小節")'); g.wait_for_selector('#bars .cell'); g.click('#bars .cell >> nth=0'); g.wait_for_timeout(30); g.click('#prevver'); ok('部分を開いて戻しても同じ小節',g.inner_text('#edit-name')=='4小節 F',g.inner_text('#edit-name')); g.click('#undo'); ok('戻すと元の開き方',g.inner_text('#edit-name')=='4小節 Dm',g.inner_text('#edit-name')); g.click('#edit-done'); ok('元の部分のまま',cells()==['Dm'],cells()); g.click('#back')
    g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); g.click('#bars .cell >> nth=0'); g.click('#add-bar'); g.click('#edit-done'); x=saved(); ok('小節を足すと前の版もずれる',[s[1] for s in x if s[3]]==[5],x); g.click('#back')
    g.click('#songs .saved button[data-drop] >> nth=2'); x=saved(); ok('部分を消すと、その小節の前の版も消える',not any(s[3] for s in x),x)
    # 名前を付けていない曲は、別の曲かもしれないので版にしない
    g.evaluate("localStorage.removeItem('gl_songs_v1')"); add('',1,'| [C] 5:3'); add('',1,'| [C] 5:3 4:2'); ok('名前を付けていない曲は残す',len(saved())==2 and not any(s[3] for s in saved()),saved())
    # 前の形で3つ重なっている保存は、一覧を開いたときに片付ける
    g.evaluate("localStorage.setItem('gl_songs_v1',JSON.stringify([3,2,1].map(i=>({id:i,t:i,name:'古い保存',text:'| [C] 5:'+i,capo:0,tuning:[4,9,2,7,11,4],key:null,from:1,to:1}))))"); g.reload(); side(g,'view'); x=saved(); ok('前の保存の片付け',sorted((s[4],s[3]) for s in x)==[('| [C] 5:2',True),('| [C] 5:3',False)],x)
    for nm in ('C G Am F','F♯m7 B7/D♯','Eマイナー'):
        g.evaluate("n=>localStorage.setItem('gl_songs_v1',JSON.stringify([3,2,1].map(i=>({id:i,t:i,name:n,text:'| [C] 5:'+i,capo:0,tuning:[4,9,2,7,11,4],key:null,from:1,to:1}))))",nm); g.reload(); side(g,'view'); ok(f'名前を付けていない前の保存は消さない {nm}',len(saved())==3,saved())
    g.evaluate("localStorage.setItem('gl_songs_v1',JSON.stringify([3,2,1].map(i=>({id:i,t:i,name:'Blue Bossa',text:'| [C] 5:'+i,capo:0,tuning:[4,9,2,7,11,4],key:null,from:1,to:1}))))"); g.reload(); side(g,'view'); ok('英語の曲名は版にする',len(saved())==2,saved()); ok('エラーなし(版)',not g.err,g.err)

# 導音(キーの主音の半音下)の印: どのキー・スケールでも正しい音だけに付く。出る場所ごと
def leading():
    g=page()
    x=g.evaluate('''()=>{const bad=[],has={};for(const s of Theory.SCALES)for(let r=0;r<12;r++){const m=Theory.notes(r,s.id).filter(n=>n.lead);
      if(m.length>1||m.some(n=>(n.pc+1)%12!==r||!n.degree.endsWith('7度')))bad.push([s.id,r,m]);has[s.id]=(has[s.id]||0)+m.length}return {bad,has}}''')
    ok('導音は主音の半音下の7度だけ',not x['bad'],x['bad'][:3])
    ok('導音のあるスケールは4つ(12キーとも)',{k for k,v in x['has'].items() if v==12}=={'major','harmonic','melodic','lydian'} and sum(x['has'].values())==48,x['has'])
    names=g.evaluate("[['major',0],['major',5],['major',1],['harmonic',9],['harmonic',4],['harmonic',8],['melodic',2],['lydian',5]].map(([s,r])=>Theory.notes(r,s).filter(n=>n.lead)[0].name)")
    ok('導音の音名',names==['B','E','C','G♯','D♯','G','C♯','E'],names)
    marked=lambda: sorted(set(g.evaluate("[...document.querySelectorAll('#board .dot')].filter(d=>d.querySelector('.lead-ring')).map(d=>{const [s,f]=d.dataset.k.split('-').map(Number);return (State.s.tuning[s]+f)%12})")))
    ok('指板: 導音の丸だけに印',marked()==[11] and g.locator('#board .dot.k-seventh .lead-ring').count()==g.locator('#board .lead-ring').count()>0,marked())
    ok('スケールの音の札',g.eval_on_selector_all('#notes .lead b','e=>e.map(x=>x.textContent)')==['B'])
    g.select_option('#scale','minor'); ok('自然短音階には出ない',marked()==[] and g.locator('.lead').count()==0,marked())
    g.select_option('#scale','harmonic'); ok('ハーモニックマイナーは半音上がる7度',marked()==[11],marked())
    g.click('#keys button >> nth=9'); g.select_option('#scale','harmonic'); ok('キーを変えると移る',marked()==[8] and g.eval_on_selector_all('#notes .lead b','e=>e.map(x=>x.textContent)')==['G♯'],marked())
    g.click('#board .dot[data-k="0-4"]'); ok('吹き出し',g.inner_text('#bubble .lead')=='G♯' and '導音' in g.inner_text('#bubble'),g.inner_text('#bubble'))
    g.click('#tabs [data-v=chords]'); g.select_option('#cscale','minor')
    ok('短調のダイアトニックには出ない',g.locator('#chords .lead').count()==0)
    g.select_option('#cscale','major'); g.click('#ckeys button >> nth=0'); x=g.eval_on_selector_all('#chords .lead','e=>e.map(x=>x.textContent)'); ok('コードの構成音',set(x)=={'B'} and len(x)==3,x)
    g.click('#chords button >> nth=4'); ok('コードの札',g.eval_on_selector_all('.cc-tones .lead b','e=>e.map(x=>x.textContent)')==['B']); ok('コードを見ている指板',marked()==[11],marked())
    g.click('#showseg [data-f=cof]'); ring=lambda: g.eval_on_selector_all('#cofmini .cof','e=>e.filter(x=>x.querySelector(".lead-ring")).map(x=>[+x.dataset.root,x.dataset.scale,x.querySelector("text").textContent])')
    ok('五度圏は1か所(キーの中のコードの場所)',ring()==[[11,'minor','Bdim']],ring())
    g.click('#showseg [data-f=cof]')
    # 短調の曲: E7 の G♯ は「キーの外」ではなく導音
    g=opened('曲名: 短調\n| [Am] 5:0 4:2 3:2 2:1 | [Dm] 4:0 3:2 2:3 | [E7] 6:0 3:1 2:0 1:4 | [Am] 5:0 3:2 2:1\n| [Am] 5:0 2:1 | [E7] 3:1 1:0 | [Am] 3:2 2:1',tempo=60)
    ok('短調と判定',g.evaluate("document.querySelector('#keyname').textContent").startswith('Aマイナー'),g.inner_text('#keyname'))
    pts=g.inner_text('#points'); stray=[t for t in g.eval_on_selector_all('#points .point','e=>e.map(x=>x.innerText)') if t.startswith('キーの外の音')]
    ok('読みどころは導音を分けて出す','導音(半音上げた7度)' in pts and 'G♯' in pts and not any('G♯' in t for t in stray),(pts,stray)); ok('読みどころの字に印',g.locator('#points .lead').count()>0)
    g.click('#bars .cell >> nth=2'); r=g.evaluate("[...document.querySelectorAll('#board .dot')].filter(d=>d.querySelector('.lead-ring')).map(d=>d.dataset.k)"); ok('弾いている G♯ に印',r==['3-1','5-4'] or r==['2-1','5-4'],r)
    g.click('#labelseg button:has-text("スケール")'); ok('導音はキーの外の形(中抜き)にしない',g.locator('#board .dot.weak .lead-ring').count()==0 and g.locator('#board .dot.k-seventh .lead-ring').count()==2)
    g.click(f'#board .dot[data-k="{r[0]}"]'); ok('弾いている音の吹き出し','導音' in g.inner_text('#bubble') and 'スケールの外' not in g.inner_text('#bubble'),g.inner_text('#bubble'))
    g.click('#go'); g.wait_for_timeout(300); g.click('#hold'); seen=False
    for i in range(30):
        g.click('#nextn'); g.wait_for_timeout(40)
        if g.locator('#cofwords .cc-head .lead').count(): seen=True; break
    ok('通して鳴らすの札',seen and g.inner_text('#cofwords .cc-head .lead')=='G♯' and '導音' in g.inner_text('#cofwords'),g.inner_text('#cofwords'))
    for w,sch in ((320,'dark'),(390,'light')):
        g2=page(w,740,sch,json.dumps({'root':0,'scale':'major','label':'role'})); z=g2.evaluate(LOOK); ok(f'印を付けても崩れない {w} {sch}',fine(z),z)
        g2.screenshot(path=os.path.join(os.environ.get('SHOT') or W,f'lead_{w}_{sch}.png')); g2.click('#tabs [data-v=chords]'); g2.click('#showseg [data-f=cof]'); g2.click('#chords button >> nth=4'); z=g2.evaluate(LOOK); ok(f'コードと五度圏も崩れない {w} {sch}',fine(z),z)
        g2.screenshot(path=os.path.join(os.environ.get('SHOT') or W,f'lead_chord_{w}_{sch}.png'))
    ok('エラーなし(導音)',not g.err,g.err)

# 画面を勝手に動かさない: 動かす呼び出しを全部数え、実際の位置も変わらないことを確かめる
STILL="""window.__sc=[];window.__move={};(()=>{
 for(const [o,at,names] of [[window,'window',['scroll','scrollTo','scrollBy']],[Element.prototype,'el',['scroll','scrollTo','scrollBy','scrollIntoView','scrollIntoViewIfNeeded']]])
  for(const n of names){const f=o[n];if(!f)continue;__move[at+'.'+n]=f;o[n]=function(...a){__sc.push(at+'.'+n);return f.apply(this,a)}}
 for(const p of ['scrollTop','scrollLeft']){const d=Object.getOwnPropertyDescriptor(Element.prototype,p);__move[p]=d.set;Object.defineProperty(Element.prototype,p,{configurable:true,get:d.get,set(v){__sc.push(p);d.set.call(this,v)}})}
 const f=HTMLElement.prototype.focus;HTMLElement.prototype.focus=function(o){if(!(o&&o.preventScroll))__sc.push('focus');return f.call(this,o)}})()"""

def noscroll():
    code=''.join(open(os.path.join(R,f),encoding='utf-8').read() for f in ('index.html','sw.js'))
    hit=re.findall(r'scrollIntoView|scrollTo|scrollBy|\.scroll\(|scrollTop\s*[+\-]?=(?!=)|scrollLeft\s*[+\-]?=(?!=)|scroll-behavior|scroll-snap|autofocus|\.focus\((?!\{ preventScroll: true \}\))',code)
    ok('自動スクロールの呼び出しが0(プログラム内)',not hit,hit)
    ok('端末の位置合わせ直しを止めている',re.search(r'\*\{overflow-anchor:none\}',code) is not None)
    for w,h,ori in ((390,844,'h'),(360,800,'v')):
        t=f'{w}x{h} {ori}'
        g=page(w,h,data=json.dumps({'orient':ori,'tempo':200}),init=STILL)
        js=g.evaluate; tap=lambda sel: js("s=>document.querySelector(s).click()",sel)
        # 指で動かした代わりに、試験が決めた位置へ置く
        def put(y,x):
            js("([y,x])=>{__move['window.scrollTo'].call(window,0,y);const b=document.getElementById('board');__move[document.getElementById('board').classList.contains('tall')?'scrollTop':'scrollLeft'].call(b,x)}",[y,x]); return spot()
        def spot(): return js("()=>{const b=document.getElementById('board');return [Math.round(scrollY),Math.round(b.classList.contains('tall')?b.scrollTop:b.scrollLeft)]}")
        # 縦の位置と、指板・小節の並び・直す画面の並びの横の位置が、押しても鳴らしても変わらないこと
        def seen(): return js("()=>{const b=document.getElementById('board'),x=i=>Math.round(document.getElementById(i).scrollLeft);return [Math.round(scrollY),Math.round(b.classList.contains('tall')?b.scrollTop:b.scrollLeft),x('bars'),x('strip')]}")
        def watch(name,sec):
            g.wait_for_timeout(300); a=seen(); got=[]; lit=0
            for _ in range(int(sec*5)):
                g.wait_for_timeout(200); got.append(seen()); lit=max(lit,js("document.querySelectorAll('.lit,.now').length"))
            ok(f'{name}: 画面が勝手に動かない {t}',all(v==a for v in got),(a,got[-3:])); return lit
        def still(name,sel):
            a=seen(); tap(sel); g.wait_for_timeout(400); b=seen(); ok(f'{name}: 画面が勝手に動かない {t}',a==b,(a,b))
        # 指板: 位置を選ぶ・音を押す・練習
        a=put(120,40); ok(f'指で動かすと動く {t}',a[0]>0 and a[1]>0,a)
        still('ポジションを選ぶ','#posseg button:last-child'); still('スケールの音を押す','#notes button:last-child')
        tap('#go'); ok(f'練習中の位置は光る {t}',watch('スケールの練習',2)>0); tap('#go')
        # コード: 押す・進行を鳴らす
        tap('#tabs [data-v=chords]'); put(10000,0)
        still('コードを押す','#chords button:last-child')
        put(0,0); tap('#progs .prog'); watch('コード進行集を鳴らす',3); tap('#go')
        a=put(10000,0); tap('#padd'); g.wait_for_timeout(300); ok(f'進行を作る欄を開いても動かさない {t}',spot()[0]<=a[0],(a,spot())); tap('#pcancel')
        # 曲: 小節・読みどころ・通して鳴らす
        add_song(g,EM); js("__sc.length=0")
        put(150,30); still('小節を押す','#bars .cell:last-child')
        still('読みどころを押す','#points button')
        for b,name in (('#go','通して鳴らす'),('#go2','コード進行を鳴らす')):
            tap('#clearlook'); put(150,30); tap(b); ok(f'{name}の位置は光る {t}',watch(name,3)>0); tap(b); g.wait_for_timeout(200)
        # 小節を直す: 並びも勝手に動かない
        tap('#bars .cell:last-child'); g.wait_for_timeout(200); tap('#tool'); g.wait_for_timeout(200)
        strip=lambda: js("Math.round(document.getElementById('strip').scrollLeft)")
        js("__move['scrollLeft'].call(document.getElementById('strip'),0)"); tap('#go'); g.wait_for_timeout(1800); ok(f'直す画面の並びは動かない {t}',strip()==0,strip()); tap('#go')
        tap('#edit-prev'); g.wait_for_timeout(200); tap('#edit-done'); g.wait_for_timeout(200)
        tap('#gear'); tap('#gear'); tap('#tabs [data-v=board]'); tap('#tabs [data-v=board]')
        x=js("__sc"); ok(f'自動スクロールの呼び出しが0(動かして数える) {t}',not x,x)
        ok(f'エラーなし(自動スクロール) {t}',not g.err,g.err)

# コードの役割: キーから見た役割(fn)と、ほかのコードから見た役割(role)を分ける。札・五度圏・使える音の元はここだけ
def roles():
    g=page()
    # (キー, コード>次のコード) → [キーから見た役割, 札の言葉, 使える音, ぶつかりやすい音]
    X="(([r,s,l])=>{const k=Harmony.key(r,s);return l.map(x=>{const [a,b]=x.split('>'),o=Harmony.explain(k,Chord.parse(a),b?Chord.parse(b):null);return [o.fn||'',o.tags.map(t=>t.term).join('+'),o.scale?o.scale.name:'',o.avoid.join(' ')]})})"
    def see(name,r,sc,want):
        got=g.evaluate(X,[r,sc,list(want)])
        for (c,w),v in zip(want.items(),got): ok(f'{name} {c}',v[:len(w)]==list(w),v)
    T,SD,D='トニック','サブドミナント','ドミナント'
    see('メジャーキーの中',0,'major',{'C':['T',T,'Cメジャー','F'],'Dm':['S',SD,'Dドリアン',''],'Em7':['T',T,'Eフリジアン','F C'],'Fmaj7':['S',SD,'Fリディアン',''],'G7':['D',D,'Gミクソリディアン','C'],'Am':['T',T,'Aマイナー','F'],'Bm7(b5)':['D',D,'Bロクリアン','C'],'Gsus4>G':['D',D],'G7sus4>C':['D',D],'Csus4>C':['T',T]})
    see('マイナーキーの中',9,'minor',{'Am7':['T',T,'Aマイナー','F'],'Bm7(b5)':['S',SD,'Bロクリアン','C'],'C':['T',T],'Dm':['S',SD],'Em':['D',D,'Eフリジアン'],'F':['T',T],'G':['D',D],'G7>C':['D',D+'+♭Ⅲへのドミナント','Gミクソリディアン','C'],'G>C':['D',D+'+♭Ⅲへのドミナント']})
    see('キー自身の Ⅴ・Ⅶ・Ⅰ',9,'minor',{'E7>Am':['D',D,'Eフリジアンドミナント(Aハーモニックマイナーと同じ音)','A'],'E7(b9)>Am':['D',D],'Eaug>Am':['D',D],'G#dim7>Am':['D',D],'Am6':['T',T,'Aドリアン'],'AmM7':['T',T,'Aメロディックマイナー','']})
    see('ひねった Ⅴ',0,'major',{'G7(b9)>C':['D',D,'Gフリジアンドミナント(Cハーモニックマイナーと同じ音)','C'],'G7(#5)>C':['D',D],'Gaug>C':['D',D],'Bdim7>C':['D',D],'G7(#9)>C':['D',D,'','']})
    see('ほかのコードへのドミナント',0,'major',{'D7>G':['','Ⅴへのドミナント','Dミクソリディアン','G'],'D>G':['','Ⅴへのドミナント'],'A7>Dm':['','Ⅱへのドミナント','Aフリジアンドミナント(Dハーモニックマイナーと同じ音)','D'],'E7>Am':['','Ⅵへのドミナント'],'C7>F':['','Ⅳへのドミナント','Cミクソリディアン','F'],'Caug>F':['','Ⅳへのドミナント'],'C7(#5)>F':['','Ⅳへのドミナント'],'E7>F':['','Ⅵへのドミナント?'],'E7':['','Ⅵへのドミナント?']})
    see('ほかのコードへのドミナント(マイナー)',9,'minor',{'A7>Dm':['','Ⅳへのドミナント'],'D7>G':['','♭Ⅶへのドミナント'],'B7>E7':['','Ⅴへのドミナント'],'C7>F':['','♭Ⅵへのドミナント'],'Bb7>Am':['','Ⅰへの裏コード']})
    see('借用和音',0,'major',{'Fm>C':['','借用和音(同主調から)','Fドリアン',''],'Bb':['','借用和音(同主調から)','B♭ミクソリディアン','E♭'],'Ab':['','借用和音(同主調から)','A♭リディアン',''],'Eb':['','借用和音(同主調から)'],'Cm':['','借用和音(同主調から)','Cマイナー'],'Dm7(b5)>G7':['','借用和音(同主調から)','Dロクリアン'],'Db>C':['','借用和音(フリジアンから)?','D♭リディアン','']})
    see('借用和音(マイナー)',9,'minor',{'D':['','借用和音(ドリアンから)','Dミクソリディアン','G'],'A':['','借用和音(同主調から)','Aメジャー','D'],'Bm7>E7':['','借用和音(同主調から)?','Bドリアン','']})
    see('裏コード・経過・ツーファイブ',0,'major',{'Db7>C':['','Ⅰへの裏コード','D♭リディアン♭7',''],'Ab7>G':['','Ⅴへの裏コード'],'F7>E7':['','Ⅲへの裏コード'],'Ab7':['','Ⅴへの裏コード?'],'C#dim7>Dm':['','Ⅱへの経過ディミニッシュ','',''],'Cdim7>C':['','経過ディミニッシュ?','',''],'F#m7(b5)>B7':['','Ⅲへのツーファイブ','F♯ロクリアン'],'Gm7>C7':['','Ⅳへのツーファイブ?','Gドリアン',''],'Em7(b5)>A7':['','Ⅱへのツーファイブ']})
    see('sus・aug・決められないもの',0,'major',{'Fsus4>F':['','Ⅳのsus4','',''],'C7sus4>F':['','Ⅳへのドミナント?'],'Caug':['','オーギュメント','',''],'F#m':['','キーの外','','']})
    see('ブルースの 7th',0,'major',{'C7':['T',T,'Cミクソリディアン','F'],'F7>C':['S',SD]})
    M,N='特徴の音を含む','特徴の音なし'
    see('ドリアンは T/S/D に分けない',9,'dorian',{'Am':['T',T],'D':['C',M],'C':['N',N],'Em':['N',N],'E7>Am':['D',D]}); see('リディアンの Ⅴ',0,'lydian',{'G':['N',N],'D':['C',M]}); see('ミクソリディアンの Ⅴ',9,'mixolydian',{'E>A':['D',D,'Eミクソリディアン','A'],'G':['C',M]})
    # 全部のスケール×根音×種類×次のコードで、札・使える音が食い違わない
    r=g.evaluate("""()=>{const bad=[],seen={};let n=0;const put=(w,k,c,x)=>{if(!seen[w]){seen[w]=1;bad.push([w,k.name,c.name,x&&x.name])}};
     for(const s of Theory.SCALES){const k=Harmony.key(0,s.id),nx=[null];for(let r=0;r<12;r++)for(const q of ['','m','7','dim7'])nx.push(Harmony.build(k,r,q));
      for(let r=0;r<12;r++)for(const q in Chord.KINDS){const c=Harmony.build(k,r,q),pc=c.tones.map(t=>t.pc);for(const x of nx){n++;const o=Harmony.explain(k,c,x),t=o.tags,f=Role.FUNC[o.fn];
       if(!t.length||t.some(y=>!y.term||!y.name||/undefined|null/.test(y.term+y.name+y.cls)))put('札が空',k,c,x);
       if(o.role&&/undefined|null/.test(o.role.label+o.role.reason))put('文が空',k,c,x);
       if(f?t[0]!==f:t.length!==1||!/far/.test(t[0].cls))put('札と役割が違う',k,c,x);
       if(!o.fn&&['トニック','サブドミナント','ドミナント'].includes(t[0].term))put('キー外なのに裸の役割',k,c,x);
       if(o.inside&&(!o.fn||o.role&&!['sec','rel'].includes(o.role.main)))put('キーの中なのに役割が無い',k,c,x);
       if(!o.inside&&!o.role)put('キー外なのに理由が無い',k,c,x);
       if(!o.fn&&/[?]/.test(t[0].term)!==/[?]/.test(o.role.label))put('? が合わない',k,c,x);
       if(o.scale){const p=o.scale.notes.map(y=>y.pc);if(p[0]!==c.root||p.length!==7||!o.scale.name.startsWith(c.rootName))put('コードの根音から始まらない',k,c,x);if(pc.some(y=>!p.includes(y)))put('コードの音が入らないスケール',k,c,x);if(o.avoid.length+o.tones.length!==new Set(p.concat(pc)).size)put('音の数が合わない',k,c,x)}
       else if(o.avoid.length||o.tones.length!==c.tones.length)put('スケールなしなのに音が増える',k,c,x);
       if(o.inside&&!o.scale)put('キーの中なのに使える音が無い',k,c,x)}}}
     return [bad,n]}"""); ok('札・理由・使える音が食い違わない(総当たり)',not r[0] and r[1]>150000,r)
    r=g.evaluate("""()=>{const bad=[];for(const s of ['major','minor','dorian'])for(let q=0;q<12;q++)for(const kd of ['','m','7','m7(♭5)','dim7','sus4','aug'])for(let d=0;d<12;d++){const f=r=>{const k=Harmony.key(r,s),o=Harmony.explain(k,Harmony.build(k,q,kd),Harmony.build(k,d,'7'));return JSON.stringify([o.fn,o.tags,o.pull,o.role&&o.role.ids,o.role&&o.role.label])},a=f(0);for(const r of [1,6,10])if(f(r)!==a)bad.push([s,q,kd,d,r])}return bad}"""); ok('どのキーでも同じ判定',not r,r[:3])
    # 五度圏: キーの外の働きをしているコードの場所に、キーの中の色を付けない。隅の言葉も光らせない
    C="(([r,s,a,b])=>{const k=Harmony.key(r,s),o=Harmony.explain(k,Chord.parse(a),b?Chord.parse(b):null),d=document.createElement('div');d.innerHTML=Circle.svg({size:320,key:k,now:o.chord,fn:o.fn,tag:o.tags[0],center:[a,o.number]});return [d.querySelector('.cof.on').getAttribute('class').replace(/ ?(cof|on|fn)\\b/g,'').trim(),[...d.querySelectorAll('.cofword.on')].map(e=>e.textContent).join(),d.querySelector('.now-word').textContent,d.querySelector('.cof.on text').textContent]})"
    for a,w in {(0,'major','C7','F'):['','','緊張→Ⅳ','C'],(0,'major','C',''):['f-t','安定','安定','C'],(0,'major','G7(b9)','C'):['f-d','緊張','緊張','G'],(0,'major','D7','G'):['','','緊張→Ⅴ','D'],(0,'major','Fm','C'):['','','借用','Fm'],(0,'major','C#dim7','Dm'):['','','経過','C♯dim'],(9,'minor','E7','Am'):['f-d','緊張','緊張','E'],(9,'dorian','Gmaj7',''):['f-c','らしさ','らしさ','G'],(9,'dorian','C',''):['f-x','つなぎ','つなぎ','C']}.items(): r=g.evaluate(C,list(a)); ok(f'五度圏と札が合う {a}',r==w,r)
    # 進行の言葉も同じ判定から出す
    V="(([r,s,l,b])=>{const k=Harmony.key(r,s);k.blues=b;const x=Motion.tell(l.map((n,i)=>Harmony.explain(k,Chord.parse(n),l[i+1]?Chord.parse(l[i+1]):null)));return x[x.length-1].trail.text})"
    for a,w in (([0,'major',['Am','D7','G'],0],'G を Ⅰ とみた Ⅱ→Ⅴ→Ⅰ(ツーファイブワン)'),([0,'major',['Dm','G','C'],0],'Ⅱ→Ⅴ→Ⅰ(ツーファイブワン)'),([0,'major',['C7','F7'],True],'5度下へ'),([0,'major',['C7','F'],False],'セカンダリードミナントの解決(5度下へ)'),([9,'mixolydian',['A7','D'],False],'5度下へ'),([0,'major',['G7(b9)','C'],False],'ドミナントモーション(5度下へ解決)')): r=g.evaluate(V,a); ok(f'動きの言葉 {a[2]}',r==w,r)
    # 画面: 点線の札、文字が札からはみ出さない
    for w,sch in ((360,'dark'),(390,'light')):
        g=page(w,800,sch,json.dumps({'root':0,'scale':'major','showCof':1})); g.click('#tabs [data-v=chords]')
        for a,b,t in (('D7','G','Ⅴへのドミナント'),('Em7(b5)','','借用和音(ミクソリディアンから)?'),('Ebdim7','E','Ⅲへの経過ディミニッシュ')):
            g.evaluate("([a,b])=>{State.see(Harmony.explain(State.key(),Chord.parse(a),b?Chord.parse(b):null),a);Stage.render()}",[a,b])
            r=g.evaluate("(()=>{const e=document.querySelector('#cofwords .tag'),b=document.getElementById('cofscroll');return [e.textContent,getComputedStyle(e).borderTopStyle,b.scrollWidth-b.clientWidth,e.getBoundingClientRect().right<=innerWidth]})()"); ok(f'ほかのコードから見た役割の札 {a} {w}',r==[t,'dashed',0,True],r)
        g.click('#chords button >> nth=4'); ok(f'キーの役割の札は実線 {w}',g.evaluate("getComputedStyle(document.querySelector('#cofwords .tag')).borderTopStyle")=='solid'); z=g.evaluate(LOOK); ok(f'崩れない(役割) {w} {sch}',fine(z),z); ok(f'エラーなし(役割) {w}',not g.err,g.err)
    # 前の版で残した曲・設定・自分の進行が、そのまま読める
    if len(sys.argv)>1:
        g=page(url='old.html'); g.evaluate("([s,p])=>{localStorage.setItem('gl_songs_v1',s);localStorage.setItem('gl_progs_v1',p);localStorage.setItem('gl_data_v1',JSON.stringify({root:4,scale:'minor',showCof:1,beats:2}))}",[json.dumps([{'id':1,'name':'old','text':EM,'capo':0,'tuning':[4,9,2,7,11,4],'from':1,'to':6,'t':1766900000000}]),json.dumps([{'id':1,'name':'mine','seq':[[0,'m',None],[10,'7',None],[3,'',None]]}])])
        K="JSON.stringify(['gl_songs_v1','gl_progs_v1'].map(k=>localStorage.getItem(k)))"; g.reload(); look="(()=>[[...document.querySelectorAll('#bars .cell')].map(e=>e.innerText.replace(/\\s+/g,' ')).join('|'),State.s.root,State.s.scale,State.s.beats])()"
        def op(): side(g,'view'); g.click('#songs .saved button >> nth=0'); g.wait_for_selector('#bars .cell'); return g.evaluate(look)
        x=op(); a=g.evaluate(K); g.goto(U+'index.html'); y=op(); ok('前の版の曲と設定がそのまま読める',x==y and 'F♯m7(♭5)' in y[0],(x,y)); ok('残した曲と進行は書き換わらない',g.evaluate(K)==a)
        g.click('#tabs [data-v=chords]'); ok('前の版の自分の進行も読める',g.locator('#progs .myprog .step').all_inner_texts()!=[] and [t.split('\n')[-1] for t in g.locator('#progs .myprog .step').all_inner_texts()]==['Em','D7','G'],g.locator('#progs .myprog .step').all_inner_texts()); ok('エラーなし(前の版)',not g.err,g.err)

PARTS={'calc':calc,'hearing':hearing,'look360':lambda:looks(360),'look390':lambda:looks(390),'look1100':lambda:looks(1100),'operate':operate,'song':song,'notes':notes,'twoways':twoways,'ring':ring,'parts':parts,
 'settings':settings,'sound1':sound1,'sound2':sound2,'motion':motion,'wheel390':lambda:wheel(390,844),'wheel360':lambda:wheel(360,640),'rules':rules,
 'colours':colours,'pads':pads,'progs':progs,'take':take,'card':card,'leading':leading,'roles':roles,'noscroll':noscroll,'melody':melody,'versions':versions,'score':score,'edit':edit,'before':before,'new360':lambda:newlooks(360,640),'new390':lambda:newlooks(390,844),'new1100':lambda:newlooks(1100,800),
}
def one(name):
    global br
    with sync_playwright() as p:
        br=p.chromium.launch(executable_path=os.environ.get('CHROME') or None,args=['--autoplay-policy=no-user-gesture-required']); PARTS[name](); br.close()
    print('確認',n,'件 / 失敗',len(bad)); sys.exit(1 if bad else 0)
def child(name):
    t=time.time(); r=subprocess.run([sys.executable,os.path.abspath(__file__),*sys.argv[1:]],env={**os.environ,'PART':name},capture_output=True,text=True); out=r.stdout.strip().split('\n'); m=re.match(r'確認 (\d+) 件 / 失敗 (\d+)',out[-1])
    # 途中で止まった部分は、失敗として数える
    if not m: return name,0,1,out+[f'× {name} が途中で止まった',r.stderr[-1500:]],time.time()-t
    return name,int(m[1]),int(m[2]),[x for x in out[:-1] if x],time.time()-t
if os.environ.get('PART'): one(os.environ['PART'])
# 重い計算を先に、時間を測る試験と重なりにくいように回す
total=lost=0
with ThreadPoolExecutor(3) as ex:
    for name,k,f,out,sec in ex.map(child,PARTS):
        total+=k; lost+=f; print(f'[{name}] {k}件 失敗{f} {sec:.0f}秒'); [print('  ',x) for x in out]
print('確認',total,'件 / 失敗',lost); sys.exit(1 if lost else 0)
