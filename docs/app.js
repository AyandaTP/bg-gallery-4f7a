(function(){
const G=window.GALLERY,$=s=>document.querySelector(s);
const main=$('#main'),tabs=$('#tabs'),all=[];
G.brands.forEach(([bid,bn])=>{
  const ps=G.posts.filter(p=>p.brand===bid);if(!ps.length)return;
  tabs.insertAdjacentHTML('beforeend','<a href="#'+bid+'">'+bn+'</a>');
  let h='<section class="brand" id="'+bid+'"><h2>'+bn+'</h2>';
  ps.forEach(p=>{
    h+='<div class="post">';
    p.slides.forEach((s,i)=>{const n=all.push(s.src)-1;
      h+='<button data-i="'+n+'" aria-label="'+bn+', post '+(ps.indexOf(p)+1)+', slide '+(i+1)+', open full size"><img src="'+s.src+'" width="'+s.w+'" height="'+s.h+'" alt="" loading="lazy" decoding="async"></button>'});
    h+='</div>';
  });
  main.insertAdjacentHTML('beforeend',h+'</section>');
});
const lb=$('#lb'),im=$('#lb-img');let idx=0,last=null;
function show(){im.src=all[idx];[1,-1].forEach(d=>{new Image().src=all[(idx+d+all.length)%all.length]})}
function open(i,el){idx=i;last=el;lb.hidden=false;document.body.style.overflow='hidden';show();lb.querySelector('.lb-close').focus()}
function close(){lb.hidden=true;document.body.style.overflow='';im.removeAttribute('src');last&&last.focus()}
function step(d){idx=(idx+d+all.length)%all.length;show()}
document.addEventListener('click',e=>{const b=e.target.closest('.post button');if(b)open(+b.dataset.i,b);else if(e.target===lb)close()});
lb.querySelector('.lb-close').onclick=close;lb.querySelector('.prev').onclick=()=>step(-1);lb.querySelector('.next').onclick=()=>step(1);
document.addEventListener('keydown',e=>{if(lb.hidden)return;if(e.key==='Escape')close();else if(e.key==='ArrowLeft')step(-1);else if(e.key==='ArrowRight')step(1)});
let sx=null;lb.addEventListener('touchstart',e=>{sx=e.touches[0].clientX},{passive:true});
lb.addEventListener('touchend',e=>{if(sx===null)return;const d=e.changedTouches[0].clientX-sx;if(Math.abs(d)>50)step(d<0?1:-1);sx=null});
})();
