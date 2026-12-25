# 使い方: CHROME=/usr/bin/google-chrome python3 test/check.py 前の版のindex.html (Playwright と Pillow が必要)
# 整理の前後で「画面の文字・保存データ・指板の表示・キー候補・見た目(画像)・操作の流れ」が同じかを比べる
import sys, json, shutil, threading, functools, http.server, io
from playwright.sync_api import sync_playwright
from PIL import Image, ImageChops
import os, re, tempfile
if len(sys.argv)!=2: sys.exit('使い方: python3 test/check.py 前の版のindex.html')
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=tempfile.mkdtemp()
for d,src in (('before',sys.argv[1]),('after',R+'/index.html')):
    os.makedirs(f'{W}/site/{d}')
    t=open(src,encoding='utf-8').read()
    open(f'{W}/site/{d}/index.html','w',encoding='utf-8').write(re.sub(r'var VER = "\d{12}"','var VER = "000000000000"',re.sub(r'(<title>guitar_lab 版 )\d{12}',r'\g<1>000000000000',t)))
    for f in ('manifest.webmanifest','icon-192.png','icon-512.png','sw.js'): shutil.copy(R+'/'+f, f'{W}/site/{d}/{f}')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=W+'/site'))
threading.Thread(target=srv.serve_forever,daemon=True).start()

# 見本9本: (名前, 鳴らす順の音番号, 調弦, カポ)
T=[4,9,2,7,11,4]
def tab(pcs, tuning=T, capo=0):
    out=[]
    for i,pc in enumerate(pcs):
        s=[1,2,3,4,5,6][i%6]; fr=(pc-tuning[6-s]-capo)%12
        out.append(f'{s}:{fr}')
    return '\n'.join(out)
SAMPLES=[('Cメジャー',[0,4,7,5,9,7,11,2,0],T,0),('Gメジャー',[7,11,2,0,4,2,6,9,7],T,0),('Dメジャー',[2,6,9,7,11,9,1,4,2],T,0),
 ('Aマイナー',[9,0,4,2,5,4,7,11,9],T,0),('Eマイナー',[4,7,11,9,0,11,2,6,4],T,0),('F♯マイナー',[6,9,1,11,2,1,4,8,6],T,0),
 ('Aマイナーペンタ',[9,0,2,4,7,4,2,0,9],T,0),('Gメジャーペンタ カポ2',[7,9,11,2,4,2,11,9,7],T,2),('E♭メジャー 半音下げ',[3,7,10,8,0,10,2,5,3],[3,8,1,6,10,3],0)]

DUMP='''()=>{
 const vis=e=>!e.closest('.u-hide');
 const app=document.getElementById('app');
 const o={text:app.innerText, ls:localStorage.getItem('gl_data_v1'), title:document.title, y:scrollY};
 o.svg=[...document.querySelectorAll('#board svg, #board svg *')].map(e=>{const c=getComputedStyle(e);
   const at={};for(const a of e.attributes) if(!['class','fill','stroke'].includes(a.name)) at[a.name]=a.value;
   return [e.tagName,at,c.fill,c.stroke,c.strokeWidth,c.fontSize,c.fontWeight,c.filter,e.children.length?'':e.textContent]});
 o.buttons=[...app.querySelectorAll('button')].filter(vis).map(b=>{const c=getComputedStyle(b),r=b.getBoundingClientRect();
   return [b.id,b.innerText,b.getAttribute('aria-pressed'),b.type,c.backgroundColor,c.color,c.borderColor,c.fontSize,c.padding,Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]});
 o.buttons.forEach(b=>{if(b[0]==='clearchord')b[3]='-'});
 o.fields=[...app.querySelectorAll('select,textarea')].filter(vis).map(e=>[e.id,e.getAttribute('data-s'),e.value,e.selectedOptions?e.selectedOptions[0]&&e.selectedOptions[0].text:'']);
 return o}'''

