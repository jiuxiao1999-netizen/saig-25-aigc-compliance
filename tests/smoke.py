from playwright.sync_api import sync_playwright
from pathlib import Path
from PIL import Image
import os
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True,args=['--disable-background-networking'])
 page=b.new_page(viewport={'width':1536,'height':1100},device_scale_factor=1.5)
 page.set_default_timeout(60000)
 page.on('pageerror',lambda e:print('error',e,flush=True))
 page.goto('http://127.0.0.1:8765/')
 def shot(name,full=False):
  page.wait_for_timeout(350)
  f='docs/screenshots/'+name+'.png'
  page.screenshot(path=f,full_page=full)
  im=Image.open(f);im.thumbnail((850,760));im.save('.tmp/'+name[:2]+'.png')
 page.click('#demo');page.wait_for_selector('#grid .card:nth-child(20)')
 print(page.inner_text('#metrics'),flush=True)
 assert page.locator('.card .g0').count()==10 and page.locator('.card .g1').count()==4
 shot('01_batch_audit_overview',True)
 page.click('.card:nth-child(2)');page.wait_for_selector('.photo i')
 shot('02_explicit_watermark_evidence')
 page.click('#close');page.click('.card:nth-child(7)');assert 'OpenAI' in page.inner_text('#drawer')
 shot('03_implicit_c2pa_detection')
 page.click('#close');page.click('.card:nth-child(8)');page.click('#stamp')
 page.select_option('[name=side]','right');page.fill('[name=ProduceID]','MY-WH-2026-025')
 page.check('[name=blind]')
 page.click('#writer .primary');page.wait_for_selector('#verify a')
 assert 'PASS' in page.inner_text('#verify')
 page.click('#sim')
 assert 'CRC 通过 MY25:' in page.inner_text('#sim')
 shot('04_write_and_readback_verify',True)
 with page.expect_download() as d:page.click('#verify a')
 assert d.value.path().stat().st_size>10000
 page.click('nav button:nth-child(3)');page.wait_for_selector('td')
 shot('05_copyright_registry_export')
 with page.expect_download() as d:page.click('a[href="/export/xlsx"]')
 assert d.value.path().read_bytes().startswith(b'PK')
 page.click('nav button:nth-child(4)');assert '附录 E' in page.inner_text('section:nth-of-type(4)')
 b.close()
 print('browser PASS')
