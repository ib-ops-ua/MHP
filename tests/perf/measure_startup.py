"""Startup measurements in Chromium with CPU slowed down (Helio A22 stand-in; not a device measurement).
Usage: python3 measure.py <served-url> <label> [runs]"""
import json, sys, statistics, time
from playwright.sync_api import sync_playwright
url, label = sys.argv[1], sys.argv[2]; runs = int(sys.argv[3]) if len(sys.argv) > 3 else 5
prog={'nick':'Сова','level':1,'lang':'uk','xp':300,'visits':3,'controls':{f'1-{i}':True for i in range(8)},'_wowProgress':{'revision':3,'resetRevision':0}}
INIT = """window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};
(function wait(){const a=document.getElementById('app'); if(a&&a.dataset.screen&&document.querySelector('#stage *')){window.__ready=performance.now();return} requestAnimationFrame(wait)})();""" % json.dumps(json.dumps(prog))
res = {k: [] for k in ['ready_ms','heap_mb','nodes','bytes_html','chess_ms','durak_ms']}
with sync_playwright() as p:
    b = p.chromium.launch()
    for r in range(runs):
        ctx = b.new_context(viewport={'width':360,'height':728}); pg = ctx.new_page()
        cdp = ctx.new_cdp_session(pg); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 6}); cdp.send('Performance.enable')
        total = {'b':0}
        pg.on('response', lambda resp: total.__setitem__('b', total['b'] + int(resp.headers.get('content-length') or 0)))
        pg.add_init_script(INIT)
        pg.goto(url, wait_until='load')
        pg.wait_for_function('window.__ready', timeout=120000)
        res['ready_ms'].append(pg.evaluate('window.__ready'))
        m = {x['name']: x['value'] for x in cdp.send('Performance.getMetrics')['metrics']}
        res['heap_mb'].append(m['JSHeapUsedSize']/1e6); res['nodes'].append(m['Nodes'])
        res['bytes_html'].append(total['b']/1e6)
        for game, key in [('launchChess','chess_ms'),('launchDurak','durak_ms')]:
            pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(300)
            t = time.time(); pg.click(f'[data-act={game}]')
            pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f&&f.contentDocument&&f.contentDocument.readyState==='complete'&&f.contentDocument.body&&f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=120000)
            res[key].append((time.time()-t)*1000)
            pg.click('.chess-toolbar [data-nav=arcade]'); pg.wait_for_timeout(300)
        m = {x['name']: x['value'] for x in cdp.send('Performance.getMetrics')['metrics']}
        res.setdefault('heap_after_games_mb', []).append(m['JSHeapUsedSize']/1e6)
        ctx.close()
out = {k: round(statistics.median(v), 1) for k, v in res.items() if v}
print(label, json.dumps(out, ensure_ascii=False))
