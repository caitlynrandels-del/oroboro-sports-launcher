import asyncio, json
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=3,is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        pg=await ctx.new_page(); errs=[]
        pg.on('console',lambda m: errs.append((m.type,m.text)) if m.type in('error','warning') else None)
        pg.on('pageerror',lambda e: errs.append(('pageerror',str(e))))
        pg.on('requestfailed',lambda r: errs.append(('reqfail',r.url)))
        await pg.goto('http://localhost:8799/index.html')
        await pg.wait_for_timeout(1200)
        mid=await pg.inner_text('#term'); pill1=await pg.inner_text('#pill')
        await pg.screenshot(path='shot_running.png')
        await pg.wait_for_function("document.querySelector('#pill').classList.contains('done')",timeout=15000)
        await pg.wait_for_timeout(300)
        term=await pg.inner_text('#term'); 
        await pg.screenshot(path='shot_done_top.png')
        await pg.screenshot(path='shot_full.png',full_page=True)
        print('MID(1.2s):',pill1,'|',len(mid.splitlines()),'lines'); print(term)
        # parity for all games
        res=await pg.evaluate("""()=>{const o=[];for(const s of SPORTS)for(const g of D[s].g){const r=simulate(D[s],g),p=parity(r,g);o.push([g.id,p.ok,p.dPk,p.dW,r.coh,r.ev.length])}return o}""")
        bad=[r for r in res if not r[1]]; print('parity',len(res),'games, mismatches:',bad)
        print('maxdPk',max(r[2] for r in res),'maxdW',max(r[3] for r in res))
        # sw
        await pg.wait_for_timeout(1500)
        sw=await pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>!!r)")
        print('sw registered',sw)
        # switch sport via tap
        await pg.tap('button[data-s=NBA]'); await pg.wait_for_function("document.querySelector('#pill').classList.contains('done')",timeout=15000)
        await pg.screenshot(path='shot_nba.png')
        await pg.tap('#runall'); await pg.wait_for_function("document.querySelector('#pill').classList.contains('done')",timeout=20000)
        print((await pg.inner_text('#term')).splitlines()[-4:])
        print('ERRORS',errs)
        # offline test
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_function("document.querySelector('#pill').classList.contains('done')",timeout=15000)
        print('offline reload autorun OK:', (await pg.inner_text('#term')).splitlines()[0])
        print('ERRORS2',errs)
        print('overflow', await pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth"))
        await b.close()
asyncio.run(main())
