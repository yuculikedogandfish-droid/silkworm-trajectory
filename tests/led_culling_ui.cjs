const {app,BrowserWindow}=require('electron');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const fixture=process.env.HABITAT_TEST_PROJECT ? JSON.parse(fs.readFileSync(process.env.HABITAT_TEST_PROJECT,'utf8')) : null;
app.whenReady().then(async()=>{
 const win=new BrowserWindow({show:false,webPreferences:{backgroundThrottling:false,partition:'led-culling-regression'}});
 await win.loadFile(path.resolve(process.env.HABITAT_TEST_HTML || 'docs/index.html'));
 const result=await win.webContents.executeJavaScript(`(()=>{
  const S=window.__studioHabitat;const fixture=${JSON.stringify(fixture)};
  if(fixture) S.import(fixture);
  else {
   const doc=S.export();doc.agents=[];doc.timeline.rangeStart=0;doc.timeline.rangeEnd=350;doc.camFollow=false;doc.cam={x:0,y:0,w:120,h:120};doc.camTrack=[];S.import(doc);
   for(const id of ['habMosaicCols','habMosaicRows'])document.getElementById(id).value='3';
   document.getElementById('habAddMosaic').click();
  }
  const scene=S.ledScene(),cache=[],c=document.createElement('canvas');c.width=c.height=320;const g=c.getContext('2d');window.__habTAA=0;
  const result=[];
  for(const t of [150,180,220,300]){
   const position=(t-scene.range.start)/(scene.range.end-scene.range.start);
   window.__ledCullOff=true;S.ledCompose(g,scene,position,false,320,320,cache);const baseline=g.getImageData(0,0,320,320).data;
   window.__ledCullOff=false;S.ledCompose(g,scene,position,false,320,320,cache);const optimized=g.getImageData(0,0,320,320).data;
   let changed=0;for(let i=0;i<baseline.length;i++)if(baseline[i]!==optimized[i])changed++;
   result.push({t,changed});
  }
  return {count:S.agents().length,result};
 })()`);
 console.log(JSON.stringify(result));
 assert.ok(result.count>0);
 for(const row of result.result)assert.equal(row.changed,0,JSON.stringify(row));
 app.exit(0);
}).catch(error=>{console.error(error);app.exit(1)});
