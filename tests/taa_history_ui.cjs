const {app,BrowserWindow}=require('electron');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const html=fs.readFileSync(process.env.HABITAT_TEST_HTML || 'docs/index.html','utf8');
const start=html.indexOf('  function ledComposeFrame(g, scene, T, isLoop, W, H, cache, transparent) {');
const end=html.indexOf('\n  function ledComposeFrameRaw(',start);
if(start<0||end<0)throw Error('Cannot find compositor');
const source=html.slice(start,end);
app.whenReady().then(async()=>{
 const win=new BrowserWindow({show:false});
 await win.loadURL('about:blank');
 const result=await win.webContents.executeJavaScript(`(()=>{
  window.__habTAA=.35;window.__habSS=1;
  function ledComposeFrameRaw(g,scene){g.fillStyle=scene.color;g.fillRect(0,0,4,4)}
  ${source}
  const c=document.createElement('canvas');c.width=c.height=4;const g=c.getContext('2d');
  const a={color:'red',range:{start:0,end:10}},b={color:'blue',range:{start:0,end:10}};
  const pixel=()=>Array.from(g.getImageData(0,0,1,1).data);
  ledComposeFrame(g,a,0,false,4,4,[]);
  a.color='blue';ledComposeFrame(g,a,.003,false,4,4,[]);const consecutive=pixel();
  a.color='red';ledComposeFrame(g,a,.006,false,4,4,[]);
  ledComposeFrame(g,b,0,false,4,4,[]);const newScene=pixel();
  b.color='red';ledComposeFrame(g,b,.003,false,4,4,[]);
  b.color='blue';ledComposeFrame(g,b,.9,false,4,4,[]);const seek=pixel();
  b.color='red';ledComposeFrame(g,b,.91,false,4,4,[]);
  window.__habTAA=0;b.color='blue';ledComposeFrame(g,b,.913,false,4,4,[]);
  window.__habTAA=.35;ledComposeFrame(g,b,.916,false,4,4,[]);const reenabled=pixel();
  b.color='red';ledComposeFrame(g,b,.924,false,4,4,[]);const fps12=pixel();
  return {consecutive,newScene,seek,reenabled,fps12};
 })()`);
 console.log(JSON.stringify(result));
 assert.ok(result.consecutive[0]>0,'consecutive frames should use history');
 assert.equal(result.newScene[0],0,'new scene must not use old history');
 assert.equal(result.seek[0],0,'time jump must not use old history');
 assert.equal(result.reenabled[0],0,'re-enabled TAA must not use old history');
 assert.ok(result.fps12[2]>0,'12 fps sequential frames should use history');
 app.exit(0);
}).catch(e=>{console.error(e);app.exit(1)});
