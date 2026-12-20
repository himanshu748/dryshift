"""Generate ss/index.html: DryShift demo video (HyperFrames composition, captions, no voice)."""
import html, json, pathlib, sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "./ds")
HERE = pathlib.Path(__file__).resolve().parent
OUT = ROOT / "index.html"

scenes, captions, anim = [], [], []
def scene(sid, start, dur, inner): scenes.append((sid, start, dur, inner))
def cap(start, dur, text): captions.append((start, dur, text))

t = 0
scene("s-title", t, 8, """
<div class="title-wrap">
  <div data-layout-ignore class="eyebrow">InterSystems Programming Contest · Holiday Rush Supply Chain</div>
  <h1 id="t-h1">DryShift</h1>
  <p id="t-sub">Which lots to move before the humid hours, on Supply Chain Orchestrator</p>
  <div class="chips" id="t-chips"><span>SCO 2026.1</span><span>Embedded Python planner</span><span>Report Studio in DeepSeeWeb</span><span>IPM</span></div>
</div>""")
anim += [f"tl.from('#t-h1',{{scale:0.96,duration:1.2,ease:'power3.out'}},{t});",
         f"tl.from('#t-chips span',{{opacity:0,y:16,duration:0.4,stagger:0.15}},{t+1.6});"]
t += 8

scene("s-question", t, 13, """
<div class="q-wrap">
  <div data-layout-ignore class="eyebrow">Monday 14 December 2026 · CrunchCo Distribution, Harrisburg</div>
  <h2 id="q-h">Outdoor humidity peaks at 93% this morning.<br/>Which lots should the crew move into the dry room first?</h2>
  <div class="problems">
    <div class="prob" id="p1"><b>31,369 units exposed</b><span>across 30 sellable lots on open racks</span></div>
    <div class="prob" id="p2"><b>20 dry room spaces</b><span>and 60 crew minutes for the moves</span></div>
    <div class="prob" id="p3"><b>Stock near expiry</b><span>59.5% of units have 21 days or less left</span></div>
  </div>
</div>""")
cap(t+1, 6, "A damp spell is coming, and the dry room and the crew can't take everything.")
cap(t+7, 6, "DryShift picks the moves that protect the most stock value within both limits.")
anim += [f"tl.from('#q-h',{{opacity:0,y:30,duration:0.7}},{t+0.3});",
         f"tl.from('.prob',{{opacity:0,y:30,duration:0.5,stagger:0.35}},{t+1.6});"]
t += 13

scene("s-board", t, 30, """
<div class="frame big light" id="bd-frame"><div class="bar"><i></i><i></i><i></i><span data-layout-ignore>DryShift shift board · live on SCO CE, namespace SC</span></div>
<div class="shot" data-layout-allow-overflow><img src="assets/ds-floor.png"/></div>
<div class="hl" id="bd-hl1" style="left:293px;top:202px;width:1033px;height:108px"></div>
<div class="hl" id="bd-hl2" style="left:986px;top:323px;width:340px;height:492px"></div>
</div>""")
cap(t+0.5, 8, "One command installs DryShift on the SCO Community image and loads the official CrunchCo snapshot.")
cap(t+8.5, 7, "The top row is the morning: humidity, exposed stock, the 21-day shipping hold and supplier on-time.")
cap(t+15.5, 7.5, "The move plan fills all 20 spaces in 54 of 60 crew minutes and protects $66,203 of stock.")
cap(t+23, 7, "That is $27,818 more than simply moving the soonest-expiring lots first.")
anim += [f"tl.from('#bd-frame',{{opacity:0,scale:0.96,duration:0.8}},{t});",
         f"tl.fromTo('#bd-hl1',{{opacity:0}},{{opacity:1,duration:0.4}},{t+8.5});",
         f"tl.to('#bd-hl1',{{opacity:0,duration:0.4}},{t+15.2});",
         f"tl.fromTo('#bd-hl2',{{opacity:0}},{{opacity:1,duration:0.4}},{t+15.5});",
         f"tl.to('#bd-hl2',{{opacity:0,duration:0.4}},{t+29.5});"]
