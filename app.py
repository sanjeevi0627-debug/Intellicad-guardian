import os, json, html, base64, sqlite3, subprocess, sys, tempfile
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yaml
from core.pipeline import analyze, apply_corrections
from core.loader import load_step

st.set_page_config(page_title="IntelliCAD Guardian", page_icon="🛡️", layout="wide", initial_sidebar_state="collapsed")

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=Instrument+Sans:wght@400;500;600&display=swap');
:root{--paper:#E8EDF1;--ink:#12213B;--steel:#5B7389;--line:#CBD5DE;--ok:#0F7B6C;--okbg:#DDF1EC;--warn:#8F5B00;--warnbg:#FFEFCF;--bad:#B3283C;--badbg:#FBE3E6;--acc:#2457D6}
html,body,.stApp,.stApp *{font-family:'Instrument Sans',system-ui,sans-serif}
[data-testid="stIconMaterial"],.material-icons,.material-symbols-rounded,[class*="material-symbols"]{font-family:'Material Symbols Rounded','Material Icons'!important}
.stApp{background-color:var(--paper);background-image:linear-gradient(rgba(18,33,59,.05) 1px,transparent 1px),linear-gradient(90deg,rgba(18,33,59,.05) 1px,transparent 1px);background-size:38px 38px;animation:gridmove 50s linear infinite;color:var(--ink)}
header[data-testid="stHeader"],footer,#MainMenu,[data-testid="stToolbar"]{display:none!important}
.block-container{max-width:1280px;padding:1.2rem 2rem 4rem}
.disp,.bname,.hero h1,.kpi b,.sec{font-family:'Bricolage Grotesque',sans-serif!important}
[class*="st-key-panel"]{background:#fff;border:1px solid var(--line);border-radius:16px;padding:1.1rem 1.2rem}
.topbar{display:flex;align-items:center;gap:14px;padding:4px 0 10px}
.bname{font-size:24px;font-weight:700;letter-spacing:-.02em;line-height:1}
.btag{font-size:13px;color:var(--steel);margin-top:4px}
.sec{font-size:17px;font-weight:600;margin:2px 0 10px;letter-spacing:-.01em}
.sub{font-size:13px;color:var(--steel);margin:-6px 0 10px}
.hero h1{font-size:46px;line-height:1.02;letter-spacing:-.035em;margin:18px 0 14px;font-weight:700;max-width:620px}
.hero p{font-size:17px;line-height:1.5;color:#34465F;max-width:560px}
.hero .proof{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}
.hero .proof span{background:#fff;border:1px solid var(--line);border-radius:999px;padding:7px 14px;font-size:13.5px;font-weight:500}
.dr{display:flex;align-items:center;gap:12px;padding:11px 0;border-top:1px solid #E3E9EE}
.dr:first-of-type{border-top:0}
.dot{width:10px;height:10px;border-radius:50%;flex:none}
.dot.ok{background:#0F7B6C}.dot.warn{background:#E0A100}.dot.bad{background:#C23A4B}
.dm{flex:1;min-width:0}.dm b{display:block;font-size:14.5px;font-weight:600}.dm span{font-size:12.5px;color:var(--steel)}
.dk{text-align:right;flex:none;width:118px}
.rb{height:4px;background:#E3E9EE;border-radius:4px;margin-top:6px;overflow:hidden}.rb i{display:block;height:100%;background:var(--ink)}
.chip{display:inline-block;font-size:12px;font-weight:600;padding:3px 9px;border-radius:999px}
.chip.ok{background:var(--okbg);color:var(--ok)}.chip.warn{background:var(--warnbg);color:var(--warn)}.chip.bad{background:var(--badbg);color:var(--bad)}.chip.mute{background:#EDF1F4;color:var(--steel)}
.pipe{display:flex;align-items:center;gap:0;margin:16px 0 14px}
.ps{display:flex;align-items:center;gap:9px;font-size:14px;font-weight:600;color:var(--steel);white-space:nowrap}
.ps i{width:24px;height:24px;border-radius:50%;display:grid;place-items:center;font-style:normal;font-size:12px;background:#fff;border:1.5px solid var(--line)}
.ps.done{color:var(--ink)}.ps.done i{background:var(--ink);border-color:var(--ink);color:#fff}
.ps.now{color:var(--ink)}.ps.now i{border-color:var(--acc);color:var(--acc);box-shadow:0 0 0 4px rgba(36,87,214,.15)}
.ps.fail{color:var(--bad)}.ps.fail i{background:var(--bad);border-color:var(--bad);color:#fff}
.pl{flex:1;height:2px;background:var(--line);margin:0 12px;min-width:16px}.pl.done{background:var(--ink)}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:6px 0 16px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px}
.kpi b{display:block;font-size:30px;letter-spacing:-.03em;line-height:1.05}.kpi span{font-size:13px;color:var(--steel)}
.kpi.ok b{color:var(--ok)}.kpi.bad b{color:var(--bad)}
table.ft{width:100%;border-collapse:collapse;font-size:13.5px}
table.ft th{text-align:left;font-weight:600;color:var(--steel);font-size:12.5px;padding:6px 8px;border-bottom:1px solid var(--line)}
table.ft td{padding:9px 8px;border-bottom:1px solid #EDF1F4;vertical-align:top}
.vp-title{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.vp-title span{font-size:13px;color:var(--steel)}
.stButton>button,[data-testid="stDownloadButton"] button{border-radius:10px;font-weight:600;padding:.55rem 1.1rem;border:1px solid var(--line)}
button[kind="primary"]{background:var(--ink)!important;color:#fff!important;border-color:var(--ink)!important}
button[kind="primary"]:hover{background:var(--acc)!important;border-color:var(--acc)!important}
button[data-baseweb="tab"]{font-weight:600;font-size:15px;padding:10px 18px}
[data-baseweb="tab-highlight"]{background:var(--ink)!important;height:3px}
[data-testid="stFileUploaderDropzone"]{border:1.5px dashed var(--steel);background:#F5F8FA;border-radius:12px}
textarea{font-size:13px!important}
@keyframes gridmove{to{background-position:38px 38px}}
@keyframes floaty{0%,100%{transform:translateY(0)}50%{transform:translateY(-7px)}}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(36,87,214,.45)}100%{box-shadow:0 0 0 10px rgba(36,87,214,0)}}
.hero .proof span{animation:floaty 5s ease-in-out infinite;box-shadow:0 6px 16px rgba(18,33,59,.07)}
.hero .proof span:nth-child(2){animation-delay:-1.2s}.hero .proof span:nth-child(3){animation-delay:-2.4s}.hero .proof span:nth-child(4){animation-delay:-3.6s}
.ps.now i{animation:pulse 1.6s ease-out infinite}
.kpi,[class*="st-key-panel"]{transition:transform .25s,box-shadow .25s}
.kpi:hover,[class*="st-key-panel"]:hover{transform:translateY(-3px);box-shadow:0 14px 30px rgba(18,33,59,.10)}
button[kind="primary"]{transition:transform .2s,background .2s}button[kind="primary"]:hover{transform:translateY(-2px)}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
@media(max-width:800px){.kpis{grid-template-columns:1fr 1fr}.hero h1{font-size:34px}}
"""
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def H(s):
    st.markdown("".join(l.strip() for l in s.splitlines()), unsafe_allow_html=True)


NAMES = {"open_shell": "Open shell or gaps", "invalid_solid": "Invalid solid", "small_edge": "Tiny edge",
         "small_face": "Tiny face", "missing_product_name": "Product name missing", "missing_material": "Material missing"}
ACT = {"auto": ("Auto-fix", "ok"), "approval": ("Needs approval", "warn"), "manual": ("Manual fix", "bad")}
COL = {"auto": "#0F7B6C", "approval": "#E0A100", "manual": "#C23A4B"}
DEMOS = {"Unsewn faces": "defect_unsewn_faces", "Missing face": "defect_missing_face", "Tiny pocket": "defect_tiny_pocket",
         "Pocket near a hole": "defect_tiny_pocket_near_hole", "Clean plate": "clean_plate"}

VIEWER = """<!doctype html><html><head><meta charset=utf-8><style>
html,body{margin:0;height:100%;overflow:hidden;font-family:'Instrument Sans',system-ui,sans-serif;background:linear-gradient(#F6F9FB,#D3DDE5);border-radius:12px}
#c{width:100%;height:100%;display:block;cursor:grab}
.leg{position:absolute;left:12px;bottom:12px;display:flex;gap:14px;font-size:12px;color:#12213B;background:rgba(255,255,255,.88);padding:7px 12px;border-radius:8px}
.leg i{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}
.hint{position:absolute;right:14px;bottom:14px;font-size:12px;color:#5B7389}
.msg{position:absolute;inset:0;display:none;place-items:center;color:#5B7389;font-size:14px;text-align:center;padding:20px}
</style></head><body><canvas id=c></canvas>__LEG__<div class=hint>Drag to rotate, scroll to zoom</div><div class=msg id=m>3D preview is not available for this model.</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script>
const B64="__STL__",PINS=__PINS__;
function parse(b){const u=new Uint8Array(b),d=new TextDecoder(),p=[];
 if(d.decode(u.slice(0,5))==='solid'&&d.decode(u.slice(0,400)).includes('facet')){const re=/vertex\\s+(\\S+)\\s+(\\S+)\\s+(\\S+)/g,t=d.decode(u);let m;while((m=re.exec(t)))p.push(+m[1],+m[2],+m[3]);}
 else{const v=new DataView(b),n=v.getUint32(80,true);for(let i=0;i<n;i++){const o=84+i*50+12;for(let k=0;k<9;k++)p.push(v.getFloat32(o+k*4,true));}}
 return new Float32Array(p);}
try{
 if(!B64)throw 0;
 const bin=atob(B64),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);
 const pos=parse(u.buffer);if(!pos.length)throw 0;
 const cv=document.getElementById('c'),R=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});R.setPixelRatio(devicePixelRatio);
 const S=new THREE.Scene(),cam=new THREE.PerspectiveCamera(38,1,.1,100000);cam.up.set(0,0,1);
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.computeVertexNormals();g.computeBoundingBox();
 const bb=g.boundingBox,c=bb.getCenter(new THREE.Vector3()),size=bb.getSize(new THREE.Vector3()).length();
 S.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:0x7E9BB3,metalness:.15,roughness:.6,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1})));
 S.add(new THREE.LineSegments(new THREE.EdgesGeometry(g,30),new THREE.LineBasicMaterial({color:0x12213B})));
 S.add(new THREE.AmbientLight(0xffffff,.75));const L=new THREE.DirectionalLight(0xffffff,.8);L.position.set(c.x+size,c.y-size,c.z+size*1.5);S.add(L);
 const pins=PINS.map(p=>{const m=new THREE.Mesh(new THREE.SphereGeometry(size*.014,16,16),new THREE.MeshBasicMaterial({color:p.c}));m.position.set(p.p[0],p.p[1],p.p[2]);S.add(m);return m;});
 let th=.8,ph=1.0,dist=size*1.3,auto=true,drag=false,lx=0,ly=0;
 function fit(){const w=cv.clientWidth,h=cv.clientHeight;R.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();}
 addEventListener('resize',fit);fit();
 cv.onpointerdown=e=>{drag=true;auto=false;lx=e.clientX;ly=e.clientY;cv.style.cursor='grabbing'};
 addEventListener('pointerup',()=>{drag=false;cv.style.cursor='grab'});
 addEventListener('pointermove',e=>{if(!drag)return;th-=(e.clientX-lx)*.008;ph=Math.min(3,Math.max(.1,ph-(e.clientY-ly)*.008));lx=e.clientX;ly=e.clientY;});
 cv.addEventListener('wheel',e=>{e.preventDefault();dist*=e.deltaY>0?1.08:.92;},{passive:false});
 (function loop(t){requestAnimationFrame(loop);if(auto)th+=.004;
  cam.position.set(c.x+dist*Math.sin(ph)*Math.cos(th),c.y+dist*Math.sin(ph)*Math.sin(th),c.z+dist*Math.cos(ph));cam.lookAt(c);
  pins.forEach(m=>m.scale.setScalar(1.25+.5*Math.sin(t/260)));R.render(S,cam);})(0);
}catch(e){document.getElementById('m').style.display='grid';}
</script></body></html>"""


HERO_SCENE = """<!doctype html><html><head><meta charset=utf-8><style>
html,body{margin:0;height:100%;overflow:hidden;background:linear-gradient(#F6F9FB,#D3DDE5);border-radius:12px;font-family:'Instrument Sans',system-ui,sans-serif}
#c{width:100%;height:100%;display:block}
.tag{position:absolute;left:14px;top:12px;font-size:12.5px;font-weight:600;color:#12213B;background:rgba(255,255,255,.9);padding:6px 12px;border-radius:999px;transition:all .3s}
</style></head><body><canvas id=c></canvas><div class=tag id=t>Scanning model</div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script>
const cv=document.getElementById('c'),R=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true});R.setPixelRatio(devicePixelRatio);
const S=new THREE.Scene(),cam=new THREE.PerspectiveCamera(34,1,.1,2000);cam.up.set(0,0,1);cam.position.set(0,-200,125);cam.lookAt(0,0,4);
const sh=new THREE.Shape();sh.moveTo(-55,-32);sh.lineTo(55,-32);sh.lineTo(55,32);sh.lineTo(-55,32);sh.lineTo(-55,-32);
[-30,30].forEach(x=>{const h=new THREE.Path();h.absarc(x,0,7,0,Math.PI*2,true);sh.holes.push(h);});
const g=new THREE.ExtrudeGeometry(sh,{depth:10,bevelEnabled:false,curveSegments:40});
const grp=new THREE.Group();
grp.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:0x7E9BB3,metalness:.15,roughness:.6,polygonOffset:true,polygonOffsetFactor:1,polygonOffsetUnits:1})));
grp.add(new THREE.LineSegments(new THREE.EdgesGeometry(g,30),new THREE.LineBasicMaterial({color:0x12213B})));
const scan=new THREE.Mesh(new THREE.PlaneGeometry(90,46),new THREE.MeshBasicMaterial({color:0x0F7B6C,opacity:.28,transparent:true,side:THREE.DoubleSide,depthWrite:false}));
scan.rotation.y=Math.PI/2;scan.position.z=10;grp.add(scan);
const pinsPos=[[-12,15,10.5],[38,-18,10.5],[-46,-20,10.5]];
const pins=pinsPos.map(p=>{const m=new THREE.Mesh(new THREE.SphereGeometry(2.6,16,16),new THREE.MeshBasicMaterial({color:0xC23A4B}));m.position.set(...p);grp.add(m);return m;});
S.add(grp);S.add(new THREE.AmbientLight(0xffffff,.75));const L=new THREE.DirectionalLight(0xffffff,.8);L.position.set(60,-80,140);S.add(L);
function fit(){const w=cv.clientWidth,h=cv.clientHeight;R.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();}
addEventListener('resize',fit);fit();
const tag=document.getElementById('t');
(function loop(t){requestAnimationFrame(loop);
 const ph=(t/5200)%1,x=-70+ph*140;scan.position.x=x;
 grp.rotation.z=Math.sin(t/4200)*.55-.25;grp.position.z=Math.sin(t/900)*3;
 let fixed=0;pins.forEach((m,i)=>{const done=x>pinsPos[i][0];fixed+=done;m.material.color.set(done?0x0F7B6C:0xC23A4B);m.scale.setScalar(1.15+.45*Math.sin(t/230+i));});
 tag.textContent=fixed===3?'3 of 3 defects fixed, design intent intact':'Scanning model: '+fixed+' of 3 fixed';
 tag.style.color=fixed===3?'#0F7B6C':'#12213B';
 R.render(S,cam);})(0);
</script></body></html>"""


@st.cache_data(show_spinner=False)
def stl_b64(path, mtime):
    """Mesh in a separate process (safe against native crashes); cached per file version."""
    out = tempfile.NamedTemporaryFile(suffix=".stl", delete=False)
    out.close()
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        r = subprocess.run([sys.executable, "mesh_worker.py", path, out.name], cwd=here, capture_output=True, timeout=90)
        if r.returncode != 0 or os.path.getsize(out.name) == 0:
            return ""
        return base64.b64encode(open(out.name, "rb").read()).decode()
    except Exception:
        return ""
    finally:
        if os.path.exists(out.name):
            os.remove(out.name)


def viewer(path, defects, height=470, legend=True):
    pins = [{"p": list(d["location"]), "c": COL[d["action"]]} for d in defects if d.get("location")]
    leg = ('<div class=leg><span><i style="background:#0F7B6C"></i>Auto-fix</span><span><i style="background:#E0A100"></i>'
           'Needs approval</span><span><i style="background:#C23A4B"></i>Manual fix</span></div>') if legend and pins else ""
    components.html(VIEWER.replace("__STL__", stl_b64(path, os.path.getmtime(path))).replace("__PINS__", json.dumps(pins)).replace("__LEG__", leg), height=height)


def ensure_samples():
    if not os.path.exists("samples/clean_plate.step"):
        os.makedirs("samples", exist_ok=True)
        subprocess.run([sys.executable, "make_test_models.py"], check=False)


def pipeline_html(ctx, rep):
    pend = any(d["action"] == "approval" for d in ctx["defects"]) if ctx else False
    st1 = ["done", "done", ("now" if pend and not rep else "done"), "now" if ctx and not rep and not pend else "", ""]
    if rep:
        st1 = ["done", "done", "done", "done", "done" if rep["status"] == "accepted" else "fail"]
    if not ctx:
        st1 = ["now", "", "", "", ""]
    names = ["Detect", "Score risk", "Approve", "Correct", "Validate"]
    out = ""
    for i, (n, s) in enumerate(zip(names, st1)):
        out += f'<div class="ps {s}"><i>{"✓" if s=="done" else ("!" if s=="fail" else i+1)}</i>{n}</div>'
        if i < 4:
            out += f'<div class="pl {"done" if s=="done" else ""}"></div>'
    return f'<div class="pipe">{out}</div>'


rules_files = sorted(f"rules/{f}" for f in os.listdir("rules") if f.endswith((".yaml", ".yml")))
h1, h2 = st.columns([3, 1.1])
with h1:
    H("""<div class="topbar"><svg width="44" height="44" viewBox="0 0 44 44"><path d="M6 6h26l6 6v26H6z" fill="#12213B"/>
    <path d="M14 23l6 6 11-13" stroke="#fff" stroke-width="3.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
    <div><div class="bname">IntelliCAD Guardian</div><div class="btag">CAD cleansing that protects design intent</div></div></div>""")
with h2:
    rules_path = st.selectbox("Rule set", rules_files, index=0, help="Validation rules for a customer, component or downstream use.")

tab_w, tab_r, tab_t, tab_e = st.tabs(["Workbench", "Rule engine", "Trace log", "Evaluation"])

# ---------------- Workbench ----------------
with tab_w:
    ctx = st.session_state.get("ctx")
    rep = st.session_state.get("report")
    left, right = st.columns([1.6, 1], gap="medium")

    with right:
        with st.container(key="panel_ctrl"):
            H('<div class="sec">Model</div>')
            up = st.file_uploader("STEP file", type=["step", "stp"], label_visibility="collapsed")
            demo = st.selectbox("Or try a built-in test model", ["Choose a model"] + list(DEMOS))
            src = None
            if up:
                os.makedirs("uploads", exist_ok=True)
                src = os.path.join("uploads", up.name)
                ukey = (up.name, up.size, getattr(up, "file_id", None))
                if st.session_state.get("ukey") != ukey or not os.path.exists(src):
                    with open(src, "wb") as f:
                        f.write(up.getbuffer())
                    st.session_state.ukey = ukey
            elif demo != "Choose a model":
                ensure_samples()
                src = f"samples/{DEMOS[demo]}.step"

            if src:
                sig = (src, rules_path, os.path.getmtime(src), os.path.getmtime(rules_path))
                if st.session_state.get("sig") != sig:
                    try:
                        st.session_state.ctx = analyze(src, rules_path)
                        st.session_state.sig = sig
                        st.session_state.pop("report", None)
                    except Exception:
                        st.session_state.pop("ctx", None)
                        st.error("This file could not be read. Export the part as STEP (AP203 or AP214) and upload it again.")
                ctx, rep = st.session_state.get("ctx"), st.session_state.get("report")

            approved = set()
            if src and ctx:
                n = len(ctx["defects"])
                H(f'<div class="sec" style="margin-top:14px">{n} defect{"s" if n != 1 else ""} found</div>')
                if n == 0:
                    H('<div class="sub">Nothing to fix. This model passes every check in the selected rule set.</div>')
                rows = ""
                for d in ctx["defects"]:
                    lab, cls = ACT[d["action"]]
                    rows += (f'<div class="dr"><span class="dot {cls}"></span><div class="dm"><b>{NAMES.get(d["type"], d["type"])}</b>'
                             f'<span>{html.escape(d["detail"])}</span></div><div class="dk"><span class="chip {cls}">{lab}</span>'
                             f'<div class="rb"><i style="width:{min(d["risk"], 1) * 100:.0f}%"></i></div></div></div>')
                H(f"<div>{rows}</div>")
                pend = [d for d in ctx["defects"] if d["action"] == "approval"]
                if pend:
                    H('<div class="sec" style="margin-top:14px">Your approval</div><div class="sub">These fixes touch sensitive geometry or carry higher risk.</div>')
                    for d in pend:
                        if st.checkbox(f'Approve {NAMES.get(d["type"], d["type"])} fix ({d["id"]})', key=f"ap_{d['id']}"):
                            approved.add(d["id"])
                if st.button("Clean model", type="primary", use_container_width=True):
                    with st.spinner("Correcting and checking design intent"):
                        st.session_state.report = apply_corrections(ctx, approved)
                    st.rerun()

    with left:
        with st.container(key="panel_view"):
            if src and ctx:
                H(f'<div class="vp-title"><div class="sec" style="margin:0">Model viewport</div><span>{html.escape(os.path.basename(src))}</span></div>')
                viewer(src, ctx["defects"])
            else:
                H("""<div class="hero"><h1>Fix the geometry. Keep the design intent.</h1>
                <p>Upload a STEP file. Guardian finds the defects, repairs the low-risk ones, asks you about the rest, and proves that your holes, dimensions and mounting distances did not move.</p>
                <div class="proof"><span>Risk-scored corrections</span><span>Design-intent fingerprint</span><span>Rules per customer</span><span>Full audit trail</span></div></div>""")
                components.html(HERO_SCENE, height=300)

    H(pipeline_html(ctx if src else None, rep))

    if rep and ctx:
        ok_checks = sum(c["ok"] for c in rep["validation"]["checks"])
        tot = len(rep["validation"]["checks"])
        tried = [d for d in rep["defects"] if d.get("outcome") not in ("manual fix required", "awaiting/declined approval")]
        done = [d for d in tried if d["outcome"] == "resolved"]
        acc = rep["status"] == "accepted"
        H(f"""<div class="kpis">
        <div class="kpi {'ok' if acc else 'bad'}"><b>{'Accepted' if acc else 'Rolled back'}</b><span>{'Design intent preserved' if acc else 'A fix changed protected geometry'}</span></div>
        <div class="kpi"><b>{len(done)} of {len(tried)}</b><span>attempted fixes resolved</span></div>
        <div class="kpi {'ok' if ok_checks == tot else 'bad'}"><b>{ok_checks} of {tot}</b><span>fingerprint checks passed</span></div>
        <div class="kpi"><b>{rep['seconds']:.2f} s</b><span>processing time</span></div></div>""")
        r1, r2 = st.columns([1, 1.15], gap="medium")
        with r1:
            with st.container(key="panel_res1"):
                H('<div class="sec">Cleaned model</div>')
                if rep["output_file"]:
                    viewer(rep["output_file"], [], height=330, legend=False)
                else:
                    H('<div class="sub">The correction was rolled back, so no cleaned file was produced. Your original file is unchanged.</div>')
                d1, d2 = st.columns(2)
                if rep["output_file"]:
                    with open(rep["output_file"], "rb") as f:
                        d1.download_button("Download cleaned STEP", f.read(), os.path.basename(rep["output_file"]), use_container_width=True)
                d2.download_button("Download report", json.dumps(rep, indent=2), "guardian_report.json", use_container_width=True)
        with r2:
            with st.container(key="panel_res2"):
                H('<div class="sec">Design-intent fingerprint</div><div class="sub">Measured before and after the correction.</div>')
                trs = ""
                for c in rep["validation"]["checks"]:
                    b, a = html.escape(str(c["before"]))[:38], html.escape(str(c["after"]))[:38]
                    trs += f'<tr><td>{c["check"]}</td><td>{b}</td><td>{a}</td><td><span class="chip {"ok" if c["ok"] else "bad"}">{"Pass" if c["ok"] else "Fail"}</span></td></tr>'
                H(f'<table class="ft"><tr><th>Check</th><th>Before</th><th>After</th><th></th></tr>{trs}</table>')
                H('<div class="sec" style="margin-top:16px">Outcome per defect</div>')
                orow = ""
                for d in rep["defects"]:
                    o = d.get("outcome", "")
                    cl = "ok" if o == "resolved" else ("bad" if "rolled" in o else "mute" if "awaiting" in o else "warn")
                    orow += f'<div class="dr"><div class="dm"><b>{NAMES.get(d["type"], d["type"])}</b><span>{d["id"]}</span></div><span class="chip {cl}">{o}</span></div>'
                H(f"<div>{orow}</div>")

# ---------------- Rule engine ----------------
with tab_r:
    c1, c2 = st.columns([1.4, 1], gap="medium")
    with c1:
        with st.container(key="panel_rules"):
            H('<div class="sec">Rule set editor</div><div class="sub">Change thresholds, risk limits and tolerances. Save as a new rule set for another customer or component. No code changes needed.</div>')
            txt = st.text_area("YAML", open(rules_path).read(), height=470, label_visibility="collapsed", key=f"y_{rules_path}")
            n1, n2 = st.columns([2, 1])
            name = n1.text_input("New rule set name", placeholder="customer_a", label_visibility="collapsed")
            if n2.button("Save rule set", type="primary", use_container_width=True):
                try:
                    yaml.safe_load(txt)
                    safe = "".join(ch for ch in name if ch.isalnum() or ch in "_-")
                    if not safe:
                        st.error("Enter a name using letters, numbers, - or _.")
                    else:
                        open(f"rules/{safe}.yaml", "w").write(txt)
                        st.success(f"Saved as rules/{safe}.yaml. Pick it from the Rule set menu at the top.")
                except yaml.YAMLError:
                    st.error("This YAML is not valid. Check indentation and colons.")
    with c2:
        with st.container(key="panel_rules2"):
            H("""<div class="sec">What each block controls</div>
            <div class="dr"><div class="dm"><b>thresholds</b><span>Smallest edge and face that count as defects, plus repair tolerances.</span></div></div>
            <div class="dr"><div class="dm"><b>severity and confidence</b><span>How damaging each defect is and how sure the automatic fix is.</span></div></div>
            <div class="dr"><div class="dm"><b>risk</b><span>When a fix runs automatically, needs approval, or stays manual. Includes the critical zone around holes.</span></div></div>
            <div class="dr"><div class="dm"><b>fingerprint_tolerance</b><span>How far volume, dimensions, hole positions and distances may drift after a fix.</span></div></div>""")

# ---------------- Trace log ----------------
with tab_t:
    with st.container(key="panel_trace"):
        H('<div class="sec">Audit trail</div><div class="sub">Every detection, correction, approval and validation result is recorded.</div>')
        if os.path.exists("trace.db"):
            con = sqlite3.connect("trace.db")
            runs = pd.read_sql("SELECT id AS run, ts AS time, file, status, validation_passed AS intent_preserved, seconds FROM runs ORDER BY id DESC", con)
            dfx = pd.read_sql("SELECT run_id AS run, defect_id AS defect, type, risk, action, approved_by, outcome FROM defects ORDER BY run_id DESC", con)
            con.close()
            runs["intent_preserved"] = runs["intent_preserved"].map({1: "Yes", 0: "No"})
            st.dataframe(runs, use_container_width=True, hide_index=True)
            st.markdown("**Defect records**")
            st.dataframe(dfx, use_container_width=True, hide_index=True)
        else:
            H('<div class="sub">No runs yet. Clean a model in the Workbench and it will appear here.</div>')

# ---------------- Evaluation ----------------
with tab_e:
    with st.container(key="panel_eval"):
        H('<div class="sec">Evaluation on seeded defects</div><div class="sub">Runs the full pipeline on the five built-in models, each with known defects.</div>')
        if st.button("Run evaluation", type="primary"):
            ensure_samples()
            with st.spinner("Running all models"):
                subprocess.run([sys.executable, "evaluate.py"], capture_output=True, text=True)
        if os.path.exists("output/evaluation_results.json"):
            res = json.load(open("output/evaluation_results.json"))
            s = res["summary"]
            H(f"""<div class="kpis">
            <div class="kpi"><b>{s['detection_precision_%']}%</b><span>detection precision</span></div>
            <div class="kpi"><b>{s['detection_recall_%']}%</b><span>detection recall</span></div>
            <div class="kpi"><b>{s['correction_success_rate_%']}%</b><span>correction success</span></div>
            <div class="kpi"><b>{s['constraint_preservation_%']}%</b><span>design intent preserved</span></div></div>""")
            st.dataframe(pd.DataFrame(res["models"]).astype(str), use_container_width=True, hide_index=True)
        else:
            H('<div class="sub">Press Run evaluation to generate precision, recall, correction success and constraint preservation.</div>')
