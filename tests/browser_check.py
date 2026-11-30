"""Optional browser check using an in-process WSGI bridge (not an HTTP navigation test).
Requires playwright and Chromium; CHROMIUM_PATH can override executable.
"""
import io,json,os,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d,sync_playwright() as p:
 app=create_app(Path(d)/'test.db',True)
 def bridge(path,options):
  if not isinstance(path,str): return {'status':404,'body':'{}'}
  raw=options.get('body','').encode(); captured=[]
  env={'REQUEST_METHOD':options.get('method','GET'),'PATH_INFO':path,'CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(raw)),'wsgi.input':io.BytesIO(raw),'HTTP_HOST':'localhost'}
  body=b''.join(app(env,lambda status,headers:captured.append(status)))
  return {'status':int(captured[0].split()[0]),'body':body.decode()}
 b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage']);page=b.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(8000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.expose_function('wsgiBridge',bridge)
 page.set_content((ROOT/'static/index.html').read_text().replace('<script type="module" src="/app.js"></script>','').replace('<link rel="stylesheet" href="/styles.css">','').replace('<link rel="icon" href="/favicon.svg">',''))
 page.add_style_tag(content=(ROOT/'static/styles.css').read_text())
 page.evaluate("window.fetch = async (path,options={}) => {const result=await window.wsgiBridge(path,options);return new Response(result.body,{status:result.status});}")
 page.add_script_tag(content=(ROOT/'static/app.js').read_text(),type='module')
 page.get_by_role('heading',name='Harbor Commerce').wait_for(timeout=8000);page.screenshot(path=str(ROOT/'docs/dashboard.png'),full_page=True)
 page.get_by_role('button',name='View Wholesale pricing rules').click();page.get_by_text('Decision history').wait_for();page.screenshot(path=str(ROOT/'docs/request-detail.png'));page.get_by_role('button',name='Close',exact=True).last.click()
 page.get_by_role('button',name='+ New project').click();page.get_by_label('Project name').fill('Browser QA');page.get_by_label('Client',exact=True).fill('Test Client');page.get_by_label('Original budget (USD)').fill('1000');page.get_by_role('button',name='Create project').click();page.get_by_role('heading',name='Browser QA').wait_for()
 page.get_by_role('button',name='+ Change request').click();page.get_by_label('Request title').fill('Extra feature');page.get_by_label('Description').fill('Add export');page.get_by_label('Estimated hours').fill('3');page.get_by_label('Hourly rate (USD)').fill('50');page.get_by_role('button',name='Create draft').click();page.get_by_role('button',name='View Extra feature').click();page.get_by_role('button',name='Submit for review').click();page.get_by_role('button',name='Confirm').click();page.get_by_role('button',name='View Extra feature').click();page.get_by_role('button',name='Record approval').click();page.get_by_role('button',name='Confirm').click();page.get_by_text('$1,150.00',exact=True).first.wait_for()
 page.get_by_label('Status',exact=True).select_option('rejected');page.get_by_text('No matching change requests.').wait_for();page.get_by_label('Status',exact=True).select_option('all');page.get_by_role('searchbox').fill('absent');page.get_by_text('No matching change requests.').wait_for();page.get_by_role('searchbox').fill('')
 with page.expect_download() as dl:page.get_by_role('button',name='Export CSV').click()
 assert dl.value.suggested_filename.startswith('scopeledger-project-');assert 'Extra feature' in Path(dl.value.path()).read_text();print('CSV export passed')
 page.get_by_role('button',name='Harbor Commerce',exact=True).click();page.get_by_role('heading',name='Harbor Commerce').wait_for();page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(ROOT/'docs/mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');assert not errors,errors;print('Browser workflow via WSGI bridge passed');b.close()