t += 30

scene("s-python", t, 16, """
<div class="term" id="py-term">
  <div class="bar"><i></i><i></i><i></i><span data-layout-ignore>how the plan is made</span></div>
  <pre><span class="pr">$</span> GET /dryshift/plan?slots=20&amp;minutes=60
<span class="ok">→ A-08, C-08, C-15 · 20 of 20 spaces · 54 of 60 crew minutes</span>

<span class="dim">Dry.Api.Run() · [ Language = python ] · iris/planner.py runs inside IRIS
lots from SC_Data.ProductInventory · racks, bins, handling rules: DryShift's own dataset</span></pre>
</div>
<div class="tag" id="py-tag">Change the spaces or the crew minutes and the plan is solved again</div>""")
cap(t+0.5, 8, "The plan comes from a two-resource solver in Embedded Python, called through DryShift's REST API in IRIS.")
cap(t+8.5, 7.5, "It reads lots from SCO and its own rack, bin and handling data, so every move fits on the floor.")
anim += [f"tl.from('#py-term',{{opacity:0,y:30,duration:0.6}},{t});",
         f"tl.from('#py-tag',{{opacity:0,y:20,duration:0.5}},{t+3});"]
t += 16

scene("s-lots", t, 20, """
<div class="pair">
  <div class="frame panelw" id="lt-frame"><img src="assets/ds-lots.png"/></div>
  <div class="frame panelw" id="sp-frame"><img src="assets/ds-suppliers.png"/></div>
</div>""")
cap(t+0.5, 9.5, "The lot finder picks the earliest expiry with more than 21 days left on ship day: Peppermint Bark from D-05.")
cap(t+10, 10, "Supplier on-time is an SCO Business KPI: 79.4% overall, with Prairie Crunch Snacks at 55.8%.")
anim += [f"tl.from('#lt-frame',{{opacity:0,y:30,duration:0.6}},{t});",
         f"tl.from('#sp-frame',{{opacity:0,y:30,duration:0.6}},{t+9.5});"]
t += 20

scene("s-dsw", t, 18, """
<div class="frame big light" id="dw-frame"><div class="bar"><i></i><i></i><i></i><span data-layout-ignore>DeepSeeWeb · SC / DryShift / Monday dashboard</span></div>
<div class="shot" data-layout-allow-overflow><img src="assets/dsw-dashboard.png"/></div>
<div class="hl" id="dw-hl1" style="left:338px;top:52px;width:124px;height:34px"></div>
</div>""")
cap(t+0.5, 9, "DryShift's IRIS BI dashboard opens in DeepSeeWeb, the community dashboard viewer.")
cap(t+9.5, 8.5, "DryShift adds Report Studio to DeepSeeWeb: Ideas Portal DPI-I-282, PDF reports for IRIS BI.")
anim += [f"tl.from('#dw-frame',{{opacity:0,scale:0.96,duration:0.8}},{t});",
         f"tl.fromTo('#dw-hl1',{{opacity:0}},{{opacity:1,duration:0.4}},{t+9.5});"]
t += 18

scene("s-studio", t, 26, """
<div class="frame big light" id="st-frame"><div class="bar"><i></i><i></i><i></i><span data-layout-ignore>Report Studio · inside DeepSeeWeb</span></div>
<div class="shot" data-layout-allow-overflow><img src="assets/rs-edit.png"/></div>
</div>""")
cap(t+0.5, 8.5, "Report Studio lists the widgets of one or several dashboards. Sam drags them onto A4 or Letter pages.")
cap(t+9, 8.5, "Each block can be resized, notes add the actions for the floor crew, and a cover page lists the contents.")
cap(t+17.5, 8.5, "Layouts are saved in the browser and can be shared as JSON, so Monday's briefing is ready every week.")
anim += [f"tl.from('#st-frame',{{opacity:0,scale:0.96,duration:0.8}},{t});",
         f"tl.to('#st-frame img',{{scale:1.05,duration:26,ease:'none'}},{t});"]
