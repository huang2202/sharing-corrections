"""Read-only, offline views of the measured experiments. No interpolated rates."""
import re
from common import DATA, die, load_json, esc, fmt

RECIPES = {"L1":"Direct action · soft penalty", "L2":"Residual · soft penalty",
           "L3":"Residual · bounded"}
def pct(n,places=1):
    return fmt(n,str(places))+"%"

def points(n,places=1):
    return fmt(n,"+"+str(places))+" pp"

def ci(s,places=1):
    return "["+fmt(s["low"],str(places))+", "+fmt(s["high"],str(places))+"]"

def tbl(heads, rows, label):
    stack = " pte-stack" if len(heads)>3 and all(not re.search("<",h) for h in heads) else ""
    return ('<div class="table-wrap evidence-wrap'+stack+'" tabindex="0" role="region" aria-label="'+esc(label)+'">'
            '<table class="evidence-table"><thead><tr>'+
            ''.join(f'<th scope="col">{h}</th>' for h in heads)+'</tr></thead><tbody>'+
            ''.join('<tr><th scope="row">'+row[0]+'</th>'+''.join('<td data-col="'+esc(heads[i+1])+'">'+v+'</td>' for i,v in enumerate(row[1:]))+'</tr>'
                    for row in rows)+'</tbody></table></div>')

def reel(ctx,args):
    name, = args
    m=load_json(DATA/"showcase.json")[name]
    rescues=name=="rescues"
    if rescues:
        headings=["Pudding","Salad dressing","Moka pot"]
        rows='<span>Frozen base<em>Failed</em></span><span>With editor<em>Succeeded</em></span>'
        alt="Top row, the frozen policy fails. Bottom row, L1 corrects it from the same starts. "
        alt+=" ".join(ctx["data"]["clips"][k]["task"]+"." for k in m["ids"])
    else:
        headings=["Base · success","Full · failure","Half · success"]
        rows=""
        alt="The base puts the red mug on the plate. L3 fails at full scale and succeeds at half scale."
    cols=''.join('<span>'+s+'</span>' for s in headings)
    return f'''<figure class="film film-{name}" data-film>
      <div class="film-cols">{cols}</div>
      <div class="film-labels">{rows}</div>
      <video muted loop playsinline preload="none" width="{m["width"]}" height="{m["height"]}"
        id="film-{name}" src="{m["video"]}" poster="{m["poster"]}" aria-label="{esc(alt)}" controls></video>
      <figcaption><button type="button" class="play-reel" aria-controls="film-{name}" hidden>Play</button>
       <span>{m["speed"]}× replay · Finished episodes hold their last frame.</span></figcaption>
    </figure>'''

def headline(ctx,args):
    d=ctx["data"]["v2"]["reference"]
    html=""
    for g,desc in (("source","source tasks"),("held","held-out tasks")):
        r=d[g]["results"]
        html+=f'''<div class="score"><dt>{d[g]["tasks"]} {desc}</dt>
        <dd><span class="from">{pct(r["Base"]["sr"],2)}</span><span class="arrow">→</span><b>{pct(r["L1"]["sr"],2)}</b></dd></div>'''
    return '<dl class="reference-scores" aria-label="Success rates before and after editing">'+html+'</dl>'

def reversal(ctx,args):
    d=ctx["data"]["v2"]["paired"]
    rows=""
    for g,tag in (("source","Source"),("held","Held-out")):
        r=d[g]
        rows+=f'''<div class="scale-row {g}"><dt>{tag}</dt><dd>{pct(r["full"]["estimate"])}</dd>
        <dd>{pct(r["half"]["estimate"])}</dd><dd>{points(r["diff"]["estimate"])}</dd></div>'''
    return f'''<dl class="scale-table">
       <div class="scale-row labels"><dt>Tasks</dt><dd>Full</dd><dd>Half</dd><dd>Change</dd></div>{rows}</dl>'''

