"""Paper-backed views for the coverage, structure, direction and readout comparisons."""
from math import sin, cos, pi
from common import fmt
from evidence import ci, pct, points, tbl

INK = "#103d63"
COLORS = ("#15466E", "#227fa7", "#65738c")

def coverage(ctx, args):
    d = ctx["data"]["transfer"]["visual_coverage"]
    h = ctx["data"]["setup"]["n_heldout"]
    a, z = (d["panels"][k] for k in ("n2", "n112"))

    src = d["paired_l2"]["common2"]
    target = d["paired_l2"]["held"]

    def results(title, wins, rate, trials):
        bars = []
        for r in (a, z):
            bars.append(f'''<div class="pte-run">
            <div><span>{r["tasks"]} sources</span><span class="pte-count">{r[wins]:,} / {d[trials]:,}</span>
            <b>{pct(r[rate])}</b></div>
            <div class="pte-track" aria-hidden="true"><i style="width:{100*r[wins]/d[trials]:.4f}%"></i></div>
            </div>''')
        return f'<figure class="pte-result"><figcaption>{title}</figcaption>{"".join(bars)}</figure>'

    shared = results(f'{a["tasks"]} shared source tasks', "common_wins", "common_sr", "common_trials")
    held = results(f'{h} held-out tasks', "ho_wins", "ho_sr", "held_trials")

    def star(x, y):
        pts = " ".join(f"{x+(6.8 if i%2==0 else 3.05)*sin(i*pi/5):.2f},{y-(6.8 if i%2==0 else 3.05)*cos(i*pi/5):.2f}"
                       for i in range(10))
        return f'<polygon points="{pts}" stroke="#fff" fill="{INK}" stroke-width="1.05" stroke-linejoin="round"/>'

    maps = []
    for name in ("n2", "n112"):
        r = d["panels"][name]
        pts, stars = d["points"][name], d["points"]["held"]
        assert len(pts) == d["subset_size"] and len(stars) == h
        # The shared coordinates span a 1.6:1 frame. Preserve its aspect ratio.
        plot = ''.join(f'<circle cx="{10+374*x:.2f}" cy="{6+233.75*y:.2f}" r="3.65" fill="#6ba4c4" fill-opacity=".66"/>' for x,y in pts)
        plot += ''.join(star(10+374*x, 6+233.75*y) for x,y in stars)
        maps.append(f'''<figure class="pte-panel">
        <figcaption><strong>{r["tasks"]} source tasks</strong><span>Mean distance <b>{r["distance"]:.3f}</b></span></figcaption>
        <svg role="img" viewBox="0 0 394 246" aria-label="PCA projection of {len(pts)} source views and the same {len(stars)} held-out tasks. Mean nearest-source distance {r['distance']:.3f} in the original feature space.">{plot}</svg></figure>''')
    key = '<div class="pte-key"><span><i></i>Source observation</span><span><b aria-hidden="true">★</b>Held-out task</span></div>'
    rows = []
    for rid in ("L1", "L2", "L3"):
        for k in ("n2", "n112"):
            r = d["comparisons"][rid][k]
            def pair(base, edited):
                return f'{pct(r[base],2)} → {pct(r[edited],2)}'
            rows.append((f'{rid} · {r["tasks"]} sources', pair("src_base", "src_sr"),
                         pair("common_base", "common_sr"), pair("base", "ho_sr")))
    table = tbl(["Editor training", "All its source tasks", f'{a["tasks"]} shared tasks', f"{h} held-out tasks"],
                rows, "Success rates for each task set, frozen base followed by edited policy")
    return f'''<div class="measure">
    <p>One residual editor (L2) learns two tasks, putting a bowl in a drawer and a book in a caddy. We train another with the same recipe on {z["tasks"]} tasks, including those two. On the shared tasks, they finish <strong>one success apart</strong>. On held-out tasks, the second editor succeeds <strong>{d["held_gap"]:,} more times</strong>.</p></div>
    <div class="wide pte-outcomes">
      <div class="pte-pair">{shared}{held}</div>
      <p class="scope">We match initial states across editors. With one seed per run, training takes {a["updates"]:,} updates for {a["tasks"]} sources and {z["updates"]:,} for {z["tasks"]}. The frozen base scores {pct(a["common_base"])} on the shared tasks. Its held-out rates are {pct(a["base"],2)} and {pct(z["base"],2)}, respectively.</p>
    </div>
    <details class="study-detail pte-recipes"><summary>Compare all three recipes on the same tasks</summary><div class="inside wide">
    <p>All three recipes score higher on held-out tasks after training on {z["tasks"]} sources. The shared-task scores are closest for L2.</p>
    <p class="scope">Each cell shows success before and after editing. The shared tasks count toward each editor’s full source score. L1 predicts actions directly. L2 and L3 predict residuals. L1 and L2 use a soft penalty, while L3 bounds the output.</p>{table}
    <p class="scope"><b>Where did the L2 editors disagree?</b> On shared tasks, the {a["tasks"]}-source editor alone succeeded on {src["only_2"]} trials and the {z["tasks"]}-source editor alone on {src["only_112"]}. On held-out tasks, those counts were {target["only_2"]} and {target["only_112"]}. Both succeeded on {target["both"]} held-out trials and both failed on {target["neither"]}.</p>
    </div></details>
    <div class="measure"><h3>Do the extra tasks cover more of what the robot sees?</h3>
    <p>We draw the same number of views from each L2 editor’s own source tasks. With the broader set, the mean distance to the nearest source view falls by <strong>{d["distance_drop_pct"]:.1f}%</strong>. We find closer matches on average for <strong>all {h} held-out tasks</strong>.</p></div>
    <div class="wide pte-vis">{key}<div class="pte-pair">{"".join(maps)}</div>
    <p class="scope">The maps use {sum(row["episodes"] for row in d["captures"].values())} separate L2 rollouts. Both maps use the {z["tasks"]}-source L2 encoder and the same {d["queries"]:,} held-out views from that editor. We measure Euclidean distance to the nearest source view in {d["dimensions"]} dimensions before projection. We weight tasks equally across {d["repeats"]} draws of {d["subset_size"]} views per set. The maps show the first draw. We fit principal component analysis (PCA) to source views only. Each star represents one held-out task.</p></div>'''

