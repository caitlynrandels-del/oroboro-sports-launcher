import asyncio, json, sys
from playwright.async_api import async_playwright
U='http://localhost:8799/index.html'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        pg=await ctx.new_page(); errs=[]
        pg.on('console',lambda m: errs.append((m.type,m.text)) if m.type in('error',) else None)
        pg.on('pageerror',lambda e: errs.append(('pageerror',str(e))))
        await pg.goto(U); await pg.wait_for_timeout(400)
        await pg.screenshot(path='shots/w_01_autorun.png')
        await pg.wait_for_function("RUNS[0]&&RUNS[0].status!=='running'",timeout=15000)
        print('autorun',await pg.evaluate("[RUNS[0].id,RUNS[0].status,RUNS[0].r&&RUNS[0].r.sum]"))
        await pg.screenshot(path='shots/w_02_home.png')
        res={}
        for sid in ['relay-core','orb-mind','particle-engine','track-generator','signalfield','nacl-mesh','state-engine','oroboro-os','skeletal-pipeline','case-analysis']:
            await pg.evaluate(f"run('{sid}')")
            await pg.wait_for_function(f"ST['{sid}'].status!=='running'",timeout=30000)
            res[sid]=await pg.evaluate(f"[ST['{sid}'].status,ST['{sid}'].last]")
            print(sid,res[sid])
        par=await pg.evaluate("(()=>{let bad=0,n=0;for(const s of SPORTS)for(const g of D[s].g){n++;if(!parity(simulate(D[s],g),g).ok)bad++;}return [n,bad]})()")
        print('sports parity games,bad',par)
        # open a sheet by tap
        await pg.evaluate("TAB='systems';paint()")
        await pg.tap('[data-open="relay-core"]'); await pg.wait_for_timeout(300)
        await pg.tap('#go'); await pg.wait_for_function("ST['relay-core'].status==='done'",timeout=15000); await pg.wait_for_timeout(300)
        await pg.screenshot(path='shots/w_03_relay_sheet.png')
        await pg.tap('#closeS')
        await pg.evaluate("openSheet('case-analysis')"); await pg.wait_for_timeout(200); await pg.screenshot(path='shots/w_04_logic_chain_sensitive.png'); await pg.evaluate("closeSheet()")
        # learned tab
        await pg.tap('[data-tab="learned"]'); await pg.wait_for_timeout(200); await pg.screenshot(path='shots/w_05_learned.png',full_page=True)
        # data tab + preview live
        await pg.tap('[data-tab="data"]'); await pg.wait_for_timeout(200)
        await pg.select_option('#drepo','oroboro-relay'); await pg.wait_for_timeout(300)
        await pg.tap('[data-file="0"]'); await pg.wait_for_timeout(2500)
        print('preview', (await pg.inner_text('#dprev'))[:200].replace('\n',' | '))
        await pg.screenshot(path='shots/w_06_data_preview.png')
        print('sw-width',await pg.evaluate("[document.documentElement.scrollWidth,innerWidth,[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>392).slice(0,4).map(e=>e.tagName+'.'+e.className+'#'+e.id+' '+Math.round(e.getBoundingClientRect().right))]"))
        await pg.select_option('#drepo','oroboro-case-analysis'); await pg.wait_for_timeout(300)
        await pg.tap('[data-file="0"]'); await pg.wait_for_timeout(500)
        print('flagged', (await pg.inner_text('#dprev'))[:220].replace('\n',' | '))
        # search
        await pg.fill('#q','metastasis'); await pg.wait_for_timeout(300); await pg.screenshot(path='shots/w_07_search.png')
        print('sw-width',await pg.evaluate("[document.documentElement.scrollWidth,innerWidth,[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>392).slice(0,4).map(e=>e.tagName+'.'+e.className+'#'+e.id+' '+Math.round(e.getBoundingClientRect().right))]"))
        await pg.fill('#q','')
        # app frame
        await pg.tap('[data-tab="apps"]'); await pg.wait_for_timeout(200)
        await pg.tap('[data-app="0"]'); await pg.wait_for_timeout(3500); await pg.screenshot(path='shots/w_08_app_aegis.png')
        print('sw-width',await pg.evaluate("[document.documentElement.scrollWidth,innerWidth,[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>392).slice(0,4).map(e=>e.tagName+'.'+e.className+'#'+e.id+' '+Math.round(e.getBoundingClientRect().right))]"))
        await pg.tap('#fclose')
        # pyodide
        if '--py' in sys.argv:
            for sid in ['nacl-mesh-py','sky-bridge','redstone-unified','cascade-model']:
                await pg.evaluate(f"run('{sid}')")
                await pg.wait_for_function(f"ST['{sid}'].status!=='running'",timeout=240000)
                print(sid, await pg.evaluate(f"[ST['{sid}'].status,ST['{sid}'].last]"))
            await pg.evaluate("openSheet('redstone-unified')"); await pg.wait_for_timeout(300); await pg.screenshot(path='shots/w_09_pyodide.png'); await pg.evaluate("closeSheet()")
        print('sw-width',await pg.evaluate("[document.documentElement.scrollWidth,innerWidth,[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>392).slice(0,4).map(e=>e.tagName+'.'+e.className+'#'+e.id+' '+Math.round(e.getBoundingClientRect().right))]"))
        # reload: learning persisted + autorun picks favourite
        await pg.reload(); await pg.wait_for_timeout(600)
        print('after reload auto',await pg.evaluate("[window.__AUTO,LS.opens,Object.values(LS.runs).reduce((a,b)=>a+b,0)]"))
        await pg.wait_for_function("RUNS[0]&&RUNS[0].status!=='running'",timeout=20000)
        print('dbg',await pg.evaluate("(()=>{const r=document.querySelector('#dtog').getBoundingClientRect();const e=document.elementFromPoint(r.x+5,r.y+5);return [JSON.stringify(r),e.className,window.scrollY,innerHeight,visualViewport.scale,visualViewport.height]})()")); await pg.evaluate("document.querySelector('#dtog').click()"); await pg.wait_for_timeout(300); await pg.screenshot(path='shots/w_10_results_drawer.png'); await pg.evaluate("document.querySelector('#dtog').click()")
        sw=await pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>!!r)"); print('sw',sw)
        await pg.wait_for_timeout(1500)
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(1200)
        print('offline autorun',await pg.evaluate("RUNS[0]&&[RUNS[0].id,RUNS[0].status]"))
        print('overflow ok', await pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth"))
        print('ERRORS',errs)
        await b.close()
asyncio.run(main())
