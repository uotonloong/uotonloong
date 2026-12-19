'use strict';
const MS = 300000;
const charts = [...document.images].map(img=>({img,source:img.src}));
let lastCheck = Date.now(), loading = false;
async function refresh() {
  if(document.hidden || loading || Date.now()-lastCheck<MS) return;
  loading = true; lastCheck = Date.now();
  const results = await Promise.all(charts.map(async ({img,source})=>{
    const next = new Image();
    const url = new URL(source);
    url.searchParams.set('v', String(Math.floor(lastCheck/MS)));
    next.src=url.href;
    let timeout;
    try {
      await Promise.race([next.decode(),new Promise((_,reject)=>{timeout=setTimeout(reject,12000)})]);
      if(next.naturalWidth<100 || next.naturalHeight<100) return false;
      img.src=next.src;
      return true;
    } catch { return false; } finally { clearTimeout(timeout); }
  }));
  document.getElementById('status').textContent=results.every(Boolean)?'':'部分图表暂未刷新；可点击打开完整走势。';
  loading=false;
}
setInterval(refresh,MS);
document.addEventListener('visibilitychange',refresh);