CSS = '''<style>
.stApp {background:radial-gradient(ellipse at 85% 0%,#e0f2fe 0%,#f8fafc 52%);}
[data-testid="stSidebar"] {background:#ffffff;border-right:1px solid #cbdfe9;width:240px;}
.block-container,[data-testid="stMainBlockContainer"] {max-width:1500px;padding:3.5rem clamp(1rem,3vw,2.5rem) 3rem;}
.hero {border-left:6px solid #f4c430;padding:clamp(20px,3vw,36px);border:1px solid #b7dce9;border-radius:20px;background:linear-gradient(115deg,#e0f2fe,#f0f9ff 65%,#fff8d9);margin-bottom:18px;}
.hero h1 {font-size:clamp(1.8rem,3.4vw,3rem);line-height:1.12;margin:12px 0;color:#16324f;white-space:pre-line;}
.hero p {color:#46637b;max-width:800px;margin-bottom:0;}
.eyebrow {color:#0369a1;font-size:.75rem;letter-spacing:.15em;font-weight:700;}
.kpi-grid {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,160px),1fr));gap:12px;margin:8px 0 22px;}
.kpi {background:#ffffff;border:1px solid #d7e4ed;border-radius:14px;padding:18px;box-shadow:0 4px 16px #16324f0a;min-width:0;border-top:3px solid #0ea5e9;}
.kpi-value {font-size:clamp(1.5rem,2.6vw,2.15rem);font-weight:700;color:#16324f;line-height:1.2;overflow-wrap:normal;}
.kpi-label {color:#52687c;font-size:.85rem;margin-top:8px;}
.workflow {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:12px;margin-bottom:24px;}
.step {background:#ffffff;border:1px solid #d7e4ed;border-radius:14px;padding:20px;min-width:0;}
.step b {color:#0369a1;display:block;margin-bottom:9px;font-size:.8rem;letter-spacing:.08em;}
.step strong {display:block;color:#16324f;font-size:1.05rem;}
.step p {color:#52687c;font-size:.9rem;margin:8px 0 0;overflow-wrap:break-word;}
[data-testid="stMetric"] {background:#ffffff;border:1px solid #d7e4ed;border-radius:14px;padding:12px;}
[data-testid="stExpander"] {background:#ffffff;border-radius:12px;}
.stButton button {border-radius:9px;font-weight:600;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:7px 8px;border-radius:8px;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#e0f2fe;}
.kpi:nth-child(3) {border-top-color:#f4c430;background:#fffdf4;}
.step b {background:#e0f2fe;border-radius:6px;padding:5px 9px;width:fit-content;}
[data-testid="stHeader"] {background:rgba(248,250,252,.95);}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {border-left:3px solid #0ea5e9;}
</style>'''
