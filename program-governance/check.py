from playwright.sync_api import sync_playwright
from pathlib import Path
import shutil,os
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME') or shutil.which('chromium'),args=['--no-sandbox','--disable-gpu','--no-zygote','--disable-software-rasterizer','--disable-dev-shm-usage','--disable-features=UseDBus,AudioServiceOutOfProcess','--disable-extensions'])
 for width in [1280,390]:
  p=b.new_page(viewport={'width':width,'height':880})
  errors=[]
  p.on('pageerror',lambda e:errors.append(str(e)))
  p.goto(Path('Control_Room.html').resolve().as_uri())
  assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
  if width==1280:p.screenshot(path='../desktop.png')
  assert p.is_disabled('#download') and p.is_disabled('#approve')
  p.locator('.card').nth(2).click()
  p.locator('#lag').press('ArrowRight')
  assert 'Expedite access' in p.inner_text('#advice')
  p.locator('#lag').press('ArrowRight');p.locator('#lag').press('ArrowRight')
  assert 'Escalate' in p.inner_text('#advice')
  p.click('#reset')
  p.locator('.card').nth(2).click()
  p.fill('#memo','Privacy lead to confirm synthetic fixture use by June 4.')
  for i,s in enumerate(p.locator('select').all()):s.select_option(label='Escalate' if i in (0,3) else 'Monitor')
  p.click('#approve')
  with p.expect_download() as dl:p.click('#download')
  s=dl.value.path().read_text()
  assert '6.64M' in s and 'Brief approved' in s and 'Privacy lead' in s
  p.locator('input[type=text]').first.fill('Approval received')
  assert p.is_disabled('#download') and p.is_disabled('#approve')
  assert not errors,errors
  print(width,'passed')
 b.close()
