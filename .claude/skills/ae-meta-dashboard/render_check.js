// usage: node render_check.js FILE.html OUT.png   (prints scrollWidth; 1280 means no horizontal overflow)
const {chromium}=require('playwright');const path=require('path');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:900}});
const errs=[];p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()=='error')errs.push(m.text())});
await p.goto('file://'+path.resolve(process.argv[2]));await p.waitForTimeout(800);
await p.screenshot({path:process.argv[3]||'render.png',fullPage:true});
const w=await p.evaluate(()=>document.documentElement.scrollWidth);
const svg=await p.evaluate(()=>!!document.querySelector('#daily svg'));
console.log('scrollWidth',w,'chart',svg?'ok':'MISSING',errs.length?'errors: '+errs.join(' | '):'no JS errors');
const m=await b.newPage({viewport:{width:390,height:800}});await m.goto('file://'+path.resolve(process.argv[2]));await m.waitForTimeout(500);
console.log('mobile scrollWidth',await m.evaluate(()=>document.documentElement.scrollWidth));
await b.close();process.exit(errs.length||!svg?1:0)})();