t += 26

scene("s-pdf", t, 18, """
<div class="pages">
  <img id="pg1" src="assets/pdf1.png"/><img id="pg2" src="assets/pdf2.png"/><img id="pg3" src="assets/pdf3.png"/>
</div>""")
cap(t+0.5, 9, "Export PDF writes the briefing: a cover, then each widget as a sharp picture with page numbers and bookmarks.")
cap(t+9.5, 8.5, "Weather risk and suppliers to call, printed straight from IRIS BI, all inside DeepSeeWeb.")
anim += [f"tl.from('.pages img',{{opacity:0,y:40,duration:0.6,stagger:0.5}},{t+0.3});"]
t += 18

scene("s-brief", t, 16, """
<div class="frame panelw solo" id="br-frame"><img src="assets/ds-briefing.png"/></div>""")
cap(t+0.5, 8, "In DryShift itself, each team gets a shift briefing with the widgets it needs, ready to print.")
cap(t+8.5, 7.5, "The shift lead sees humidity, the three dry room moves and the suppliers to chase.")
anim += [f"tl.from('#br-frame',{{opacity:0,y:30,duration:0.6}},{t});"]
t += 16

scene("s-close", t, 14, """
<div class="title-wrap">
  <div data-layout-ignore class="eyebrow">Built on the official contest data</div>
  <h2 id="c-h">python3 install.py</h2>
  <div class="bonus" id="c-b">
    <span>All 4 contest tasks</span><span>Embedded Python</span><span>Own dataset</span><span>IPM module</span><span>Docker</span><span>DPI-I-282</span>
  </div>
  <p id="c-url">github.com/himanshu748/dryshift</p>
</div>""")
cap(t+0.5, 6.5, "One command from a clean clone installs DryShift, DeepSeeWeb and Report Studio.")
cap(t+7, 7, "DryShift: what to move before the damp hours, and a briefing to print.")
anim += [f"tl.from('#c-h',{{opacity:0,y:30,duration:0.7}},{t+0.3});",
         f"tl.from('#c-b span',{{opacity:0,y:16,duration:0.4,stagger:0.2}},{t+1.2});",
         f"tl.from('#c-url',{{opacity:0,duration:0.6}},{t+3});"]
t += 14
TOTAL = t

for sid, start, dur, _ in scenes:
    anim.append(f"tl.set('#{sid}',{{opacity:1}},0);" if start == 0 else f"tl.fromTo('#{sid}',{{opacity:0}},{{opacity:1,duration:0.5}},{start});")
    anim.append(f"tl.to('#{sid}',{{opacity:0,duration:0.5}},{start+dur-0.5});")
for i, (start, dur, _) in enumerate(captions):
    anim.append(f"tl.fromTo('#cap{i}',{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.35}},{start});")
    anim.append(f"tl.to('#cap{i}',{{opacity:0,duration:0.3}},{start+dur-0.3});")
anim.append(f"tl.fromTo('#progress',{{scaleX:0}},{{scaleX:1,duration:{TOTAL},ease:'none'}},0);")

css = (HERE / "style.css").read_text() + (HERE / "extra.css").read_text()
scene_html = "\n".join(f'<section id="{sid}" class="clip scene" data-start="{st}" data-duration="{d}" data-track-index="0">{inner}</section>' for sid, st, d, inner in scenes)
cap_html = "\n".join(f'<div id="cap{i}" class="clip caption" data-start="{st}" data-duration="{d}" data-track-index="1">{html.escape(txt)}</div>' for i, (st, d, txt) in enumerate(captions))
OUT.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1920, height=1080" />
<script src="assets/gsap.min.js"></script>
<style>{css}</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
<div class="bg"></div>
{scene_html}
{cap_html}
<div id="progress"></div>
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(anim)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script>
</body>
</html>
""")
print("total seconds", TOTAL, "captions", len(captions))