def structure(ctx,args):
    d=ctx["data"]["transfer"]["correction_structure"]
    m=d['m']
    def xx(i): return 49+381*i/d['dimensions']
    def yy(x): return 213-188*x/100
    marks=[]
    for v in (0,25,50,75,100):
        y=yy(v)
        marks.append(f'<line x1="49" y1="{y}" x2="430" y2="{y}" stroke="#d5dfe6"/><text x="41" y="{y+5}" text-anchor="end">{v}%</text>')
    for t in (0,5,10,15,20,25,30,35):
        marks.append(f'<text x="{xx(t):.1f}" y="235" text-anchor="middle" font-weight="{700 if t==m else 400}">{t}</text>')
    marks.append(f'<path d="M{xx(m)} 25V213" stroke="#718296" stroke-dasharray="4 4"/>')
    rows=[]
    for j,(rid,recipe) in enumerate(d["recipes"].items()):
        x,y=xx(m),yy(recipe["curve"][m])
        path=" ".join(f"{xx(i):.2f},{yy(v):.2f}" for i,v in enumerate(recipe["curve"]))
        c=COLORS[j]
        shape=(f'<circle cx="{x}" cy="{y}" r="5"/>',
               f'<rect x="{x-5}" y="{y-5}" width="10" height="10"/>',
               f'<path d="M{x},{y-6}l6,11h-12Z"/>')[j]
        marks.append(f'<polyline fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" points="{path}"/><g fill="{c}" stroke="#fff" stroke-width="1.4">{shape}</g>')
        title=("Direct action","Residual","Bounded residual")[j]
        rows.append((f'<span class="pte-id" style="--pte-key:{c}"><i aria-hidden="true"></i>{rid}</span> {title}',pct(recipe['m10']),pct(recipe['full'])))
    table=tbl(['Editor',f'Variance at {m}','Success'],rows,'Variance captured by ten source directions and full-scale success on held-out tasks')
    return f'''<div class="wide pte-structure">
    <figure><figcaption>Held-out correction variance captured</figcaption>
    <svg class="pte-curves" viewBox="0 0 446 268" role="img" aria-label="Cumulative explained variance on held-out corrections. L3 reaches the most variance at ten directions. Exact values and success rates appear in the table.">{''.join(marks)}<text x="239" y="261" text-anchor="middle">Number of source directions</text></svg></figure>
    <div>{table}<p class="scope">We fit a separate basis to each editor’s {d["dimensions"]}-dimensional source corrections. The table pairs reconstruction with full-scale performance on the same {d["pairs"]} held-out starts. The frozen base scores {pct(d["base"])}. This single pass is separate from the opening comparison.</p></div>
    </div>'''

def matched(ctx,args):
    d=ctx['data']['transfer']['matched']
    n=ctx['data']['setup']['n_source']
    k=d['source']['pairs']//n
    assert k*ctx['data']['setup']['n_heldout']==d['held']['pairs']
    return f'''<p class="scope"><strong>With {k} starts per task on both sides, the result holds.</strong> Source success falls from {pct(d["source"]["full"])} to {pct(d["source"]["half"])}. We reuse the same held-out runs. The base and fixed offset use the original source subset only.</p>'''

