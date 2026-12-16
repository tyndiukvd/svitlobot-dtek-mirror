module.exports=()=>{const c=document.getElementById('c');const cr=c.getBoundingClientRect();const R=[];
 const w=document.createTreeWalker(c,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){if(!n.textContent.trim())continue;const el=n.parentElement;const cs=getComputedStyle(el);if(cs.visibility==='hidden'||cs.display==='none'||+cs.opacity===0)continue;
  const rg=document.createRange();rg.selectNodeContents(n);for(const r of rg.getClientRects()){if(r.width<1)continue;R.push({t:n.textContent.trim().slice(0,24),fs:parseFloat(cs.fontSize),x:r.left-cr.left,y:r.top-cr.top,w:r.width,h:r.height,el})}}
 const issues=[];
 for(let i=0;i<R.length;i++){const a=R[i];if(a.fs<20)issues.push(`шрифт ${a.fs}px: «${a.t}»`);if(a.x<40||a.y<40||a.x+a.w>cr.width-40||a.y+a.h>cr.height-30)issues.push(`у краю: «${a.t}» (${Math.round(a.x)},${Math.round(a.y)})`);
  for(let j=i+1;j<R.length;j++){const b=R[j];if(a.el===b.el||a.el.contains(b.el)||b.el.contains(a.el))continue;const ox=Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x),oy=Math.min(a.y+a.h*0.8,b.y+b.h*0.8)-Math.max(a.y+a.h*0.2,b.y+b.h*0.2);if(ox>2&&oy>2)issues.push(`наложение «${a.t}» × «${b.t}»`)}}
 // pill boxes overlap
 const L=[...c.querySelectorAll('.lbz .lt')].map(e=>e.getBoundingClientRect());for(let i=0;i<L.length;i++)for(let j=i+1;j<L.length;j++){const a=L[i],b=L[j];if(a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1)issues.push('плашки смуги перекриваються')}
 L.forEach(r=>{if(r.left<cr.left+20||r.right>cr.right-20)issues.push('плашка смуги за краєм')});
 // card inner: time vs right column
 c.querySelectorAll('.card').forEach(k=>{const t=k.querySelector('.t'),rc=k.querySelector('.rc');if(t&&rc&&rc.offsetWidth){const a=t.getBoundingClientRect(),b=rc.getBoundingClientRect();const tw=t.scrollWidth>t.clientWidth+1;if(tw)issues.push('час не влазить у картку');if(b.right>k.getBoundingClientRect().right-6)issues.push('тривалість обрізана: '+rc.textContent.trim())}});
 const z=c.querySelector('.z');if(z.scrollHeight>z.clientHeight+1)issues.push('переповнення по висоті '+(z.scrollHeight-z.clientHeight)+'px');
 const minT=Math.min(...[...c.querySelectorAll('.card.off .t,.card.added .t,.card.short .t')].map(e=>parseFloat(getComputedStyle(e).fontSize)),999);
 return {cls:c.className.replace(/v[A-Z]\S*|p1|fx|opt|dv-z0/g,'').trim(),minOff:minT===999?null:minT,issues:[...new Set(issues)]}};
