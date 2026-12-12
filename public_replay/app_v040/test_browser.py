from playwright.sync_api import sync_playwright
from pathlib import Path
import json,hashlib,zipfile,re,io
import tempfile, os
root=Path(__file__).resolve().parents[2]; app=root/'docs/index.html'; book=root/'docs/ECON_CERT_Input_Example.xlsx'
outdir=Path(tempfile.mkdtemp(prefix='econ_cert_browser_qa_'))
results={}; errors=[]; external=[]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or None,headless=True,args=['--no-sandbox'])
 ctx=b.new_context(accept_downloads=True,offline=True,viewport={'width':1366,'height':900})
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url) if r.url.startswith(('http:','https:')) else None)
 page.set_content(app.read_text(),wait_until='load');page.wait_for_timeout(300)
 assert page.locator('#guided').is_visible(),errors
 assert page.locator('#guided .taskcard').count()==6
 page.screenshot(path=str(outdir/'start.png'),full_page=True);results['standalone_offline_start']=True
 with page.expect_download() as d:page.locator('#guided [data-workbook]').click()
 assert Path(d.value.path()).read_bytes()==book.read_bytes();results['embedded_xlsx_identical']=True
 page.locator('[data-task=pair]').first.click();assert page.locator('#pair').is_visible();print('pair',page.locator('#pair').inner_text()[-2000:])
 page.screenshot(path=str(outdir/'pair.png'),full_page=True)
 # User can import all workbook sheets without network requests.
 for target,section,field,expected in [('pair','pair','pairA','666.19188'),('planning','planning','nu','32.148'),('temporal','temporal','traceValues',None)]:
  page.evaluate(f"window.ecShowTask('guided');document.getElementById('importMode').value='{target}'")
  with page.expect_file_chooser() as chooser:page.locator('#importWorkbook').click()
  chooser.value.set_files(str(book));page.wait_for_timeout(350)
  assert page.locator('#'+section).is_visible(),page.locator('#importStatus').inner_text()+str(errors)
  assert 'Imported' in page.locator('#importStatus').inner_text(),page.locator('#importStatus').inner_text()
  if expected:assert page.locator('#'+field).input_value()==expected
  results['xlsx_import_'+target]=True
  if target=='temporal':assert page.locator('#traceResolved').inner_text()=='747 / 747',page.locator('#traceError').inner_text()
 page.locator('#witnessBtn').click();assert '288 and -288' in page.locator('#witnessResult').inner_text();results['separation_witness']=True
 page.screenshot(path=str(outdir/'temporal.png'),full_page=True)
 page.locator('#tracePreset').select_option('zero');assert page.locator('#traceDefined').inner_text()=='0';assert 'UNDEFINED' in page.locator('#traceQuery').inner_text();results['zero_domain']=True
 page.locator('#traceValues').fill('1,2');page.locator('#evaluateTrace').click();assert page.locator('#traceResolved').inner_text()=='—';assert page.locator('#traceExport').is_disabled();results['invalid_trace_fails_closed']=True
 page.locator('#tracePreset').select_option('offset');assert page.locator('#traceDefined').inner_text()=='747';assert 'offset' in page.locator('#traceDetail').inner_text();results['offset_branch']=True
 with page.expect_download() as d:page.locator('#traceExport').click()
 j=json.loads(Path(d.value.path()).read_text());assert j['defined']==747 and j['numerical_bytes']==189;results['json_export']=True
 with page.expect_download() as d:page.locator('#downloadTraceCsv').click()
 csv=Path(d.value.path()).read_bytes();assert csv.startswith(b'Index,Value\n') and len(csv.splitlines())==289
 page.evaluate("window.ecShowTask('guided');document.getElementById('importMode').value='temporal'")
 with page.expect_file_chooser() as chooser:page.locator('#importWorkbook').click()
 chooser.value.set_files({'name':'trace.csv','mimeType':'text/csv','buffer':csv});page.wait_for_timeout(300);assert page.locator('#temporal').is_visible();assert 'Imported' in page.locator('#importStatus').inner_text();results['csv_roundtrip']=True
 # Invalid file and formula in an input cell must not modify calculator values.
 page.evaluate("window.ecShowTask('guided');document.getElementById('importMode').value='pair'")
 with page.expect_file_chooser() as chooser:page.locator('#importWorkbook').click()
 chooser.value.set_files({'name':'bad.csv','mimeType':'text/csv','buffer':b'Wrong,Value\nA,1'});page.wait_for_timeout(250);assert 'Import rejected' in page.locator('#importStatus').inner_text();results['bad_csv_rejected']=True
 # Mutate a workbook fixture to test formula rejection. It is not a delivered workbook.
 out=io.BytesIO()
 with zipfile.ZipFile(book) as zin,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
  for n in zin.namelist():
   data=zin.read(n)
   if n=='xl/worksheets/sheet2.xml':data=data.replace(b'<x:v>666.19188</x:v>',b'<x:f>1+1</x:f><x:v>2</x:v>')
   zout.writestr(n,data)
 with page.expect_file_chooser() as chooser:page.locator('#importWorkbook').click()
 chooser.value.set_files({'name':'formula.xlsx','mimeType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','buffer':out.getvalue()});page.wait_for_timeout(300);assert 'formulas are not accepted' in page.locator('#importStatus').inner_text(),page.locator('#importStatus').inner_text();results['formula_input_rejected']=True
 # Practice navigation still works and legacy exact-rational routines are present.
 page.locator('nav a[href="#practice"]').click();page.locator('#practiceLoad').click();assert page.locator('#pair').is_visible();page.locator('nav a[href="#practice"]').click();page.locator('#practiceCheck').click();assert page.locator('#practiceFeedback').inner_text().startswith('MATCH');results['practice_roundtrip']=True
 page.locator('nav a[href="#benchmarks"]').click();assert '917,316' in page.locator('#benchmarks').inner_text();page.screenshot(path=str(outdir/'research.png'),full_page=True);results['latest_research_visible']=True
 # Smartphone viewport no page-width overflow.
 page.set_viewport_size({'width':390,'height':844});page.locator('nav a[href="#guided"]').click();page.screenshot(path=str(outdir/'mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');results['mobile_no_horizontal_overflow']=True
 assert not errors,errors;assert not external,external
 results['browser_errors']=errors;results['external_network_requests']=external;results['browser']=b.version
 b.close()
print(json.dumps(results,indent=2));(outdir/'browser_results.json').write_text(json.dumps(results,indent=2)+'\n')
