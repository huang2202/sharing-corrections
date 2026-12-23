/* Render a link preview from the same title, replay poster and paired results as the page. */
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||undefined});
  try{
    const page=await browser.newPage({viewport:{width:1200,height:630},reducedMotion:'reduce'});
    await page.goto(pathToFileURL(path.join(root,'index.html')).href);
    await page.waitForFunction(()=>window.pteReady);
    await page.evaluate(()=>{
      const title=document.querySelector('.masthead h1');
      const subtitle=document.querySelector('.masthead .subtitle');
      const intro=document.querySelector('.story-intro');
      const film=document.querySelector('.film-rescues');
      const video=film.querySelector('video');
      const img=new Image();
      img.src=video.poster;
      img.alt=video.getAttribute('aria-label');
      video.replaceWith(img);
      film.querySelector('figcaption').remove();
      intro.querySelector('h2').remove();
      intro.querySelector('p:not([class])').remove();
      document.body.replaceChildren(title,subtitle,film,intro);
    });
    await page.addStyleTag({content:`
      body{box-sizing:border-box;display:grid;grid-template-columns:642px 1fr;column-gap:45px;align-items:center;
        grid-template-rows:82px 48px 1fr;height:630px;padding:26px 52px 28px 32px;border-top:8px solid var(--accent)}
      body>h1,body>.subtitle{grid-column:span 2;text-align:center;margin:0 0 0 20px}
      body>h1{color:var(--accent);font-weight:740;font-size:66px;letter-spacing:-.047em;line-height:1.1}
      body>.subtitle{font-size:26px;line-height:1.2;color:#143554;letter-spacing:-.02em}
      body>.film{width:100%;grid-template-columns:103px 1fr;gap:10px;align-items:stretch;grid-template-rows:auto auto}
      .film img{width:100%;grid-column:2;grid-row:2;display:block}
      body>.film .film-cols,body>.film .film-labels,.film-labels em{font-size:16px}
      body>.story-intro .eyebrow{font-size:16px;letter-spacing:.08em}
      body>.story-intro .reference-scores{margin:17px 0 6px}
      body>.story-intro .reference-scores dt{font-size:22px}
      body>.story-intro .reference-scores dd{font-size:49px;line-height:1.2}
      body>.story-intro .score-note,body>.story-intro .scope{font-size:16px;line-height:1.35}
    `});
    await page.evaluate(async()=>{await document.fonts.ready;await document.querySelector('img').decode()});
    assert(await page.evaluate(()=>[...document.body.children].every(el=>{
      const box=el.getBoundingClientRect();return box.top>=0 && box.left>=0 && box.right<=1200 && box.bottom<=630;
    })));
    await page.screenshot({path:path.join(root,'assets/img/pretrain-the-editor.jpg'),quality:93});
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
