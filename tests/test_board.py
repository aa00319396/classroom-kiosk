"""Regression smoke tests. Run: python -m unittest discover -s tests -p 'test_*.py' -v
Needs: playwright==1.57.0 and Chromium. Does not send attendance data anywhere.
"""
import datetime as dt
import functools
import http.server
import os
import pathlib
import socketserver
import threading
import time
import unittest

from playwright.sync_api import sync_playwright

ROOT=pathlib.Path(__file__).resolve().parents[1]/'public'

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT),**kwargs)
    def log_message(self,*args): pass

class BoardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv=socketserver.TCPServer(('127.0.0.1',0),QuietHandler)
        cls.port=cls.srv.server_address[1]
        cls.thread=threading.Thread(target=cls.srv.serve_forever,daemon=True)
        cls.thread.start()
        cls.pl=sync_playwright().start()
        browser_args=['--no-sandbox','--disable-dev-shm-usage']
        exe=os.environ.get('PLAYWRIGHT_CHROMIUM_EXECUTABLE')
        kw={'headless':True,'args':browser_args}
        if exe:kw['executable_path']=exe
        cls.browser=cls.pl.chromium.launch(**kw)
        cls.base=f'http://127.0.0.1:{cls.port}/'
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.pl.stop();cls.srv.shutdown();cls.srv.server_close()

    def new_page(self,width=1366,height=768,init=None,service_workers='allow'):
        c=self.browser.new_context(viewport={'width':width,'height':height},locale='zh-TW',timezone_id='Asia/Taipei',service_workers=service_workers)
        if init:c.add_init_script(script=init)
        page=c.new_page()
        errs=[]
        page.on('pageerror',lambda err:errs.append(str(err)))
        page.goto(self.base,wait_until='domcontentloaded')
        return c,page,errs

    def test_basic_modes_and_sizes(self):
        for width,height in [(1920,1080),(1366,768),(800,600),(390,844)]:
            with self.subTest(screen=(width,height)):
                c,p,errs=self.new_page(width,height)
                self.assertIn('v3.3',p.title())
                self.assertTrue(p.locator('body').evaluate('(el) => el.classList.contains("view-mode")'))
                self.assertTrue(p.locator('#clockView').inner_text())
                bounds=p.evaluate('''() => ({scrollWidth:document.documentElement.scrollWidth,innerWidth:innerWidth,scrollHeight:document.documentElement.scrollHeight,innerHeight:innerHeight})''')
                self.assertLessEqual(bounds['scrollWidth'],width+1,str(bounds))
                self.assertLessEqual(bounds['scrollHeight'],height+1,str(bounds))
                self.assertFalse(errs,errs)
                c.close()

    def test_display_settings_and_storage_compatibility(self):
        c,p,errs=self.new_page()
        p.locator('#modeBtn').click()
        p.locator('#wizardProgress button').nth(4).click()
        self.assertTrue(p.locator('.display-options').is_visible())
        p.locator('#displayPreset').select_option('large')
        self.assertEqual(p.locator('body').get_attribute('data-display-preset'),'large')
        self.assertEqual(p.evaluate("JSON.parse(localStorage.getItem('proctor-board-v2')).displayPreset"),'large')
        p.locator('#displayPreset').select_option('projector')
        p.locator('#wakeLockToggle').click()
        self.assertEqual(p.locator('#wakeLockToggle').get_attribute('aria-pressed'),'false')
        p.reload()
        p.locator('#wizardProgress button').nth(4).click()
        self.assertEqual(p.locator('#displayPreset').input_value(),'projector')
        self.assertEqual(p.locator('#wakeLockToggle').get_attribute('aria-pressed'),'false')
        self.assertFalse(errs,errs)
        c.close()

    def test_attendance_input_validation(self):
        c,p,errs=self.new_page()
        p.locator('#modeBtn').click()
        p.locator('#wizardProgress button').nth(3).click()
        p.locator('#seatsInput').fill('25')
        p.locator('#attendBtn').click()
        self.assertIn('超出應到人數',p.locator('#editorAlert').inner_text())
        p.locator('#seatsInput').fill('3、8')
        p.locator('#attendBtn').click()
        self.assertIn('已確認',p.locator('#attendBtn').inner_text())
        self.assertEqual(p.locator('#actualInput').input_value(),'22')
        self.assertFalse(errs,errs)
        c.close()

    def test_auto_period_switch_and_timer(self):
        # Two sections on the current date; the second one is active right now.
        now=dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
        date=now.strftime('%Y-%m-%d')
        start1=now-dt.timedelta(minutes=10);end1=now-dt.timedelta(minutes=6)
        start2=now-dt.timedelta(minutes=2);end2=now+dt.timedelta(minutes=9)
        def hm(t):return t.strftime('%H:%M')
        exams=[
           {'id':'first','date':date,'period':1,'subject':'國語','start':hm(start1),'end':hm(end1),'duration':4,'expected':24,'actual':24,'seats':'','confirmed':True},
           {'id':'second','date':date,'period':2,'subject':'數學','start':hm(start2),'end':hm(end2),'duration':11,'expected':24,'actual':23,'seats':'8','confirmed':True},
        ]
        # Minute rollovers at test creation can cause inconsistent durations, so calculate from minutes.
        for e in exams:
            st=list(map(int,e['start'].split(':')));ed=list(map(int,e['end'].split(':')));e['duration']=ed[0]*60+ed[1]-st[0]*60-st[1]
        if any(e['duration']<=0 for e in exams):self.skipTest('Test falls across midnight')
        import json
        seed={'exams':exams,'selected':0,'locked':True,'autoAdvance':True}
        c,p,errs=self.new_page(init="localStorage.setItem('proctor-board-v2',"+json.dumps(json.dumps(seed))+" )")
        p.wait_for_function("document.getElementById('periodView').textContent.includes('2')")
        self.assertIn('數學',p.locator('#subjectView').inner_text())
        self.assertEqual(p.locator('#actualView').inner_text(),'23')
        self.assertFalse(errs,errs)
        c.close()

    def test_wake_lock_mock_and_export(self):
        shim='''Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{request:async type=>{
             window.__wakeRequests=(window.__wakeRequests||0)+1;
             return {released:false,addEventListener:function(){},release:async function(){this.released=true;}};
        }}});'''
        c,p,errs=self.new_page(init=shim)
        p.wait_for_function('window.__wakeRequests>=1')
        p.locator('#modeBtn').click()
        p.locator('#wizardProgress button').nth(4).click()
        self.assertIn('開始監考後',p.locator('#wakeLockStatus').inner_text())
        p.locator('#displayPreset').select_option('large')
        with p.expect_download() as download:
            p.locator('#exportJsonBtn').click()
        d=download.value
        import json
        data=json.loads(pathlib.Path(d.path()).read_text())
        self.assertEqual(data['appVersion'],'3.3')
        self.assertEqual(data['settings']['displayPreset'],'large')
        self.assertFalse(errs,errs)
        c.close()

    def test_offline_reload_with_service_worker(self):
        c,p,errs=self.new_page()
        p.wait_for_function('''async () => {
           if(!navigator.serviceWorker)return false;
           let r=await navigator.serviceWorker.ready;
           return !!r.active && !!(await caches.open('monitor-board-shell-v3.3.0')).match('./index.html');
        }''',timeout=20000)
        c.set_offline(True)
        p.reload(wait_until='domcontentloaded')
        self.assertIn('v3.3',p.title())
        self.assertIn('國語',p.locator('#subjectView').inner_text())
        self.assertFalse(errs,errs)
        c.close()

if __name__=='__main__':unittest.main()