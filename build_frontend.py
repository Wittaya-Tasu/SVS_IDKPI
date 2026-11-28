"""Build static files from an explicitly supplied private GAS source directory.
Never copy private account seed, data, credentials, or backend configuration.
"""
from pathlib import Path
import base64,re,sys
source=Path(sys.argv[1]);out=Path(__file__).resolve().parent
html=(source/'Index.html').read_text();server=(source/'Code.gs').read_text()
a=server.index('function scoreModel_(');b=server.index('\nfunction ',a+1)
core=server[a:b].strip()
html=html.replace('<?!= scoreCore ?>',core)
style=re.search(r'<style>(.*?)</style>',html,re.S).group(1)
fonts={}
def font_asset(m):
 encoded=m.group(1)
 if encoded not in fonts:
  name='svs-thai-'+str(len(fonts)+1)+'.woff2';fonts[encoded]=name
  (out/name).write_bytes(base64.b64decode(encoded))
 return 'url("'+fonts[encoded]+'")'
style=re.sub(r'url\([\"\']?data:font/woff2;base64,([A-Za-z0-9+/=]+)[\"\']?\)',font_asset,style)
style+='\n.report-card tr.not-applicable>td,.report-card tbody.not-applicable>tr>*{background:#f4f5f6!important;color:#8a9498!important}\n'
style+='\n'+(out/'header.css').read_text()+'\n'
(out/'styles.css').write_text(style+'\n.connection-help{margin-top:18px;text-align:center}.connection-help button{background:transparent;color:#496c60;font-size:13px;text-decoration:underline}.connection-help p{font-size:12px;color:#657a75;line-height:1.5}\n')
html=re.sub(r'<style>.*?</style>','<link rel="stylesheet" href="styles.css?v=3.3.1">',html,flags=re.S)
script=re.search(r'<script>(.*?)</script>',html,re.S).group(1)
logo=re.search(r'const SVS_LOGO="data:image/png;base64,([^"]+)";',script)
(out/'svs-logo.png').write_bytes(base64.b64decode(logo.group(1)))
script=script.replace(logo.group(0),'const SVS_LOGO="svs-logo.png";')
old="const api=(fn,arg)=>new Promise((resolve,reject)=>{let runner=google.script.run.withSuccessHandler(resolve).withFailureHandler(reject);runner.authCall(state.token,fn,arg||{});});"
assert old in script;script=script.replace(old,"const api=(fn,arg)=>gasRequest('call',{token:state.token,action:fn,request:arg||{}});")
old="new Promise((resolve,reject)=>google.script.run.withSuccessHandler(resolve).withFailureHandler(reject).authLogin({username:$('loginUsername').value,password:$('loginPassword').value}))"
assert old in script;script=script.replace(old,"gasRequest('login',{request:{username:$('loginUsername').value,password:$('loginPassword').value}})")
old="new Promise((resolve,reject)=>google.script.run.withSuccessHandler(resolve).withFailureHandler(reject).authLogout(state.token))"
assert old in script;script=script.replace(old,"gasRequest('logout',{token:state.token})")
old='</form><p class="login-help">'
assert old in script;script=script.replace(old,'</form><div class="connection-help"><button type="button" id="checkConnection">ตรวจสอบการเชื่อมต่อ</button><p id="connectionResult" role="status" aria-live="polite"></p></div><p class="login-help">',1)
script=script.replace('${esc(c.Title)}</h3>', '${esc(criterionDisplayTitle(c))}</h3>')
script=script.replace('${fmt(k.percent)}</td>', '${reportPercent(k.percent,k.applicable)}</td>')
a=script.index('function makeReport()');b=script.index('\nfunction authClear()',a)
script=script[:a]+(out/'report_view.js').read_text().rstrip()+script[b:]
script=script.replace('function authClear(){','function authClear(){stopPresence();',1)
script=script.replace("$('signedIdentity').textContent=i.name+' · '+i.username;", "if($('signedName')){$('signedName').textContent=i.name;$('signedUsername').textContent=i.username;$('signedAvatar').textContent=i.username.slice(0,2).toUpperCase();}else $('signedIdentity').textContent=i.name+' · '+i.username;startPresence();",1)
script=script.replace('function authClear()', (out/'presence_client.js').read_text()+'\nfunction authClear()',1)
script=script.replace("function authClear(){stopPresence();", "function authClear(){state.progress=null;stopPresence();",1)
script=script.replace("const i=state.boot.identity;document.querySelector", "const i=state.boot.identity;if($('tabProgress')){$('tabProgress').style.display=i.canProgress?'':'none';$('tabProgress').classList.toggle('active',state.mode==='progress');}document.querySelector",1)
script=script.replace("if(state.mode==='head'){renderHead();return;}", "if(state.mode==='progress'){renderProgress();return;}if(state.mode==='head'){renderHead();return;}",1)
script=script.replace("if(await authUiAction(a,b))return;", "if(await progressAction(a,b))return;if(await authUiAction(a,b))return;",1)
script=script.replace("state.boot.isAdmin&&state.data.assessment.Status==='Submitted'", "state.data.canUnlock&&state.data.assessment.Status==='Submitted'")
script=script.replace('เปิดให้สมาชิกแก้ไข','เปิดให้แก้ไข')
script=script.replace('เปิดแบบประเมินนี้ให้สมาชิกแก้ไขอีกครั้ง?', 'เปิดแบบประเมินนี้ให้แก้ไขอีกครั้ง? ต้องส่งผลใหม่เพื่อให้คะแนนนำไปสรุปของทีม')
script=script.replace("state.mode=state.mode==='head'?'head':'member';", "state.mode=state.mode==='progress'&&state.boot.identity.canProgress?'progress':state.mode==='head'?'head':'member';state.progress=null;")
script=script.replace('<td><b>${esc(p.name)}</b></td><td>${p.group', '<td><b>${esc(p.name)}</b>${state.boot.isAdmin||state.boot.identity.roles.includes(\'Head\')?`<button class="alt edit-member-button" data-action="edit-team-member" data-person="${esc(p.personId)}">ดู / แก้ไข KPI</button>`:\'\'}</td><td>${p.group')
script+='\n'+(out/'progress_client.js').read_text()+'\n'
# Remap displayed final KPI scales; criterion/Sponsor input rubrics and head bands stay unchanged.
for variable in ['bands','b']:
 old_limits="[`< ${"+variable+"[0]}%`,`${"+variable+"[0]}–< ${"+variable+"[1]}%`,`${"+variable+"[1]}–< ${"+variable+"[2]}%`,`${"+variable+"[2]}–< ${"+variable+"[3]}%`,`≥ ${"+variable+"[3]}%`]"
 # Only overview, ratingLegend, exportTable use this exact expression; head-scale expression belongs to a separate function and remains intact.
 if variable=='bands':pass # Keep the original overview and overview-export table labels.
 else:
  a=script.index('function ratingLegend()');b=script.index('function upper(',a)
  script=script[:a]+script[a:b].replace(old_limits,'adjustedGradeLimits(b)')+script[b:]
