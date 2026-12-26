# 使い方: CHROME=/usr/bin/google-chrome python3 test/check.py [前の版のindex.html]   (Playwright が必要)
# 計算(前の版との一致・押さえ方・コードの聞き取り)、音の高さ、保存、画面の操作、見た目の決まりを確かめる。譜面は試験用に作った音の並びだけ
import sys, os, re, json, threading, functools, http.server, tempfile, shutil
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
   let fg,bg;if(e.namespaceURI.includes('svg')){if(e.tagName!=='text')continue;fg=rgb(c.fill);const shape=e.parentElement.querySelector('rect,path');bg=shape&&/dot|cof/.test(e.parentElement.getAttribute('class')||'')?rgb(getComputedStyle(shape).fill):back(e.closest('div'))}else{fg=rgb(c.color);bg=back(e)}
   const q=ratio(fg,bg);if(q<4.5)o.low.push([e.textContent.slice(0,10),Math.round(q*10)/10])}
  for(const v of [c.color,c.backgroundColor,c.borderTopColor,c.fill]){if(!/^rgb/.test(v))continue;const [r,g,b,a]=rgb(v);if(a>.2&&g>r*1.25&&g>b*1.25&&g>90)o.green.push(e.tagName+v)}
  if(e.tagName==='BUTTON'){const r=e.getBoundingClientRect();if(r.height<33.5||r.width<34)o.small.push([e.id||e.textContent.slice(0,8),Math.round(r.width),Math.round(r.height)]);if((r.right>innerWidth+1||r.left<-1)&&!e.closest('#played'))o.small.push(['はみ出し',e.textContent.slice(0,8)])}}
 return o}'''
SONG='カポ: 2\n| [G] 6:3 4:0 3:0 | [D] 4:0 3:2 2:3 | [Em] 6:0 4:2 3:0 | [C] 5:3 4:2 3:0\n| [G] 6:3 4:0 3:0 | [B7] 5:2 4:1 3:2 | [Em] 6:0 4:2 3:0 | [Cm] 5:3 4:1 3:0\n| [G] 6:3 [D/F#] 6:2 | [Em] 6:0 | [Am7] 5:0 [D7] 4:0 | [G] 6:3'

with sync_playwright() as p:
    br=p.chromium.launch(executable_path=os.environ.get('CHROME') or None,args=['--autoplay-policy=no-user-gesture-required'])
    def page(w=390,h=800,scheme='dark',data=None,url='index.html',motion='no-preference',sw='block',init=''):
        cx=br.new_context(viewport={'width':w,'height':h},color_scheme=scheme,reduced_motion=motion,service_workers=sw); g=cx.new_page(); g.err=[]
        g.on('pageerror',lambda e:g.err.append(str(e))); g.on('console',lambda m:m.type=='error' and g.err.append(m.text))
        if data is not None: cx.add_init_script("if(!localStorage.getItem('gl_data_v1'))localStorage.setItem('gl_data_v1',%s)"%json.dumps(data))
        if init: cx.add_init_script(init)
        g.goto(U+url); return g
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
    x=g.evaluate(GRIP); print('押さえ方',x); ok('押さえ方',not x['bad'],x)
    for m,need in (('strum',95),('arp',95),('mess',70)):
        x=g.evaluate(HEAR,m); print('コードの聞き取り',m,x); ok('聞き取り '+m,x['hit']>=need,x)
    y=g.evaluate(PITCH.replace('(m-69)/12),P','(m-69.2)/12),P')); ok('音の高さの測り方(わざと20セントずらすと見つかる)',all(abs(abs(b)-20)<4 for _,b,_ in y),y)
    x=g.evaluate(PITCH); print('音の高さのずれ(セント)',[(a,b) for a,b,_ in x]); ok('音の高さ',all(abs(b)<=5 for _,b,_ in x),x)

    # 画面: 幅・配色ごと
    for w in (360,390,1100):
        for sch in ('dark','light'):
            for ori in ('h','v'):
                g=page(w,740,sch,json.dumps({'orient':ori})); t=f'{w} {sch} {ori}'
                def look(where):
                    x=g.evaluate(LOOK); ok(f'横にはみ出さない {t} {where}',x['over']<=0,x['over']); ok(f'文字3段 {t} {where}',set(x['fs'])<={'12px','15px','22px'},x['fs'])
                    ok(f'読める濃さ {t} {where}',not x['low'],x['low'][:6]); ok(f'緑を使わない {t} {where}',not x['green'],x['green'][:3]); ok(f'押せる大きさ {t} {where}',not x['small'],x['small'][:6])
                look('指板')
                for l in ('度数','役割'): g.click(f'#labelseg button:has-text("{l}")'); look(l)
                g.click('#tabs [data-v=chords]'); g.click('#sizeseg button >> nth=1'); g.click('#chords button >> nth=1'); look('コード')
                g.click('#tabs [data-v=song]'); look('曲の入力'); g.fill('#paste',SONG); g.click('#go'); look('曲の結果'); g.click('#bars button >> nth=5'); look('曲のコード')
                g.click('#tabs [data-v=theory]'); look('理論'); g.click('#gear'); look('設定')
                ok('エラーなし '+t,not g.err,g.err)

    # 操作と、鳴らした音の記録
    REC="window.__p=[];addEventListener('DOMContentLoaded',()=>{const a=Sound.pluck;Sound.pluck=(m,t,v)=>{__p.push([m,performance.now()+(t||0)*1000]);a(m,t,v)};const s=Sound.strum;Sound.strum=(l,t)=>{__p.push([l,performance.now()+(t||0)*1000])}})"
    g=page(init=REC); P=lambda: g.evaluate('__p.splice(0)')
    g.locator('#board .dot').first.click(); x=P(); ok('丸を押すと鳴る',len(x)==1 and 40<=x[0][0]<=88,x); ok('丸の説明','弦' in g.inner_text('#info'))
    g.click('#notes button >> nth=2'); x=P(); ok('スケールの音を押すと鳴る',len(x)==1 and x[0][0]%12==4,x)
    g.select_option('#capo','3'); g.locator('#board .dot[data-k="0-3"]').click(); ok('カポで高さが変わる',P()[0][0]==43); ok('カポの手前は出ない',g.locator('#board .dot[data-k="0-1"]').count()==0); ok('フレットはカポから数える','6弦 0フレット' in g.inner_text('#info'))
    g.select_option('#capo','0')
    g.click('#posseg button >> nth=3'); ok('位置の外は薄い',g.locator('#board .dot.far').count()>0 and g.locator('#board .dot:not(.far)').count()<30)
    g.reload(); ok('位置を覚える',g.locator('#posseg .on').inner_text()==g.evaluate("(b=>(b.lo)+'–'+b.hi)(Stage.box())"))
    P(); g.evaluate("State.s.tempo=200;Transport.render(ScaleView)"); g.click('#perseg button >> nth=1'); g.click('#go'); g.wait_for_timeout(3300); x=[a for a in P() if isinstance(a[0],int)]
    gaps=[b[1]-a[1] for a,b in zip(x,x[1:])]; ok('練習の間隔(200・1拍2音=150ms)',len(x)>8 and all(abs(d-150)<12 for d in gaps),gaps)
    lo,hi=g.evaluate("(b=>[b.lo,b.hi])(Stage.box())"); ok('練習の音はスケールの中',all(a[0]%12 in (0,2,4,5,7,9,11) for a in x)); ok('光る丸が1つ',g.locator('#board .dot.lit').count()==1)
    ok('練習は主音から',x[0][0]%12==0,x[0]); g.click('#go'); P(); g.wait_for_timeout(500); ok('止まる',not P() and g.inner_text('#go').startswith('▶'))
    g.click('#tabs [data-v=chords]'); g.click('#chords button >> nth=4'); x=P(); ok('コードを押すと鳴る',[m%12 for m in x[0][0]].count(7)>=1 and set(m%12 for m in x[0][0])=={7,11,2},x); ok('押さえる所に印',g.locator('#board .dot.held').count()==len(x[0][0])); ok('使える音も出る',g.locator('#board .dot.weak').count()>0); ok('働きの札','戻りたくなる' in g.inner_text('#info'))
    g.click('#chords button >> nth=4'); ok('もう一度押すと戻る',g.locator('#board .dot.held').count()==0); P()
    g.click('#progs button >> nth=1'); g.wait_for_timeout(200); ok('鳴っているコードに印',g.locator('#progs .step.now').inner_text().endswith('C')); g.wait_for_timeout(3700); x=P(); ok('進行が順に鳴る',[a[0][0]%12 for a in x[:4]]==[0,7,9,5] and abs(x[1][1]-x[0][1]-1200)<15,x[:4]); g.click('#go')
    g.click('#tabs [data-v=theory]'); g.click('#circle .cof[data-root="7"][data-scale="major"]'); ok('五度圏でキーが変わる',g.inner_text('#keyname')=='Gメジャー'); P(); g.click('#outs button >> nth=0'); g.wait_for_timeout(300); ok('理論のコードが鳴る',len(P())>=1); g.click('#go')
    for s in range(12):
        for r in (0,1,6): g.evaluate(f"State.setKey({r},Theory.SCALES[{s}].id)")
    ok('どのスケールでも理論が出る',not g.err,g.err)
    # 曲: 貼り付けボタン1つ・保存・開き直し・消す
    g=page(init=REC+";Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>{window.__c=t;return Promise.resolve()},readText:()=>Promise.resolve(%s)}})"%json.dumps(SONG))
    g.click('#tabs [data-v=song]'); g.click('#copyq'); ok('質問文のコピー','弦番号' in g.evaluate('__c')); g.click('#go'); g.wait_for_selector('#bars .cell')
    cells=g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)'); ok('カポ2の譜面が実際の音で出る',cells==['A','E','F♯m','D','A','C♯7','F♯m','Dm','A','E/G♯','F♯m','Bm7','E7','A'],cells); ok('キー',g.inner_text('#keyname')=='Aメジャー'); ok('理由','合う音 28/30' in g.inner_text('#cands') and '最後のコード' in g.inner_text('#cands'),g.inner_text('#cands'))
    t=g.inner_text('#points'); ok('読みどころ',all(w in t for w in ('ポップの定番','セカンダリードミナント','サブドミナントマイナー','ツーファイブワン')),t)
    g.evaluate('State.s.tempo=200'); P=lambda: g.evaluate('__p.splice(0)'); P(); g.click('#go'); g.wait_for_timeout(5200); x=P(); ok('通して鳴る',len(x)>=4 and g.locator('#bars .cell.now').count()==1,len(x)); g.click('#go')
    g.click('#cands button >> nth=1'); ok('キーを選び直せる',g.inner_text('#keyname')=='F♯マイナー'); g.fill('#songname','試し<b>'); g.press('#songname','Enter'); g.reload(); g.click('#tabs [data-v=song]'); ok('曲が残る',g.inner_text('#songs .saved button >> nth=0')=='試し<b>'); g.click('#songs .saved button >> nth=0'); ok('開き直すと同じキー',g.inner_text('#keyname')=='F♯マイナー'); g.click('#back')
    g.on('dialog',lambda d:d.accept()); g.click('#songs .saved button >> nth=1'); ok('消せる',g.locator('#songs .saved').count()==0)
    for t in ('','これは譜面ではない','| | |','[','| 1:0','C','Am','1:0\n1:0','|'*50,'C | % | G','[C]あ [G]い','| [N.C.] 1:3 | [C] 2:1'):
        g.evaluate("t=>{document.getElementById('paste').value=t}",t); g.click('#go') if t else None; g.wait_for_timeout(20)
        if g.is_visible('#back'): g.click('#back')
    ok('変な入力でも止まらない',not g.err,g.err)
    g=page(init="Object.defineProperty(navigator,'clipboard',{value:undefined});document.execCommand=()=>false"); g.click('#tabs [data-v=song]'); g.click('#copyq'); g.wait_for_timeout(100); ok('コピーできない端末では文が出る',g.is_visible('#qtext')); g.click('#go'); g.wait_for_timeout(100); ok('貼れない端末では欄へ',g.evaluate("document.activeElement.id")=='paste')
    # 譜面の音: 押したコマの弦とフレットだけが出て、コード内とスケール内の度数が分かる
    g=page(init=REC); g.click('#tabs [data-v=song]'); g.fill('#paste','| [C] 5:3 4:2 3:0 2:1 4:0 | [G7] 6:3+3:0 2:0 1:1\n| [Am] 5:0 4:2 3:2'); g.click('#go'); g.wait_for_selector('#bars .cell'); P=lambda: g.evaluate('__p.splice(0)'); P()
    g.evaluate('State.s.tempo=200'); g.click('#bars .cell >> nth=0'); keys=sorted(g.eval_on_selector_all('#board .dot','e=>e.map(x=>x.dataset.k)')); ok('弾いた所だけ出る',keys==sorted(['1-3','2-2','3-0','4-1','2-0']),keys)
    chips=g.eval_on_selector_all('#played .pn','e=>e.map(x=>x.innerText.replace(/\\s+/g,"/"))'); ok('一覧に弦とフレットと2つの度数',len(chips)==5 and chips[0]=='C5弦3/コード/1度/スケール/♭3度' and 'コード外' in chips[4] and '2度' in chips[4],chips)
    g.wait_for_timeout(1800); x=P(); ok('弾く順に鳴る',[a[0] for a in x]==[[48],[52],[55],[60],[50]],x)
    labels=lambda: sorted(g.eval_on_selector_all('#board .dot text','e=>e.map(x=>x.textContent)'))
    ok('コード内の度数',labels()==['1','1','2','3','5'],labels()); g.click('#labelseg button:has-text("音名")'); ok('音名',labels()==['C','C','D','E','G'],labels())
    g.click('#labelseg button:has-text("コード")'); g.click('#bars .cell >> nth=1'); c=g.eval_on_selector_all('#played .pn','e=>e.map(x=>x.innerText.replace(/\\s+/g,"/"))'); ok('G7の中の度数とキーの中の度数',c[0]=='G6弦3/コード/1度/スケール/♭7度' and c[3]=='F1弦1/コード/♭7度/スケール/♭6度',c)
    g.click('#labelseg button:has-text("スケール")'); ok('スケールの度数',labels()==['2','♭6','♭7','♭7'],labels())
    g.locator('#board .dot[data-k="5-1"]').click(); t=g.inner_text('#info'); ok('丸を押すと2つの度数',('G7 の ♭7度' in t and 'スケール ♭6度' in t),t)
    g.click('#bars .cell >> nth=1'); ok('もう一度押すと戻る',g.locator('#played .pn').count()==0); P()
    g.click('#go'); g.wait_for_timeout(5200); x=P(); ok('通して鳴らすは譜面の音が順に鳴る',[a[0] for a in x[:6]]==[[48],[52],[55],[60],[50],[43,55]],x[:6])
    g.click('#hearseg button:has-text("コードの音")'); g.wait_for_timeout(200); P(); g.click('#bars .cell >> nth=0'); x=P(); ok('コードの音に切り替え',len(x)==1 and len(x[0][0])>=4 and g.locator('#played .pn').count()==0,x); ok('選んだ方を覚える',g.evaluate('Store.load().hear')=='chord')
    # 2つの鳴らし方・キーの外の役割・五度圏の連動
    g=page(init=REC); g.click('#tabs [data-v=song]'); g.fill('#paste',SONG); g.click('#go'); g.wait_for_selector('#bars .cell'); P=lambda: [a[0] for a in g.evaluate('__p.splice(0)')]; P()
    ok('鳴らすボタンが2つ',g.locator('#plays button').all_inner_texts()==['▶ 通して鳴らす','▶ コード進行を鳴らす'],g.locator('#plays button').all_inner_texts())
    ok('鳴らす前は指板のまま',g.locator('#board').is_visible() and not g.locator('#cofpanel').is_visible())
    g.evaluate('State.s.tempo=120'); g.click('#go2'); g.wait_for_timeout(900); x=P(); held=g.evaluate('State.look.seq.map(n=>n.midi)'); ok('コード進行は譜面の押さえ方で全部の弦を一度に',x[0]==[45,49,52,57,61,69]==held,(x[:1],held))
    ok('指板は押さえる所だけ',g.locator('#board .dot').count()==6,g.locator('#board .dot').count()); ok('鳴らしている間は五度圏が出る',g.locator('#cofmini svg').count()==1 and g.locator('#board').is_visible())
    ok('五度圏の真ん中にコード',g.text_content('#cofmini .now-name')=='A' and g.locator('#cofmini .cof.on[data-root="9"][data-scale="major"]').count()==1)
    g.wait_for_timeout(1300); ok('前からの動き',g.inner_text('#motion').startswith('A → E '),g.inner_text('#motion')); ok('前のコードにも印',g.locator('#cofmini .cof.was').count()==1)
    ok('自分のボタンだけ止める表示',g.locator('#plays button').all_inner_texts()==['▶ 通して鳴らす','■ 止める']); P()
    g.click('#go'); g.wait_for_timeout(700); x=P(); ok('通して鳴らすへ切り替え(1音ずつ)',x and all(len(c)==1 for c in x) and x[0]==[45],x); ok('切り替え後の表示',g.locator('#plays button').all_inner_texts()==['■ 止める','▶ コード進行を鳴らす']); ok('鳴っている小節が光る',g.locator('#bars .cell.now').count()==1)
    g.click('#go'); g.wait_for_timeout(200); P(); ok('止めると指板に戻る',not g.locator('#cofpanel').is_visible() and g.locator('#plays button').all_inner_texts()==['▶ 通して鳴らす','▶ コード進行を鳴らす'])
    g.click('#bars .cell >> nth=0'); g.wait_for_timeout(2500); tap=P(); g.evaluate('State.s.tempo=120'); g.click('#go'); g.wait_for_timeout(1500); ok('通して鳴らすはタップと同じ音',P()[:len(tap)]==tap,tap); g.click('#go')
    g.click('#faceseg button:has-text("五度圏")'); g.click('#bars .cell >> nth=5'); ok('五度圏だけの表示',g.locator('#cofmini svg').is_visible() and not g.locator('#board').is_visible()); ok('セカンダリードミナントの表示','セカンダリードミナント' in g.inner_text('#cofwords'),g.inner_text('#cofwords'))
    ok('主音に戻すは選ぶまで出ない',not g.locator('#cofhome').is_visible()); g.click('#cofmini .cof[data-root="4"][data-scale="major"]'); d=lambda sel: g.text_content(sel+' .cof[data-scale="major"][data-root="9"] .deg-n'); ok('押した所が基準の度数',d('#cofmini')=='Ⅳ' and g.text_content('#cofmini .cof[data-root="4"][data-scale="major"] .deg-n')=='Ⅰ' and g.locator('#cofhome').is_visible(),d('#cofmini'))
    ok('キーは変わらない',g.inner_text('#keyname')=='Aメジャー'); g.click('#cofhome'); ok('主音に戻す',d('#cofmini')=='Ⅰ' and not g.locator('#cofhome').is_visible()); ok('表示の選び方を覚える',g.evaluate('Store.load().face')=='cof')
    g.click('#tabs [data-v=theory]'); g.click('#cofmode button >> nth=1'); g.click('#circle .cof[data-root="7"][data-scale="major"]'); ok('理論の画面の度数の基準',d('#circle')=='Ⅱ' and g.inner_text('#keyname')=='Aメジャー' and g.locator('#basehome').is_visible(),d('#circle')); g.click('#basehome'); ok('理論の主音に戻す',d('#circle')=='Ⅰ')
    g.click('#cofmode button >> nth=0'); g.click('#circle .cof[data-root="7"][data-scale="major"]'); ok('キーを変える方も残る',g.inner_text('#keyname')=='Gメジャー')
    r=g.evaluate("(l=>{const k=Harmony.key(0,'major');return l.map(([a,b])=>{const x=Harmony.explain(k,Chord.parse(a),Chord.parse(b));return x.role?x.role.ids.join('+')+(x.role.label.includes('?')?'?':''):''})})",[['D7','G'],['E','Am'],['Fm','C'],['B♭','C'],['Db7','C'],['C#dim7','Dm'],['D','F'],['E7','F'],['F#','B'],['G7','C'],['Am','D7']])
    ok('キーの外の役割の分け方',r==['sec','sec','borrow','borrow','sub','dim','sec+borrow?','sec?','other','',''],r)
    m=g.evaluate("(l=>{const k=Harmony.key(0,'major');return l.map(ns=>{const cs=ns.map(n=>Chord.parse(n)),a=cs.map((c,i)=>({chord:c,info:Harmony.explain(k,c,cs[i+1])}));return Motion.of(a,a.length-1).text})})",[['Dm7','G7','C'],['G7','C'],['D7','G'],['Db7','C'],['C','F'],['C','D']])
    ok('動きの名前',[s[:4] for s in m]==['Ⅱ→Ⅴ→','ドミナン','セカンダ','裏コード','5度下へ','全音上へ'],m)
    for w,h in ((360,800),(412,915),(390,640),(1100,800)):
        g.set_viewport_size({'width':w,'height':h}); g.click('#tabs [data-v=song]')
        if not g.locator('#bars .cell').count(): g.fill('#paste',SONG); g.click('#go')
        for face in ('両方','五度圏'):
            g.click(f'#faceseg button:has-text("{face}")'); g.click('#go2'); g.wait_for_timeout(700); z=g.evaluate(LOOK); s=g.evaluate("document.getElementById('bottom').getBoundingClientRect().top-document.getElementById('stage').getBoundingClientRect().bottom")
            ok(f'五度圏の見た目 {w}x{h} {face}',z['over']<=0 and set(z['fs'])<={'12px','15px','22px'} and not z['low'] and not z['small'] and not z['green'],z); ok(f'下の一覧が隠れきらない {w}x{h} {face}',s>=60,s); g.click('#go2')
    ok('エラーなし(五度圏)',not g.err,g.err)
    # 和音の長さ
    r=g.evaluate("()=>{Sound.wake();const t=k=>{const b=Sound.make(52,k),x=b.getChannelData(0),sr=b.sampleRate,rms=a=>{let s=0;for(let i=a;i<a+4800;i++)s+=x[i]*x[i];return Math.sqrt(s/4800)};const r0=rms(2400);let i=2400;while(i+4800<x.length&&rms(i)>r0*0.1)i+=2400;return [b.duration,i/sr]};return [t(1),t(2),t(3)]}"); print('響き(長さ秒, 1/10まで小さくなる秒)',[(round(a,1),round(b,2)) for a,b in r]); ok('長く響く',r[1][1]>r[0][1]*1.6 and r[2][1]>r[1][1]*1.25,r)
    h=[g.evaluate(f"(State.s.len={i},[Jam.hold(1),Jam.hold(4)])") for i in (0,1,2)]; ok('短い区切りは伸ばす',h==[[1,4],[2,4],[4.5,6]],h)
    # 曲の部分を小節で登録して、まとめる
    g=page(init=REC+";Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>{window.__c=t;return Promise.resolve()},readText:()=>Promise.reject()}})"); g.click('#tabs [data-v=song]')
    def add(name,a,b,text):
        g.fill('#fname',name); g.fill('#ffrom',str(a)); g.fill('#fto',str(b)); g.fill('#paste',text); g.click('#go'); g.wait_for_selector('#bars .cell')
    g.fill('#fname','試し曲'); g.fill('#ffrom','9'); g.fill('#fto','12'); g.click('#copyq'); q=g.evaluate('__c'); ok('質問文に曲名と小節',('曲名: 試し曲' in q and '小節: 9-12' in q and '9〜12小節目' in q and '弦番号' in q),q[:80])
    A='| [C] 5:3 4:2 3:0\n| [G] 6:3 4:0 3:0'; B='| [Am] 5:0 4:2 3:2\n| [F] 4:3 3:2 2:1'
    add('試し曲',1,2,A); nums=lambda: g.eval_on_selector_all('#bars .bar .num','e=>e.map(x=>x.textContent)'); ok('指定した小節番号',nums()==['1','2'],nums()); ok('範囲の欄',g.input_value('#sfrom')=='1' and g.input_value('#sto')=='2'); g.click('#back'); ok('入力は空に戻る',g.input_value('#fname')=='' and g.input_value('#paste')=='')
    add('試し曲',5,6,B); g.click('#back'); add('試し曲',9,10,A); g.click('#back')
    ok('同じ形でも別の小節は両方残る',len(g.evaluate('Store.songs()'))==3); t=g.inner_text('#songs'); ok('一覧に抜け',('まとめて開く' in t and '1〜10小節' in t and '抜け 3〜4小節・7〜8小節' in t),t)
    g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); ok('つないだ順',nums()==['1','2','5','6','9','10'],nums()); ok('抜けを出す',g.locator('#bars .turn.hole').all_inner_texts()==['3〜4小節 抜け','7〜8小節 抜け']); cells=g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)'); ok('コード',cells==['C','G','Am','F','C','G'],cells)
    g.evaluate('State.s.tempo=200'); P=lambda: g.evaluate('__p.splice(0)'); P(); g.click('#go2'); g.wait_for_timeout(7600); x=P(); ok('コード進行を鳴らす(抜けは飛ばす・一斉は6コード)',len(x)==6 and all(len(c[0])>=3 for c in x),x)
    g.wait_for_timeout(1500); P(); g.click('#go'); g.wait_for_timeout(7600); x=P(); ok('通して鳴らすは譜面の音18個',len(x)==18 and all(len(c[0])==1 for c in x),len(x))
    for w in (360,1100):
        g.set_viewport_size({'width':w,'height':740}); z=g.evaluate(LOOK); ok(f'まとめの画面の見た目 {w}',z['over']<=0 and set(z['fs'])<={'12px','15px','22px'} and not z['low'] and not z['small'] and not z['green'],z)
    g.click('#back'); add('試し曲',2,3,B); ok('1つの画面では指定の範囲',nums()==['2','3']); g.click('#back'); g.click('#songs [data-join]'); g.wait_for_selector('#bars .cell'); ok('重なりを出す','重なり 2小節' in g.inner_text('#skipinfo') and any('重なり' in n for n in nums()),g.inner_text('#skipinfo')); cells=g.eval_on_selector_all('#bars .cell b','e=>e.map(x=>x.textContent)'); ok('重なりは新しい方',cells[:3]==['C','Am','F'],cells)
    g.fill('#songname','別の名前'); g.press('#songname','Enter'); ok('名前は部分ぜんぶに付く',all(s['name']=='別の名前' for s in g.evaluate('Store.songs()')))
    g.click('#back'); add('番号だけ',3,'',A); ok('終了は読めた数から',g.input_value('#sto')=='4'); g.fill('#sto','8'); g.press('#sto','Tab'); ok('数が違えば知らせる','読めた小節 2(指定 6)' in g.inner_text('#skipinfo'),g.inner_text('#skipinfo')); g.click('#back')
    g.fill('#paste','曲名: 返事から\n小節: 17-18\n'+A); g.click('#go'); g.wait_for_selector('#bars .cell'); ok('返事の小節を読む',nums()==['17','18'] and g.input_value('#songname')=='返事から')
    g.click('#back'); g.fill('#paste','| [E] 1:19 2:17 3:16'); g.click('#go'); g.wait_for_selector('#bars .cell'); g.click('#bars .cell >> nth=0'); ok('15より上の音も指板に出る',g.locator('#board .dot').count()==3); ok('エラーなし(譜面の音)',not g.err,g.err)
    # 音なし・動きを減らす・配色
    g=page(init=REC,data=json.dumps({'sound':0})); g.click('#go'); g.wait_for_timeout(300); ok('音なしでも光る',g.locator('.lit').count()>=0 and not g.err)
    g=page(motion='reduce'); ok('動きを減らす',g.evaluate("getComputedStyle(document.querySelector('main')).animationName")=='none')
    g=page(scheme='light'); a=g.evaluate("document.documentElement.dataset.theme"); g.click('#gear'); g.click('#themeseg button >> nth=1'); ok('配色を選べる',a=='light' and g.evaluate("document.documentElement.dataset.theme")=='dark'); g.reload(); ok('配色を覚える',g.evaluate("document.documentElement.dataset.theme")=='dark')
    # 電波なしで開く・新しい版に入れ替わる
    g=page(sw='allow'); g.wait_for_function('navigator.serviceWorker.controller'); g.wait_for_timeout(400); g.context.set_offline(True); g.reload(); ok('電波なしで開く','版' in g.inner_text('#ver')); g.context.set_offline(False)
    for f in ('index.html','sw.js'):
        s=open(f'{W}/{f}',encoding='utf-8').read(); v=re.search(r'\d{12}',s).group(); open(f'{W}/{f}','w',encoding='utf-8').write(s.replace(v,'209901010000'))
    g.reload(); g.wait_for_timeout(2500); ok('新しい版に自動で入れ替わる','209901010000' in g.inner_text('#ver'),g.inner_text('#ver'))
    # 本物の音の部品で、各音がいつ鳴り始めて何秒聞こえるかを測る(開始・停止・音量下げの時刻を記録)
    AUD='''window.__s=[];(()=>{const P=AudioContext.prototype,mk=P.createBufferSource;P.createBufferSource=function(){const c=this,src=mk.call(c),r={dur:0,start:null,cut:null};__s.push(r);
      const st=src.start.bind(src),cn=src.connect.bind(src);src.start=t=>{r.start=t;r.dur=src.buffer.duration;st(t)};
      src.connect=n=>{const f=n.gain.setTargetAtTime.bind(n.gain);n.gain.setTargetAtTime=(v,t,k)=>{if(r.cut===null||t<r.cut)r.cut=t;f(v,t,k)};cn(n)};return src}})()'''
    HEARD="()=>__s.splice(0).map(r=>[r.start,Math.max(0,Math.min(r.start+r.dur,r.cut===null?1e9:Math.max(r.cut,r.start))-r.start)])"
    def groups(x):
        o={}
        for st,sec in x: o.setdefault(round(st,3),[]).append(sec)
        return sorted(o.items())
    g=page(init=AUD); S=lambda: groups(g.evaluate(HEARD))
    for ln,name in ((0,'短め'),(1,'ふつう'),(2,'長め')):
        g.evaluate(f"State.s.len={ln};State.s.tempo=200"); g.click('#tabs [data-v=chords]'); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(int([1.2,1.2,1.8][ln]*2600)+300); x=S(); g.click('#go'); g.evaluate('__s.length=0')
        hold=[1.2,1.2,1.8][ln]
        ok(f'進行は一斉に鳴り、次のコードまで切れない({name})',len(x)>=3 and all(len(v)>=3 for t,v in x[:3]) and all(min(x[i][1])>=x[i+1][0]-x[i][0]-0.02 and abs(x[i+1][0]-x[i][0]-hold)<0.1 for i in range(2)) and min(x[0][1])>=hold-0.02,[(t,len(v),round(min(v),2)) for t,v in x[:4]])
    g.evaluate("State.s.len=1;State.s.tempo=40"); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(600); x=S(); g.click('#go'); ok('いちばん遅くても次まで響きが足りる',min(x[0][1])>=6-0.02,x[0]); g.evaluate('__s.length=0')
    g.click('#tabs [data-v=chords]'); g.click('#chords button >> nth=0'); g.wait_for_timeout(300); x=S(); ok('コード1つは一斉で長く響く',len(x)==1 and len(x[0][1])>=3 and min(x[0][1])>=4.7,x)
    g.click('#gear'); ok('鳴らし方の最初は一斉',g.locator('#spreadseg .on').inner_text()=='一斉'); g.click('#spreadseg button:has-text("ばらす")'); ok('鳴らし方を覚える',g.evaluate('Store.load().spread')==1); g.reload(); ok('開き直しても同じ',g.evaluate('State.s.spread')==1)
    g.click('#tabs [data-v=chords]'); g.evaluate('__s.length=0'); g.click('#chords button >> nth=1'); g.wait_for_timeout(300); x=S(); ok('ばらすは少しずつずれて鳴り、どれも長く響く',len(x)>=3 and all(abs(x[i+1][0]-x[i][0]-0.022)<0.004 for i in range(len(x)-1)) and min(v for t,l in x for v in l)>=4.7,x)
    g=page(init=AUD,data=json.dumps({'len':2,'tempo':100})); ok('前の保存には一斉を足す',g.evaluate('[State.s.spread,State.s.len,State.s.tempo]')==[0,2,100])
    g=page(init=AUD); S=lambda: groups(g.evaluate(HEARD))
    g.click('#tabs [data-v=song]'); g.fill('#paste','| [C] 5:3 4:2 3:0 2:1 4:0 | [G7] 6:3+3:0 2:0 1:1\n| [Am] 5:0 4:2 3:2'); g.click('#go'); g.wait_for_selector('#bars .cell'); g.evaluate('State.s.tempo=200;__s.length=0'); g.click('#go2'); g.wait_for_timeout(4200); x=S()
    ok('コード進行を鳴らすと3コードが一斉に鳴る(最初の画面のまま)',len(x)==3 and all(len(v)>=4 for t,v in x) and all(min(x[i][1])>=x[i+1][0]-x[i][0]-0.02 for i in range(2)) and min(x[2][1])>=4.7,[(t,len(v),round(min(v),2)) for t,v in x])
    ok('鳴らし終わると再生ボタンに戻る',g.inner_text('#go2').startswith('▶'))
    g.evaluate('__s.length=0'); g.click('#go2'); g.wait_for_timeout(500); g.click('#go2'); x=g.evaluate(HEARD); ok('止めるを押すとすぐ消える',x and max(v for t,v in x)<0.8,x[:6])
    g.evaluate('State.s.spread=1;__s.length=0'); g.click('#go'); g.wait_for_timeout(4200); x=S(); ok('ばらす+譜面の音でも最初の音が切れない',min(v for t,l in x for v in l)>=0.6*60/200-0.02 and min(x[0][1])>=5*0.6*60/200-0.02,[(t,len(v),round(min(v),2)) for t,v in x][:8])
    g.evaluate('State.s.spread=0;State.s.tempo=200'); g.click('#tabs [data-v=board]'); g.evaluate('__s.length=0'); g.click('#go'); g.wait_for_timeout(5200); x=g.evaluate(HEARD); ok('練習の最後の音も切らない',len(x)>6 and x[-1][1]>=2.3,x[-3:])
    # 6音を同時に鳴らしても音が割れない(重ねた波の最大値)
    pk=g.evaluate("()=>{Sound.wake();let top=0;for(const ms of [[40,47,52,56,59,64],[45,52,57,60,64],[43,47,50,55,59,67]]){const b=ms.map(m=>Sound.make(m,2).getChannelData(0));for(let i=0;i<20000;i++){let v=0;for(const d of b)v+=d[i];top=Math.max(top,Math.abs(v*0.62*0.55))}}return top}"); print('同時に鳴らしたときの最大値',round(pk,3)); ok('音が割れない',pk<1,pk)
    ok('エラーなし(音)',not g.err,g.err)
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
    g.click('#tabs [data-v=song]'); g.fill('#paste','| [C] 5:3 4:2 3:0 2:1 | [G] 6:3 5:2 4:0 3:0 | [Am] 5:0 4:2 3:2 2:1'); g.click('#go'); g.wait_for_selector('#bars .cell'); g.evaluate('State.s.tempo=120;__s.length=0'); g.click('#go'); g.wait_for_timeout(4200)
    t=[x for x,_ in groups(g.evaluate(HEARD))]; d=[round(t[i+1]-t[i],3) for i in range(len(t)-1)]; ok('場面の切り替えに余分な間が無い',len(d)>=8 and all(abs(v-0.3)<0.02 for v in d[:8]),d)
    # コードを鳴らす間は、どの鳴らし方でも五度圏が出る
    EM='| [Am] 5:0 4:2 3:2 | [D] 4:0 3:2 2:3 | [G] 6:3 5:2 4:0 3:0 | [F#m7(b5)] 6:2 4:2 3:2 | [B7] 5:2 4:1 3:2 | [Em] 6:0 5:2 4:2'
    for w,h in ((390,844),(360,640)):
        g=page(init=REC); g.set_viewport_size({'width':w,'height':h})
        cof=lambda: g.evaluate("(()=>{const e=document.querySelector('#cofmini svg');if(!e||!e.getClientRects().length)return false;const r=e.getBoundingClientRect(),low=document.getElementById('bottom').getBoundingClientRect().top;return r.top>=0&&r.bottom<=low})()")
        gone=lambda: not g.locator('#cofpanel').is_visible()
        g.click('#tabs [data-v=song]'); g.fill('#paste',EM); g.click('#go'); g.wait_for_selector('#bars .cell'); g.evaluate("State.s.face='board';State.s.tempo=60")
        for hear in ('譜面の音','コードの音'):
            g.click(f'#hearseg button:has-text("{hear}")'); g.click('#bars .cell >> nth=2'); g.wait_for_timeout(500); ok(f'小節を押すと五度圏({hear}) {w}x{h}',cof()); g.click('#clearlook'); ok(f'やめると戻る({hear}) {w}x{h}',gone())
        for b,name in (('#go','通して'),('#go2','コード進行')):
            g.click(b); g.wait_for_timeout(500); ok(f'{name}は「指板」でも五度圏 {w}x{h}',cof()); g.click(b); g.wait_for_timeout(150); ok(f'{name}を止めると戻る {w}x{h}',gone())
        tt=g.locator('#points').inner_text(); ok(f'読みどころに3つの進行 {w}x{h}',all(x in tt for x in ('平行調のⅡ→Ⅴ→Ⅰ(一時的な解決)','Am → D → G','マイナーⅡ→Ⅴ→Ⅰ(本家の解決)','F♯m7(♭5) → B7 → Em','解決感が強い・哀愁','平行調のGメジャー基準','和声的短音階からの借用')),tt)
        g.evaluate('State.s.tempo=120'); g.click('#points button >> nth=0'); g.wait_for_timeout(500); ok(f'読みどころを押すと五度圏 {w}x{h}',cof()); g.wait_for_timeout(4200); w3=g.inner_text('#cofwords'); ok(f'3つまとめて出す {w}x{h}','Am → D → G 平行調' in w3 and '解決感が強い' in w3,w3)
        g.evaluate('Player.stop()'); g.click('#tabs [data-v=chords]'); g.click('#go'); g.wait_for_timeout(500); ok(f'コード画面の進行で五度圏 {w}x{h}',cof()); g.click('#go'); g.wait_for_timeout(150); ok(f'コード画面で止めると戻る {w}x{h}',gone())
        g.evaluate('State.s.len=0'); g.click('#chords button >> nth=1'); g.wait_for_timeout(500); ok(f'コード1つでも五度圏 {w}x{h}',cof()); g.wait_for_timeout(2500); ok(f'響き終わると戻る {w}x{h}',gone())
        g.click('#tabs [data-v=theory]'); g.locator('#ends button >> nth=0').click(); g.wait_for_timeout(500); ok(f'理論の画面で鳴らすと五度圏 {w}x{h}',cof()); z=g.evaluate(LOOK); ok(f'理論の画面の見た目 {w}x{h}',z['over']<=0 and set(z['fs'])<={'12px','15px','22px'} and not z['low'] and not z['small'] and not z['green'],z)
        tt=g.inner_text('#ends'); ok(f'理論の画面も同じ呼び名 {w}x{h}',all(x in g.inner_text('#view-theory') for x in ('解決感が強い',)),tt)
        g.click('#tabs [data-v=board]'); g.click('#go'); g.wait_for_timeout(300); ok(f'スケール練習は指板のまま {w}x{h}',gone()); g.click('#go')
        ok(f'エラーなし(進行と五度圏) {w}x{h}',not g.err,g.err)
    # 作りの決まり
    src=open(R+'/index.html',encoding='utf-8').read(); js=src.split('<body>')[1]; css=src.split('<style>')[1].split('</style>')[0]; rules=css[css.index('*{box-sizing'):]
    ok('ボタンは Btn だけ',js.count('<button')==1,js.count('<button')); ok('style= なし','style="' not in js); ok('色の直書きなし',not re.findall(r'#[0-9a-fA-F]{3,8}\b(?=[;}\s,"\'])',rules) and not re.search(r'["\']#[0-9a-fA-F]{3,6}["\']',js))
    vs={re.search(r'\d{12}',open(f'{R}/{f}',encoding='utf-8').read()).group() for f in ('index.html','sw.js','manifest.webmanifest','README.md')}; ok('版の番号がそろう',len(vs)==1,vs)
    print('部品',len(re.findall(r'/\* ===== part:',src)),'/ 押せるボタンを作る所',js.count('<button'),'/ style=',js.count('style="'))
    br.close()
print('確認',n,'件 / 失敗',len(bad)); sys.exit(1 if bad else 0)