def run(which, width, clip_ok):
    steps=[]; shots=[]; errors=[]
    with sync_playwright() as p:
        br=p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
        cx=br.new_context(viewport={'width':width,'height':900},service_workers='block')
        if clip_ok: cx.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:t=>{window.__clip=t;return Promise.resolve()}}})")
        else: cx.add_init_script("Object.defineProperty(navigator,'clipboard',{value:undefined});document.execCommand=()=>false")
        pg=cx.new_page(); pg.on('pageerror',lambda e:errors.append(str(e))); pg.on('console',lambda m: m.type=='error' and errors.append(m.text))
        pg.goto(f'http://127.0.0.1:{srv.server_port}/{which}/index.html')
        def snap(n):
            pg.mouse.move(0,0); pg.evaluate('document.activeElement&&document.activeElement.blur()')
            d=pg.evaluate(DUMP); pg.wait_for_timeout(150); d['clip']=pg.evaluate('window.__clip||null'); steps.append((n,d))
            shots.append((n,pg.screenshot(full_page=True,animations='disabled')))
        dot=lambda i: pg.locator('#board .dot').nth(i).click()
        snap('最初')
        for pc in range(12): pg.click(f'#keys button[data-pc="{pc}"]'); snap(f'キー{pc}')
        for sc in ['major','minor','pentaMaj','pentaMin','blues','harmonic','melodic','dorian','phrygian','lydian','mixolydian','locrian']:
            pg.select_option('#scale',sc); snap('スケール '+sc)
        pg.select_option('#scale','major')
        for lab in ['度数','役割','音名']: pg.click(f'#labelseg button:has-text("{lab}")'); snap(lab)
        dot(3); snap('丸を押す'); pg.click('#labelseg button:has-text("度数")'); snap('丸を押したまま切替'); dot(3); snap('同じ丸を戻す'); dot(5); dot(8); snap('別の丸')
        pg.click('#chords button >> nth=1'); snap('コード2'); pg.click('#sizeseg button:has-text("4和音")'); snap('4和音'); dot(2); snap('コード中の丸')
        pg.click('#chords button >> nth=1'); snap('コード戻す'); pg.click('#chords button >> nth=6'); snap('コード7'); pg.click('#clearchord'); snap('×で戻す')
        pg.click('#chords button >> nth=4'); pg.click('#keys button[data-pc="5"]'); snap('コード中にキー変更')
        pg.evaluate("document.getElementById('board').scrollLeft=200"); dot(9); snap('横スクロール保持'); steps.append(('scrollLeft',pg.evaluate("document.getElementById('board').scrollLeft")))
        pg.click('#gear'); snap('設定'); pg.click('#orientseg button:has-text("縦")'); snap('縦を選ぶ')
        for i in range(9): pg.select_option('#tuning',str(i)); snap(f'調弦{i}')
        pg.select_option('#strings select[data-s="0"]','1'); snap('自分で選んだ調弦'); pg.select_option('#tuning','-1'); snap('-1を選ぶ')
        pg.click('#gear'); snap('戻る(縦)'); pg.click('#gear'); pg.click('#orientseg button:has-text("横")'); pg.select_option('#tuning','0'); pg.click('#gear'); snap('戻る(横)')
        pg.click('#findbtn'); snap('画像から'); pg.click('#copyq'); pg.wait_for_timeout(200); snap('コピー直後'); pg.wait_for_timeout(1600); snap('コピーの1.6秒後')
        for name,pcs,tu,capo in SAMPLES:
            pg.select_option('#ftuning','1' if tu!=T else '0'); pg.select_option('#capo',str(capo))
            pg.fill('#paste',tab(pcs,tu,capo)); pg.click('#findkey'); snap('見本 '+name)
            steps.append(('cands '+name, pg.evaluate("[...document.querySelectorAll('#cands .cand')].map(c=>c.innerText)")))
        pg.fill('#paste','3:2\nメモ 1:3\n- 2:5\n1. 4:7\n`5:3 6:1`\n7:1\n1:30\n３：４'); snap('貼り直すと結果が消える'); pg.click('#findkey'); snap('読めない行')
        pg.select_option('#capo','3'); snap('カポ変更で再計算'); pg.select_option('#ftuning','3'); snap('調弦変更で再計算')
        pg.fill('#paste',''); pg.click('#findkey'); snap('空')
        pg.fill('#paste',tab(SAMPLES[3][1])); pg.click('#findkey'); pg.click('#gear'); snap('画像からの画面で設定'); pg.click('#findbtn'); snap('設定から画像から'); pg.click('#findbtn'); snap('画像からを閉じる')
        pg.click('#findbtn'); pg.click('#cands .cand button >> nth=1'); snap('候補を押す')
        pg.reload(); snap('読み直し')
        br.close()
    return steps,shots,errors

bad=0; total=0
for width in (390,1100):
    for clip in (True,False):
        a=run('before',width,clip); b=run('after',width,clip)
        assert [n for n,_ in a[0]]==[n for n,_ in b[0]]
        for (n,x),(_,y) in zip(a[0],b[0]):
            total+=1
            if x!=y:
                bad+=1
                keys=[k for k in x if x[k]!=y[k]] if isinstance(x,dict) else (x,y)
                print('違い',width,clip,n,keys, [(p,q) for p,q in zip(x.get('buttons'),y.get('buttons')) if p!=q][:3] if isinstance(x,dict) else '')
        for (n,x),(_,y) in zip(a[1],b[1]):
            total+=1
            i=Image.open(io.BytesIO(x)).convert('RGB'); j=Image.open(io.BytesIO(y)).convert('RGB')
            # 色の差が 1 以下のちがいは、描き直しのゆれなので数えない
            if i.size!=j.size or max(v[1] for v in ImageChops.difference(i,j).getextrema())>1: bad+=1; print('画像の違い',width,clip,n,i.size,j.size)
        print(width,clip,'errors',a[2],b[2])
        if width==390 and clip:
            for n,d in b[0]:
                if n.startswith('cands '): print(n, [t.replace('\n',' ') for t in d][:1])
print('比較',total,'件 / 違い',bad)
sys.exit(1 if bad else 0)
