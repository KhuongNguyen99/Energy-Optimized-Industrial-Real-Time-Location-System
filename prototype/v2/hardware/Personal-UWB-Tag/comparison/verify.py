"""Check rendered scenarios with Chrome and compare the model against independently counted events."""
from pathlib import Path
from math import isclose
import json, csv
import numpy as np
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
DOC=HERE / 'QM331xx-1000-tags.html'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    page=browser.new_page(viewport=dict(width=1250,height=870))
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto(DOC.as_uri())
    def read(name): return page.locator('#'+name).inner_text()
    def setval(name,value): page.locator('#'+name).fill(str(value))
    def click(name): page.locator('#'+name).click()
    for key in ['limit','hz','need','result','allowed','load','frame','air','risk','wave']:
        print(key,read(key))
    assert read('need')=='230.7 mAh' and read('load')=='100'
    assert read('risk')=='3.6%' and read('air')=='2.0%' and '16.0%' in read('wave')
    assert '2.3 s' in read('screen')
    setval('crowd',1000)
    assert '7.2 s' in read('screen')
    setval('crowd',250)
    for file in page.locator('a[href^="."]').evaluate_all('(a)=>a.map(e=>e.getAttribute("href"))'):
        assert (HERE/file).is_file(),file
    assert page.evaluate('document.body.scrollWidth <= window.innerWidth')
    for key,need in [('always','224.0 mAh'),('daily','229.6 mAh'),('shift','230.7 mAh')]:
        click(key)
        assert read('need')==need
    page.select_option('#period','0.5')
    assert read('need')=='563.5 mAh' and 'over budget' in read('result')
    setval('crowd',1000)
    assert read('load')=='2,000' and read('risk')=='52.2%'
    setval('active',0)
    assert read('load')=='16.7'
    page.select_option('#size','19')
    assert '185.6' in read('frame')
    page.select_option('#period','auto')
    setval('base',30)
    assert read('limit')=='No fit' and 'over budget' in read('result')
    click('reset')
    page.select_option('#period','auto')
    assert '2.3 s' in read('qnote')
    setval('charge',50)
    assert '1.1 s' in read('qnote')
    click('reset')
    page.locator('#crowd').fill('')
    assert not read('need')
    setval('crowd',250)
    t=page.evaluate('dur(18)')
    assert isclose(t,184.55244e-6,abs_tol=1e-12)
    assert isclose(page.evaluate('dur(12)'),178.39836e-6,abs_tol=1e-12)
    for h,d in [(8,260),(8,365),(24,365),(4,260)]:
        active_s=h*d*3600
        rest_s=365*86400-active_s
        for q in (25,50,100,180):
            for T in (.5,1,2.5,3.5,10,60):
                u,cap,n=page.evaluate('([h,d,q,T])=>{let p=profile(h,d,15,q);return [p.use(T),p.cap,p.n(T)]}',[h,d,q,T])
                events=active_s/T+rest_s/60
                assert abs(n-events)<1e-6
                assert isclose(u,5+15*8760/1000+events*q/3600000)
                assert isclose(cap,active_s/((240-5-15*8760/1000)*3600000/q-rest_s/60))
    for w in [375,768,1024,1450]:
        page.set_viewport_size(dict(width=w,height=760))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
    page.set_viewport_size(dict(width=1120,height=810))
    page.locator('#traffic').scroll_into_view_if_needed()
    page.evaluate('window.scrollTo(0, document.querySelector("#traffic").offsetTop-10)')
    page.screenshot(path=str(HERE.parent/'checks'/'traffic-review.png'))
    page.evaluate('window.scrollTo(0,0)')
    page.screenshot(path=str(HERE.parent/'checks'/'comparison-review.png'))
    assert not errors,errors
    rng=np.random.default_rng(25122026)
    # Count truly isolated intervals, including edge effects, without reusing the formula in the page.
    with (HERE/'timing-checks.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['independent start model','tag count','duration per run s','runs','analytic isolated fraction','simulated isolated fraction'])
        for n in [25,50,100,250,500,1000]:
            W=.020
            p=page.evaluate('([n,u])=>fraction(n,u)',[n,t/W])
            hits=0
            for j in range(20):
                starts=np.sort(rng.uniform(0,W,(500,n)),axis=1)
                gaps=np.diff(starts,axis=1,prepend=-1,append=1)
                hits+=int(np.sum((gaps[:,:-1]>t)&(gaps[:,1:]>t)))
            sim=hits/(10000*n)
            assert abs(sim-p)<0.005
            w.writerow(['uniform motion starts',n,W,10000,round(p,8),round(sim,8)])
        for n,T in [(100,2.5),(250,2.5),(500,2.5),(1000,2.5),(1000,.5)]:
            p=page.evaluate('([n,T])=>1-traffic(n,1,T,dur(18)).risk',[n,T])
            gaps=rng.exponential(T/n,1000001)
            sim=np.mean((gaps[:-1]>t)&(gaps[1:]>t))
            assert abs(sim-p)<0.003
            w.writerow(['Poisson, %.2f s moving interval'%T,n,'continuous',1000000,round(p,8),round(sim,8)])
    browser.close()
print("PASS • input scenarios, links, 96 energy cases, 11 timing checks and four viewport widths. Simulations are not RF measurements.")
