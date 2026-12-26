(function(){
'use strict';
var $=function(s,r){return (r||document).querySelector(s)};
var $$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var clamp=function(v,a,b){a=a==null?0:a;b=b==null?1:b;return Math.min(b,Math.max(a,v))};
var easeIO=function(t){return .5-.5*Math.cos(Math.PI*t)};
var root=document.documentElement;
var rmq=matchMedia('(prefers-reduced-motion: reduce)');
var RM=rmq.matches;
var NS='http://www.w3.org/2000/svg';
function el(n,a,p){var e=document.createElementNS(NS,n);for(var k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e}
function rng(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;var t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}

/* ───── wordmark（線で描くロゴ） ───── */
var GL=[
  {tx:-10,ln:0,d:['M84.6 60A40 40 0 1 0 50 120A40 40 0 1 1 15.4 180']},
  {tx:116,ln:0,d:['M0 150H100A50 50 0 1 0 85.4 185.4']},
  {tx:252,ln:0,d:['M0 100V200'],dot:[0,58]},
  {tx:285,ln:0,d:['M49.65 112.5A25 25 0 1 0 28 150A25 25 0 1 1 6.35 187.5']},
  {tx:374,ln:1,d:['M100 150A50 50 0 1 0 0 150A50 50 0 1 0 100 150','M100 100V200']},
  {tx:510,ln:1,d:['M0 100V200'],dot:[0,58]},
  {tx:546,ln:1,d:['M0 40V200']},
  {tx:582,ln:1,d:['M0 100V150A50 50 0 0 0 100 150','M100 100V240A32 32 0 0 1 68 272H36']}
];
function buildWM(svg,withNib){
  svg.innerHTML='';
  if(withNib){
    var defs=el('defs',{},svg),g=el('radialGradient',{id:'nibg'},defs);
    el('stop',{offset:'0','stop-color':'#fff'},g);el('stop',{offset:'.3','stop-color':'#ffd9a8','stop-opacity':'.95'},g);el('stop',{offset:'.65','stop-color':'#ff8a5e','stop-opacity':'.45'},g);el('stop',{offset:'1','stop-color':'#ee7a3c','stop-opacity':'0'},g);
  }
  var lines=[el('g',{},svg),el('g',{},svg)];
  var out=GL.map(function(g){
    var ge=el('g',{transform:'translate('+g.tx+' 0)'},lines[g.ln]);
    var paths=g.d.map(function(d){return el('path',{d:d,pathLength:1,'class':'st'},ge)});
    var dot=g.dot?el('circle',{cx:g.dot[0],cy:g.dot[1],r:12.5,'class':'dot'},ge):null;
    var nib=null;
    if(withNib){nib=el('g',{'class':'nib'},ge);el('circle',{r:30,fill:'url(#nibg)'},nib);el('circle',{r:4.5,fill:'#fff'},nib)}
    return {paths:paths,dot:dot,nib:nib};
  });
  return {svg:svg,lines:lines,out:out};
}
function layoutWM(w){
  /* スマホでも改行せず、1行のまま縮める */
  w.svg.setAttribute('viewBox','-14 22 716 270');
  w.lines[1].removeAttribute('transform');
}
var wmHero=buildWM($('#wm'),true);
layoutWM(wmHero);
root.classList.add('wm-ok');
var drawToken=0;
function finishWM(){
  wmHero.out.forEach(function(o){o.paths.forEach(function(p){p.style.strokeDashoffset='0';p.style.opacity='1'});if(o.dot)o.dot.classList.add('pop');if(o.nib)o.nib.style.opacity=0});
  wmHero.svg.classList.add('drawn');
}
function playDraw(){
  var token=++drawToken;
  wmHero.svg.classList.remove('drawn');
  if(RM){finishWM();return}
  var tl=[],t=120;
  wmHero.out.forEach(function(o){
    if(o.dot)o.dot.classList.remove('pop');
    o.paths.forEach(function(p,pi){
      var L=p.getTotalLength(),dur=Math.max(80,L/3.6);
      p.style.strokeDashoffset='1';p.style.opacity='0';
      tl.push({o:o,p:p,L:L,start:t,dur:dur,last:pi===o.paths.length-1,done:false});
      t+=dur*.8;
    });
    t+=15;
  });
  var t0=performance.now();
  /* タブが裏でも最終形にたどり着く保険 */
  setTimeout(function(){if(token===drawToken){drawToken++;finishWM()}},t+500);
  (function frame(now){
    if(token!==drawToken)return;
    var e=now-t0,alive=false;
    tl.forEach(function(s){
      var raw=(e-s.start)/s.dur;
      if(raw<=0){alive=true;return}
      var pr=Math.min(1,raw),k=easeIO(pr);
      s.p.style.opacity='1';s.p.style.strokeDashoffset=String(1-k);
      if(pr<1){var pt=s.p.getPointAtLength(k*s.L);s.o.nib.setAttribute('transform','translate('+pt.x+' '+pt.y+')');s.o.nib.style.opacity='1';alive=true}
      else if(!s.done){s.done=true;if(s.last){s.o.nib.style.opacity='0';if(s.o.dot)s.o.dot.classList.add('pop')}}
    });
    if(alive)requestAnimationFrame(frame);else wmHero.svg.classList.add('drawn');
  })(t0);
}

/* ───── stars ───── */
(function(box){
  var r=rng(11),f=document.createDocumentFragment();
  for(var i=0;i<70;i++){
    var s=document.createElement('i'),z=(r()<.12?3:r()<.4?2:1.4).toFixed(1)+'px';
    s.style.cssText='--x:'+(r()*100).toFixed(1)+'%;--y:'+(r()*100).toFixed(1)+'%;--z:'+z+';--t:'+(3+r()*6).toFixed(1)+'s;--o:-'+(r()*8).toFixed(1)+'s';
    f.appendChild(s);
  }
  box.appendChild(f);
})($('#heroStars'));

/* ───── hero：空をめぐらせる ───── */
var hero=$('#top'),sun=$('#sun'),live=$('#live');
var PH=['dawn','noon','dusk','night'],PL={dawn:'朝',noon:'昼',dusk:'夕',night:'夜'};
var phase='dawn';
function setPhase(p,announce){
  phase=p;hero.setAttribute('data-phase',p);
  root.setAttribute('data-sky',p);
  sun.setAttribute('aria-label','空の時間をすすめる。いまは'+PL[p]);
  if(announce!==false)live.textContent='いまは、'+PL[p]+'。';
}
function burst(){
  if(RM||!sun.animate)return;
  var hr=hero.getBoundingClientRect(),sr=sun.getBoundingClientRect();
  var cx=sr.left+sr.width/2-hr.left,cy=sr.top+sr.height/2-hr.top,R=sr.width/2;
  var rp=document.createElement('i');rp.className='ripple';
  rp.style.cssText='left:'+(cx-R)+'px;top:'+(cy-R)+'px;width:'+R*2+'px;height:'+R*2+'px';
  hero.appendChild(rp);
  rp.animate([{transform:'scale(1)',opacity:.7},{transform:'scale(1.9)',opacity:0}],{duration:1300,easing:'cubic-bezier(.2,.7,.2,1)'}).onfinish=function(){rp.remove()};
  for(var i=0;i<16;i++){
    var m=document.createElement('i');m.className='mote';
    var a=Math.random()*Math.PI*2,d=R*(1.05+Math.random()*.9),sz=3+Math.random()*6;
    m.style.cssText='--sz:'+sz+'px;left:'+(cx+Math.cos(a)*R*.9)+'px;top:'+(cy+Math.sin(a)*R*.9)+'px';
    hero.appendChild(m);
    m.animate([{transform:'translate(0,0) scale(1)',opacity:1},{transform:'translate('+(Math.cos(a)*d*.8)+'px,'+(Math.sin(a)*d*.8-20)+'px) scale(.2)',opacity:0}],{duration:900+Math.random()*700,easing:'cubic-bezier(.15,.7,.25,1)'}).onfinish=(function(n){return function(){n.remove()}})(m);
  }
}
sun.addEventListener('click',function(){setPhase(PH[(PH.indexOf(phase)+1)%4]);burst()});
(function(){var h=new Date().getHours();setPhase(h>=4&&h<10?'dawn':h<16&&h>=10?'noon':h>=16&&h<19?'dusk':'night',false)})();

var heroVisible=true,hpx=0,hpy=0,tpx=0,tpy=0,hloop=false;
if(matchMedia('(hover:hover) and (pointer:fine)').matches){
  hero.addEventListener('pointermove',function(e){
    var r=hero.getBoundingClientRect();tpx=(e.clientX-r.left)/r.width-.5;tpy=(e.clientY-r.top)/r.height-.5;
    if(!hloop&&!RM){hloop=true;requestAnimationFrame(hstep)}
  });
}
function hstep(){
  hpx+=(tpx-hpx)*.07;hpy+=(tpy-hpy)*.07;
  hero.style.setProperty('--px',hpx.toFixed(4));hero.style.setProperty('--py',hpy.toFixed(4));
  if(Math.abs(tpx-hpx)+Math.abs(tpy-hpy)>.0008&&heroVisible)requestAnimationFrame(hstep);else hloop=false;
}

/* ───── スクロールで太陽が沈む ───── */
var ticking=false;
function update(){ticking=false;var y=scrollY,H=innerHeight;hero.style.setProperty('--hs',clamp(y/H,0,1.2).toFixed(3));heroVisible=y<H*1.1}
addEventListener('scroll',function(){if(!ticking){ticking=true;requestAnimationFrame(update)}},{passive:true});
rmq.addEventListener&&rmq.addEventListener('change',function(e){RM=e.matches;if(RM)finishWM();update()});

update();
requestAnimationFrame(function(){root.classList.add('ready');playDraw()});
})();
