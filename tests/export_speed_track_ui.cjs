const {app,BrowserWindow}=require('electron');
const assert=require('node:assert/strict');
const path=require('node:path');
app.whenReady().then(async()=>{
 const win=new BrowserWindow({show:false,webPreferences:{backgroundThrottling:false,partition:'test-export-speed-track'}});
 await win.loadFile(path.resolve(process.env.HABITAT_TEST_HTML || 'docs/index.html'));
 const result=await win.webContents.executeJavaScript(`(()=>{
  const S=window.__studioHabitat;
  let doc=S.export();doc.agents=[];doc.speedTrack=[];doc.wormTrack=[];
  doc.timeline={mode:'all',interval:2,speed:.05,rangeStart:0,rangeEnd:350,tail:3};
  S.import(doc);
  for(const id of ['habMosaicCols','habMosaicRows'])document.getElementById(id).value='1';
  document.getElementById('habAddMosaic').click();
  doc=S.export();
  doc.timeline.rangeStart=0;doc.timeline.rangeEnd=350;
  doc.speedTrack=[{t:0,v:.05,e:'linear'},{t:215,v:.05,e:'linear'},{t:300,v:1,e:'linear'}];
  S.import(doc);
  const canvas=document.createElement('canvas');canvas.width=canvas.height=64;
  const g=canvas.getContext('2d'),slider=document.getElementById('habTime');
  function sample() {
    const scene=S.ledScene(),cache=[],samples=[];
    for(const t of [10,150,220,240,260]){
      slider.value=String(t);slider.dispatchEvent(new Event('input',{bubbles:true}));slider.dispatchEvent(new Event('change',{bubbles:true}));
      const preview=S.agents().find(a=>a.kind==='weave').u;
      S.ledCompose(g,scene,(t-scene.range.start)/(scene.range.end-scene.range.start),false,64,64,cache);
      samples.push({t,preview,exported:cache[0].u});
    }
    return {samples,track:scene.speedTrack};
  }
  const keyed=sample();
  doc.speedTrack=[];S.import(doc);const legacy=sample();
  doc.speedTrack=[{t:0,v:.05,e:'linear'},{t:215,v:.05,e:'inout'},{t:300,v:1,e:'linear'}];
  doc.agents[0].weave.duration=12;doc.agents[0].weave.shortMode='cut';doc.agents[0].speedScale=1.7;
  S.import(doc);const cut=sample();
  return {keyed,legacy,cut};
 })()`);
 console.log(JSON.stringify(result));
 assert.equal(result.keyed.track.length,3,'exported scene must carry speed keys');
 assert.equal(result.legacy.track.length,0,'unkeyed scenes stay unkeyed');
 for(const group of Object.values(result))for(const s of group.samples)assert.ok(Math.abs(s.preview-s.exported)<0.0001,JSON.stringify(s));
 app.exit(0);
}).catch(e=>{console.error(e);app.exit(1)});
