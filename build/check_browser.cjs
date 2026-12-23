/* Optional smoke test for the offline copy. Requires playwright-core and Chromium. */
const {chromium} = require('playwright-core');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const base=process.argv[2] || path.resolve(__dirname,'..');
const home=pathToFileURL(path.resolve(base,'index.html')).href;
const data=JSON.parse(fs.readFileSync(path.resolve(base,'data/site_data.json'),'utf8'));
const resources=JSON.parse(fs.readFileSync(path.resolve(base,'data/site.json'),'utf8')).links;
const unexpected=[], browserErrors=[];
async function checkReleaseLinks(page) {
  const nav=page.locator('header nav.links');
  assert.equal(await nav.locator('a.btn-primary').getAttribute('href'),resources.arxiv);
  assert.equal(await page.locator('a[href*=".pdf" i]').count(),0);
  for(const [key,label] of [['arxiv_v2','arXiv v2'],['code','Code']]){
    if(resources[key]!=='soon')continue;
    const button=nav.getByRole('button',{name:label+' is coming soon',exact:true});
    assert(await button.isVisible() && await button.isDisabled());
    assert.equal(await button.locator('small').innerText(),'Coming soon');
  }
  const positions=await nav.locator('.btn-soon').evaluateAll(buttons=>buttons.map(b=>b.offsetTop));
  assert(new Set(positions).size<=1,'Keep the two release notices on the same row');
}
async function pageAt(browser,width,opts={}) {
  const page=await browser.newPage({viewport:{width,height:840},...opts});
  page.setDefaultTimeout(6000);
  page.on('pageerror',e=>browserErrors.push(e.message));
  page.on('request',r=>{if(/^https?:/i.test(r.url()))unexpected.push(r.url());});
  await page.goto(home);
  await page.evaluate(()=>document.fonts.ready);
  return page;
}
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined});
 try{
  for(const width of [320,390,768,1024,1366,1920]){
   const page=await pageAt(browser,width,{reducedMotion:'reduce'});
   await page.waitForFunction(()=>window.pteReady);
   const fits=()=>page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth);
   assert(await fits(),width+' overflowed');
   await checkReleaseLinks(page);
   assert.equal(await page.title(),data.paper.title);
   assert.equal(await page.locator('meta[property="og:title"]').getAttribute('content'),data.paper.title);
   assert.equal(await page.locator('.masthead h1').innerText(),data.paper.main_title);
   assert.equal(await page.locator('.masthead .subtitle').innerText(),data.paper.subtitle);
   assert.equal(await page.locator('.matters-table a[href="#adaptation"]').count(),1);
   const runs=data.v2.paired;
   const values=Object.keys(runs.source.runs).flatMap(key=>
     [Math.abs(runs.source.runs[key].difference),runs.held.runs[key].difference]);
   const bars=await page.locator('.paired-line i').evaluateAll(els=>els.map(el=>{
     const r=el.parentElement.getBoundingClientRect();
     const label=el.parentElement.querySelector('small').getBoundingClientRect();
     return [el.getBoundingClientRect().width, label.left>=r.left-1 && label.right<=r.right+1];
   }));
   assert.equal(bars.length,values.length);
   const pxPerPoint=Math.max(...bars.map(b=>b[0]))/Math.max(...values);
   assert(pxPerPoint>0);
   for(const [i,[w,fitsCell]] of bars.entries()){
     assert(fitsCell,width+' paired label clipped '+i);
     assert(Math.abs(w-values[i]*pxPerPoint)<0.17,width+' paired bars have different scales');
   }
   assert.equal(await page.locator('#film-rescues').evaluate(v=>v.paused&&v.currentTime===0),true);
   assert.equal(await page.locator('header .logos img').count(),4);
   assert.equal(await page.locator('footer .logos img').count(),0);
   assert(await page.locator('header .logos img').evaluateAll(els=>els.every(x=>x.offsetWidth>12&&x.offsetHeight>10&&x.getBoundingClientRect().bottom<document.querySelector('header .links').getBoundingClientRect().top)));
   assert.equal(await page.locator('button.task').count(),Object.keys(data.atlas).length);
   for(const key of ['L1','L2','L3']){
    await page.locator('[data-editor="'+key+'"]').click();
    for(const set of ['source','held']){
      const ref=data.v2.reference[set].results[key];
      assert.equal(await page.locator('[data-total="'+set+'"]').innerText(),ref.sr.toFixed(1)+'%');
      assert.equal(await page.locator('[data-hit="'+set+'"]').innerText(),String(ref.ge80));
    }
   }
   const first=page.locator('button.task').first();
   await first.focus();await page.keyboard.press('ArrowRight');
   assert.match(await page.locator('.atlas-inspect').innerText(),/#1 ·/);
   await page.locator('[data-task^="#112 "]').click();
   const selected=data.atlas.t112;
   assert((await page.locator('.atlas-inspect').innerText()).includes('Base '+selected.Base+'% → L3 '+selected.L3+'%'));
   const cov=data.transfer.visual_coverage;
   assert.deepEqual(cov.panels,cov.comparisons.L2);
   assert.equal(cov.views,"L2");
   assert.equal(cov.encoder,"L2");
   assert.equal(cov.queries,cov.captures.held.views);
   const comparisonText=await page.locator('#experience').innerText();
   assert(comparisonText.includes(cov.distance_drop_pct.toFixed(1)+'%'));
   assert(comparisonText.includes("all "+cov.tasks_closer+" held-out tasks"));
   assert.equal(Object.values(cov.captures).reduce((a,r)=>a+r.episodes,0),396);
   const coverageCopy=await page.locator("#experience .pte-vis").innerText();
   assert(coverageCopy.includes(cov.queries.toLocaleString('en-US')+" held-out views"));
   assert(!coverageCopy.includes("L3"));
   assert.deepEqual(await page.locator('.reference-scores b').allTextContents(),
      ['source','held'].map(group=>data.v2.reference[group].results.L1.sr.toFixed(2)+'%'));
   const projections=page.locator('#experience .pte-panel');
   const trialGroups=page.locator('#experience .pte-result');
   assert.equal(await projections.count(),2);
   assert.equal(await trialGroups.count(),2);
   for(const [i,name] of ['n2','n112'].entries()) {
    const rec=cov.panels[name];
    const projection=projections.nth(i);
    assert.equal(await projection.locator('circle').count(),cov.subset_size);
    assert.equal(await projection.locator('polygon').count(),data.setup.n_heldout);
    assert.equal(await projection.locator('figcaption b').innerText(),rec.distance.toFixed(3));
    for(const [j,[key,n]] of [['common',cov.common_trials],['ho',cov.held_trials]].entries()) {
      const run=trialGroups.nth(j).locator('.pte-run').nth(i);
      assert.equal(await run.locator('b').innerText(),rec[key+'_sr'].toFixed(1)+'%');
      assert.equal(await run.locator('.pte-count').innerText(),
        rec[key+'_wins'].toLocaleString('en-US')+' / '+n.toLocaleString('en-US'));
    }
   }
   const recipes=page.locator('#experience .pte-recipes');
   assert.equal(await recipes.evaluate(el=>el.open),false);
   await recipes.locator('summary').click();
   assert(await recipes.locator('table').isVisible());
   const rows=recipes.locator('tbody tr');
   assert.equal(await rows.count(),6);
   for(const [i,id] of ['L1','L2','L3'].entries()){
    for(const [j,name] of ['n2','n112'].entries()){
     const rec=cov.comparisons[id][name];
     const row=rows.nth(i*2+j);
     assert.equal(await row.locator('th').textContent(),id+' · '+rec.tasks+' sources');
     assert.deepEqual(await row.locator('td').allTextContents(),
      [['src_base','src_sr'],['common_base','common_sr'],['base','ho_sr']].map(
       ([b,e])=>rec[b].toFixed(2)+'% → '+rec[e].toFixed(2)+'%'));
    }
   }
   await recipes.locator('summary').click();
   assert.equal(await page.locator('#structure polyline').count(),3);
   const structRows=page.locator('#structure table tbody tr');
   for(const [i,rid] of ['L1','L2','L3'].entries()){
    const v=data.transfer.correction_structure.recipes[rid];
    const row=await structRows.nth(i).locator('td').allTextContents();
    assert.deepEqual(row,[v.m10.toFixed(1)+'%',v.full.toFixed(1)+'%']);
   }
   assert.equal(await page.locator('#bounds>.measure table tbody tr').count(),2);
   assert.equal(await page.locator('#context>.measure table').count(),2);
   const baseStudy=page.locator('#changes-eight');
   const studyTables=baseStudy.locator('.evidence-table');
   assert.equal(await baseStudy.evaluate(s=>s.open),false);
   assert.equal(await studyTables.count(),3);
   assert.equal(await studyTables.first().isVisible(),false);
   assert.equal(await page.locator('#bounds [data-v^="eight."]:not(#changes-eight *)').count(),0);
   assert.equal(await page.locator('#bounds > .measure [data-v="setup.n_source"]').innerText(),String(data.setup.n_source));
   assert.equal(await page.locator('#bounds > .measure [data-v="setup.n_heldout"]').innerText(),String(data.setup.n_heldout));
   await baseStudy.locator('summary').click();
   assert.equal(await studyTables.first().isVisible(),true);
   assert(await fits(),width+' overflowed with the base study open');
   await baseStudy.locator('summary').press('Enter');
   assert.equal(await baseStudy.evaluate(s=>s.open),false);
   await page.evaluate(()=>document.querySelectorAll('details').forEach(d=>d.open=true));
   assert(await fits(),width+' overflowed with details open');
   const groups=baseStudy.locator('.evidence-table');
   const checkpointRows=await groups.nth(0).locator('tbody tr').allTextContents();
   assert.equal(checkpointRows.length,6);
   const names={Base:'None',E_A8:'SFT',E_B8:'GRPO'};
   let pos=0;
   for(const base of ['SFT','GRPO']){
     for(const [editor,name] of Object.entries(names)){
       const result=data.eight[base][editor];
       assert.equal(result.source.starts_per_task,18);
       assert.equal(result.held.starts_per_task,18);
       assert.equal(checkpointRows[pos++],base+name+result.source.success_percent.toFixed(2)+'%'+result.held.success_percent.toFixed(2)+'%');
     }
   }
   assert.equal(await groups.nth(1).locator('tbody tr').count(),4);
   assert.equal(await groups.nth(2).locator('tbody tr').count(),4);
   assert.equal(await page.locator('#changes-eight table').first().isVisible(),true);
   assert.equal(await page.locator('img').evaluateAll(els=>Promise.all(els.map(e=>{e.loading="eager";return e.decode().then(()=>e.naturalWidth>0)})).then(ok=>ok.every(Boolean))),true);
   const teaser=page.locator('#grasp');
   const row=data.atlas.t102;
   assert.equal(row.group,'held');
   const total=data.setup.states*data.setup.passes;
   assert((await teaser.textContent()).includes('Base '+row.Base+'/'+total+' → L1 '+row.L1+'/'+total));
   assert.equal(await page.locator('#overview a[href="#grasp"]').count(),1);
   assert.equal(await teaser.locator('.teaser-zoom > img').isVisible(),width>820);
   assert.equal(await teaser.locator('.teaser-mobile').isVisible(),width<=820);
   if(width<=820){
    const panels=await teaser.locator('.teaser-mobile > span[style]').evaluateAll(els=>els.map(el=>{
     const r=el.getBoundingClientRect();
     return [r.width, r.height, getComputedStyle(el).backgroundImage];
    }));
    assert.equal(panels.length,6);
    for (const [w,h,url] of panels) assert(w>175 && h>85 && url.endsWith('/assets/img/teaser.webp")'));
   }
   const copy=await page.locator('body').textContent();
   assert(!/editor-held-out|further unseen|\bunseen tasks?\b|12 other tasks|\bHeld out\b/.test(copy));
   assert(copy.includes('held out from editor pretraining'));
   assert(copy.includes('Three of the '+data.setup.n_heldout+' held-out tasks become target tasks'));
   await page.locator('#gallery .picker a').last().click();
   assert(await page.locator('#clip-g-c10').isVisible());
   assert(await fits());
   if(width===390){
    await page.locator('.film-rescues button').click();
    await page.waitForFunction(()=>document.querySelector('#film-rescues').currentTime>0);
    await page.locator('.film-rescues button').click();
    assert(await page.locator('#film-rescues').evaluate(v=>v.paused));
   }
   await page.close();
   console.log(width,'px OK · motion preference, editor rates, keyboard, drawers, gallery, images');
  }
  const p=await pageAt(browser,1366);
  const m=p.locator('#film-rescues'), n=p.locator('#film-mug');
  await p.waitForFunction(()=>document.querySelector('#film-rescues').currentTime>0);
  assert(await m.evaluate(v=>v.muted&&v.videoWidth===1158&&v.videoHeight===770));
  await p.locator('.film-rescues button').click();
  await n.scrollIntoViewIfNeeded();
  await p.waitForFunction(()=>document.querySelector('#film-mug').currentTime>0);
  assert(await n.evaluate(v=>v.muted&&v.videoWidth===1452&&v.videoHeight===480));
  await m.scrollIntoViewIfNeeded();
  await p.waitForFunction(()=>document.querySelector('#film-mug').paused);
  assert(await m.evaluate(v=>v.paused));
  await p.locator('.film-rescues button').click();
  await p.waitForFunction(()=>!document.querySelector('#film-rescues').paused);
  await p.close();
  for(const [width,height] of [[844,390],[390,844],[1366,850]]){
   const page=await pageAt(browser,width,{viewport:{width,height},reducedMotion:"reduce"});
   const ids=await page.locator(".rail a").evaluateAll(links=>links.map(a=>a.hash));
   for(const id of [...ids,...ids.slice(0,-1).reverse()]){
     await page.evaluate(id=>document.querySelector(id).scrollIntoView({behavior:"instant"}),id);
     await page.waitForFunction(id=>{
       const current=document.querySelector('.rail a[aria-current="true"]');
       if(!current || current.hash!==id)return false;
       const box=current.getBoundingClientRect();
       return box.left>=-1 && box.right<=innerWidth+1;
     },id);
   }
   await page.close();
  }
  console.log('OK · section links in portrait, landscape and desktop, including the final citation');
  const plain=await pageAt(browser,375,{javaScriptEnabled:false});
  await checkReleaseLinks(plain);
  assert(await plain.locator('#film-rescues[controls]').isVisible());
  assert.equal(await plain.locator('table.evidence-table tbody tr').count()>=130,true);
  assert(await plain.locator('.scale-row.held').isVisible());
  assert(await plain.locator('.reference-scores').isVisible());
  await plain.close();
  assert.deepEqual(browserErrors,[]);assert.deepEqual(unexpected,[]);
  console.log('OK · silent autoplay, offscreen pause, pause memory, offline fallback, no requests to remote hosts');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});