def pairs(ctx,args):
    m=ctx['data']['v2']['paired']
    a,b=m['source'],m['held']
    if a["runs"].keys()!=b["runs"].keys(): die("unpaired run ids")
    # Share a linear scale. Reserve the same space for labels on either side.
    extent=max(abs(run['difference']) for group in (a,b) for run in group['runs'].values())
    if not extent: die("All scale changes are zero, review the summary")
    rows=""
    for k,r in a['runs'].items():
        x,y=r['difference'],b['runs'][k]['difference']
        if not x<0<y: die("review the reversal caption")
        rows+=f'''<div class="paired-line"><span>{k[:2]} · seed {k[3:]}</span>
            <div><small>{points(x,2)}</small><i style="--fraction:{abs(x)/extent:.8f}"></i></div>
            <div><i style="--fraction:{y/extent:.8f}"></i><small>{points(y,2)}</small></div></div>'''
    return f'''<div class="paired-data" role="group" aria-label="Half minus full success rates by recipe and seed">
            <div class="paired-line paired-key"><span>Half − full</span><b>Source</b><b>Held-out</b></div>{rows}</div>
            <p class="scope">Matched starts per run · {a["paired"]} on source tasks and {b["paired"]} on held-out tasks.
            Paired {ctx["data"]["setup"]["ci_level"]}% intervals for the mean change are {ci(a["diff"],2)} pp on source tasks
            and {ci(b["diff"],2)} pp on held-out tasks. We resample tasks, then starts, keeping the trained editors fixed.</p>'''

def context(ctx,args):
    p=ctx["data"]["v2"]["paired"]["held"]
    rows=[]
    for key,label in (("","Current correction"),("fixed_","Fixed source mean")):
        s=p[key+"diff"]
        rows.append((label,pct(p[key+"full"]["estimate"],2),pct(p[key+"half"]["estimate"],2),
            points(s["estimate"],2),ci(s,2)))
    return tbl(["Held-out tasks","Full","Half","Half − full","95% CI (pp)"],rows,"Live and fixed corrections at full and half scale")

def direction(ctx,args):
    rows=[]
    for k,r in ctx["data"]["v2"]["direction"].items():
        rows.append((esc(k),points(r["fixed_norm"]["estimate"],2),
                     points(r["current_norm"]["estimate"],2),points(r["interaction"]["estimate"],2),ci(r["interaction"],2)))
    return tbl(["Editor","Fixed magnitude","Current magnitude","Difference","95% CI (pp)"],rows,
        "Gain from adapting arm direction for each magnitude, and the difference between gains")

def choice(ctx,args):
    d=ctx['data']
    rows=[]
    for label,g in (('Kitchen','kitchen'),('Study','study')):
        for k,s in d[g].items():
            def rate(field):
                return pct(s[field]*100/d['choice']['starts'])
            rows.append((f'{label} · seed {k[1:]}',rate("base"),rate("neutral"),rate('match'),rate('scene'),
                     points(s["diff"]),f'[{fmt(s["lo"])}, {fmt(s["hi"])}]'))
    return tbl(["Target","Base","Neutral","Action match","Room match","Action − room","95% CI (pp)"],rows,
        "Success by source selection in the kitchen and study")

BASES = ("SFT","GRPO")
EDITOR_NAMES = {"Base":"None","E_A8":"SFT","E_B8":"GRPO"}

def eight(ctx,args):
    d=ctx["data"]["eight"]
    rows=[]
    for base in BASES:
        for ed,legend in EDITOR_NAMES.items():
            stats=d[base][ed]
            rows.append((base,legend,pct(stats["source"]["success_percent"],2),pct(stats["held"]["success_percent"],2)))
    return tbl(["Deployed base","Editor trained with","Source","Held-out"], rows,
               "Eight-action base swap with half-strength editing")

def intervals8(ctx,args):
    def change(r):
        return (points(r["gain_pp"],2)+" ["+fmt(r["lo95_pp"],"2")+
                ", "+fmt(r["hi95_pp"],"2")+"]")
    d=ctx["data"]["eight"]
    rows=[(base,EDITOR_NAMES[ed],change(d[base][ed]["source"]),change(d[base][ed]["held"]))
          for base in BASES for ed in ("E_A8","E_B8")]
    return (tbl(["Base","Editor trained with","Source","Held-out"],rows,
                "Paired changes from the same base, with 95% intervals")+
            '<p class="scope">Changes in percentage points with paired 95% intervals. '
            'We resample tasks, then initial states within each task, keeping the same editor seeds.</p>')