a=script.index('function upper(');b=script.index('function renderDetail(',a)
upper=script[a:b]
old_bands="[`ต่ำกว่า ${b[0]}%`,`${b[0]}–ต่ำกว่า ${b[1]}%`,`${b[1]}–ต่ำกว่า ${b[2]}%`,`${b[2]}–ต่ำกว่า ${b[3]}%`,`ตั้งแต่ ${b[3]}%`]"
assert old_bands in upper
script=script[:a]+upper.replace(old_bands,'adjustedGradeLimits(b)').replace('แล้วเทียบเกณฑ์ โดยใช้ค่าจริงก่อนปัดทศนิยม','→ เกรดเดิม +1 (สูงสุด 5) ก่อนคูณน้ำหนัก โดยใช้ค่าจริงก่อนปัดทศนิยม')+script[b:]
script=script.replace('→ เทียบเกรด 1–5 → คูณน้ำหนัก','→ เกรดเดิม +1 (สูงสุด 5) → คูณน้ำหนัก')
script=script.replace('<h2>เปอร์เซ็นต์ขั้นต่ำของแต่ละเกรด</h2>','<h2>เปอร์เซ็นต์ขั้นต่ำของเกรดเดิม (ก่อน +1 สูงสุด 5)</h2>')
script=script.replace("adminField('เกรด '+g+' เริ่มที่ (%)'","adminField('เกรดเดิม '+g+' เริ่มที่ (%)'")
html=re.sub(r'<header>.*?</header>',(out/'header.html').read_text().strip(),html,count=1,flags=re.S)
assert 'google.script' not in script
(out/'app.js').write_text(script)
html=re.sub(r'<script>.*?</script>','<script src="transport.js?v=3.3.1" defer></script><script src="app.js" defer></script>',html,flags=re.S)
html=html.replace('src="app.js"','src="app.js?v=3.3.1"')
html=html.replace('<head>','<head><title>SVS Individual KPI</title><meta name="referrer" content="no-referrer">',1)
(out/'index.html').write_text(html)
(out/'.nojekyll').write_text('')
for name in ['FONT_LICENSE.txt']:(out/name).write_text((source/name).read_text())
print('Built static frontend:',{p.name:p.stat().st_size for p in out.iterdir() if p.is_file()},'font assets:',len(fonts))
