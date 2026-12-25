"""Build the offline results explorer from the benchmark summary."""
import csv
import json
from pathlib import Path

rows = list(csv.DictReader(open('results/summary.csv')))
page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DefectTrace | Results explorer</title>
<style>
body{margin:6vh auto;padding:0 5%;max-width:830px;font:17px/1.5 system-ui;color:#142e38;background:#f6faf9}
h1{font-size:clamp(2rem,6vw,3.6rem);line-height:1.1;margin:10px 0}
b,small{color:#00675b}select{font:inherit;padding:9px;border:1px solid #a9bebb;border-radius:6px;background:white}
section{padding:4%;background:white;margin:24px 0;border:1px solid #d8e3df;border-radius:14px}
.row{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
.track{background:#ebf2f1;margin:6px 0 16px}.bar{background:#087967;height:13px}
</style>
<small>DEFECTTRACE &nbsp; / &nbsp; EXPERIMENT EXPLORER</small>
<h1>Which scratches survive?</h1>
<p>Compare shifted views of the same 480 synthetic scratch cases per processing path.</p>
<div class="row"><label>Resizer <select id="method"></select></label>
<label>Minimum contrast retained <select id="threshold"><option value="0.15">15%</option><option value="0.22" selected>22%</option><option value="0.3">30%</option></select></label></div>
<section aria-live="polite"><div id="chart"></div><b id="note"></b></section>
<p>Each offset moves the source right and down by that many pixels. A case passes if any selected view retains enough signal. The guard also covers a slightly lower calibration threshold.</p>
<p>IM means ImageMagick. TWO_TAP is a constructed sampler. The experiment measures contrast at known locations. It does not test detector accuracy.</p>
<script>
const rows=DATA, el=id=>document.getElementById(id);
for(const m of new Set(rows.map(r=>r.method)))el('method').add(new Option(m,m));
function render(){
 const r=rows.find(x=>x.method===el('method').value&&x.threshold===el('threshold').value);
 el('chart').innerHTML='';
 for(const [key,name] of Object.entries({single:'Original only',fixed01:'Original + 1 px',fixed02:'Original + 2 px',planned2:'Calibrated pair',adaptive:'Minimum views',guard_count:'Guarded',sweep:'All four views'})){
 const pct=100*r[key]/r.n;
 el('chart').insertAdjacentHTML('beforeend','<div class="row"><span>'+name+'</span><b>'+r[key]+' / 480 &nbsp; '+pct.toFixed(1)+'%</b></div><div class="track"><div class="bar" style="width:'+pct+'%"></div></div>');
 }
 el('note').textContent='Minimum offsets: '+r.schedule.split('+').join(', ')+' px. Guarded offsets: '+r.guard.split('+').join(', ')+' px. Full sweep adds '+(r.sweep-r.adaptive)+' cases over minimum.';
}
el('method').onchange=el('threshold').onchange=render;render();
</script></html>"""
Path('explorer.html').write_text(page.replace('DATA',json.dumps(rows)))