def motion8(ctx,args):
    d=ctx["data"]["motion"]
    def measure(stats):
        return (fmt(stats["mean_episode_rms_m_s3"],"2")+" / "+fmt(stats["pooled_rms_m_s3"],"2"))
    rows=[]
    for base,ed in [("SFT","E_A8"),("SFT","E_B8"),("GRPO","E_A8"),("GRPO","E_B8")]:
        v=d[base]
        rows.append((base,EDITOR_NAMES[ed],measure(v["Base"]["bare"]),
                     measure(v[ed]["full"]),measure(v[ed]["half"])))
    return (tbl(["Base","Editor trained with","Unedited","Full","Half"],rows,
                "End-effector translational jerk, episode mean and pooled RMS")+
            '<p class="scope">Each cell gives the mean of episode RMS values / RMS across all time windows '
            '(m/s³). We use third differences of measured end-effector positions at 20 Hz, '
            'including failures and timeouts on all '+str(d["SFT"]["Base"]["bare"]["tasks"])+' held-out tasks.</p>')

def grid(ctx,args):
    d=ctx['data']
    sets=d['v2']['reference']
    total=d['setup']['states']*d['setup']['passes']
    rates=d['atlas']
    def describe(row):
        text=re.sub(r'^.*?_SCENE\d+_', '', row["name"]).replace('_',' ')
        return f'#{row["id"]} · '+text[0].upper()+text[1:]
    def style(score):
        return f'--rate:{score/total:.4f}'
    def button(row):
        text=describe(row)
        if re.search('SCENE',text):die(text)
        info=' '.join(f'data-{k.lower()}="{v}"' for k,v in row.items() if k not in ['id','name','group'])
        label=f'{text}. Base {row["Base"]}%. L1 {row["L1"]}%.'
        return f'<button type="button" class="task" style="{style(row["L1"])}" {info} data-task="{esc(text)}" aria-label="{esc(label)}" title="{esc(label)}"></button>'
    if total!=100:die("Review atlas normalization")
    chips="".join(f'<button type="button" data-editor="{k}" aria-pressed="{str(i==0).lower()}">{k} · {esc(label)}</button>'
                for i,(k,label) in enumerate(RECIPES.items()))
    plots=""
    records=[]
    sample=next((r for r in rates.values() if r["id"]==69 and r["group"]=="held"),None)
    if not sample or 'pudding' not in sample['name']:die('atlas example missing')
    for g,label in (("source","source"),("held","held-out")):
        cells=[r for r in rates.values() if r['group']==g]
        r=sets[g]['results']["L1"]
        n=len(cells)
        plots+=f'''<div class="atlas-group {g}"><p>{n} {label} tasks <strong data-total="{g}">{pct(r['sr'])}</strong></p>
              <div class="atlas-cells">{"".join(button(row) for row in cells)}</div>
              <p class="atlas-hit"><span data-hit="{g}">{r["ge80"]}</span> of {n} reach {d['v2']['protocol']['threshold']}%</p></div>'''
        records +=[(esc(describe(row)),label.capitalize(),*[str(row[q])+"%" for q in ["Base",*RECIPES]]) for row in cells]
    base=sample["Base"]
    table=tbl(["LIBERO task","Set","Base",*RECIPES],records,"Task-level reference results")
    return f'''<div class="atlas" data-atlas data-threshold="{d['v2']['protocol']['threshold']}">
    <div class="editor-buttons" role="group" aria-label="Choose a reference editor" hidden>{chips}</div>
    <div class="atlas-plots">{plots}</div>
    <div class="atlas-legend">0% <i></i> 100% success</div>
    <div class="atlas-inspect" role="status"><span>{esc(describe(sample))}</span>
       <b>Base {base}% → L1 {sample["L1"]}%</b></div>
    <p class="scope">One square per task. {total} episodes per task across two passes over the same {d["setup"]["states"]} starts. All three editors trained on every source start in this evaluation. Select a square for the paired rates.</p>
    <details class="values atlas-table"><summary>All task results</summary>{table}</details></div>'''

def sweep(ctx,args):
    d=ctx["data"]["dose"]
    scales=["a100","a075","a050","a025"]
    rows=[]
    for k,label in RECIPES.items():
        scores=[d[k][s]['mean']['sr'] for s in scales]
        best=max(scores)
        cells=[f'<strong>{pct(v,2)}</strong>' if v==best else pct(v,2) for v in scores]
        rows.append((k+" · "+esc(label),*cells))
    return tbl(["Editor"]+[fmt(d["L1"][s]["alpha"],"2")+'×' for s in scales],rows,"Single-seed sweep of four correction strengths")

BLOCKS={"reel":reel, "reference":headline, "reversal":reversal,"pairs":pairs,
        "offset":context,"direction":direction,"choice":choice,"eight":eight,"intervals8":intervals8,"motion8":motion8,"atlas":grid,"sweep":sweep}