def arm(ctx,args):
    d=ctx["data"]["transfer"]["direction"]
    rows=[]
    for name,key in [('Norm of the mean','norm_of_mean'),('Mean of the norms','mean_of_norms'),('Current magnitude','live')]:
        r=d[key]
        rows.append((name,pct(r['fixed'],2),pct(r['current'],2),points(r['estimate'],2),ci(r,2)))
    table=tbl(['Arm magnitude','Fixed direction','Current direction','Gain','95% CI (pp)'],rows,
              'Changing the arm direction with three rules for choosing its magnitude')
    m=d['mean_of_norms']; e=d['size_effect']; i=d["interaction"]
    return f'''<p>We hold the arm correction at a typical size, the average length of source corrections. Using the direction the editor chooses now raises held-out success from <strong>{pct(m["fixed"])}</strong> to <strong>{pct(m["current"])}</strong>.</p>{table}
    <p>Why does the choice of average matter? Two corrections in opposite directions can cancel when we average the vectors first. Averaging their lengths preserves the typical size of a movement.</p>
    <p class="scope">At half scale, we set translation and rotation magnitudes separately before clipping and keep the gripper edit live. With current direction, also adapting magnitude adds {points(e["estimate"],2)} (95% CI {ci(e,2)}). The change in direction gain relative to a typical fixed size is {points(i["estimate"],2)} {ci(i,2)}. Both intervals include zero.</p>'''

def readouts(ctx,args):
    d=ctx['data']
    l=d['transfer']['learner']
    cam=d['cameras']
    source_tasks=d['breadth']['n16']['sources']
    r,a=cam['R2_main'],cam['L2_main']
    windows = [('Inputs on GPU','resident'),('Including transfer to GPU','transfer'),
               ('Online, final continuation','continuation'),('Online, shorter window','short')]
    timing=tbl(['Timing window','Cached RL token','Online encoder','Readout vs. encoder'],
               [(name,f"{v['readout']:.3f}",f"{v['encoder']:.3f}",fmt((v['readout']/v['encoder']-1)*100,'+1')+'%')
                for name,key in windows for v in [l[key]]],
               'Actor updates per second for two LIBERO learners')
    return f'''<p>With the same main camera on {source_tasks} LIBERO sources, the RL-token readout (R2) reaches {pct(r["src_sr"])} on those tasks and {pct(r["ho_sr"])} on held-out ones. The corresponding online encoder reaches {pct(a["src_sr"])} and {pct(a["ho_sr"])}.</p>
    <h3>Does reusing features save time?</h3>
    <p>In a separate timing test, a cached readout processes more updates per second than the standard two-camera encoder. Both use the same replay samples.</p>{timing}
    <p class="scope">Values are actor updates per second. The first two rows give median rates excluding feature preparation, base inference and data collection. The last two include waiting for rollouts. Neither learner is faster in both online windows. These timings do not measure time to a target success rate.</p>'''

def robo(ctx,args):
    d=ctx["data"]["robotwin"]
    s,o,r=d['source'],d['other'],d['routing']
    t=d['tasks']['other']
    g=sorted(t,key=lambda k:t[k]['base']-t[k]['editor'])
    assert set(g[:3])=={'click_alarmclock','press_stapler','click_bell'}
    rows=[(name,pct(r[k]['original']['sr']),pct(r[k]['task_mean']['sr'])) for name,k in
          [('With','sup'),('Without','unsup')]]
    tab=tbl(['Task supervision','Dynamic','Task average'],rows,'Success under alternative routing choices within the same RoboTwin tasks')
    return f'''<p>On RoboTwin, an editor reads a compact RL token from frozen LingBot-VLA and selects two of four experts at each query. On the four source tasks, success rises from <strong>{pct(s["base"])}</strong> to <strong>{pct(s["editor"])}</strong> across {s["pairs"]} paired scenes.</p>
    <p>Could we choose the mixture once per task? Replacing the changing weights with their average for that task sharply reduces success, even when training uses task labels.</p>{tab}
    <p class="scope">Separate intervention at {r["updates_m"]} million critic updates, {r["scenarios"]} matched scenes per task. Averaging can activate more than two experts, so the intervention changes both who contributes and with what weight.</p>
    <p>On {o["n_tasks"]} held-out tasks, success falls from {pct(o["base"])} to {pct(o["editor"])}. The smallest drops occur on the alarm clock, bell and stapler tasks. We noticed this grouping after evaluation.</p>'''

BLOCKS={'coverage':coverage,'structure':structure,'matched':matched,'armcontrol':arm,'readouts':readouts,'robo':robo}
