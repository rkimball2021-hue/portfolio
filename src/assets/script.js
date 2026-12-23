// Progressive enhancements for the project index, drawings and case studies.
const menu = document.getElementById("menu");
const links = document.getElementById("nav-links");
const nav = menu.closest("nav");
menu.hidden = false;
const closeMenu = () => menu.setAttribute("aria-expanded", "false");
menu.addEventListener("click", () => {
  const opening = menu.getAttribute("aria-expanded") !== "true";
  menu.setAttribute("aria-expanded", String(opening));
  if (opening) links.querySelector("a").focus({ preventScroll: true });
});
document.addEventListener("click", event => {
  if (!menu.contains(event.target)) closeMenu();
});
nav.addEventListener("focusout", event => {
  if (!nav.contains(event.relatedTarget)) closeMenu();
});
nav.addEventListener("keydown", event => {
  if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
    closeMenu();
    menu.focus();
  }
});
matchMedia("(max-width: 740px)").addEventListener("change", closeMenu);

const views = document.querySelector(".options");
if (views) {
  views.hidden = false;
  const buttons = [...views.querySelectorAll("button")];
  const select = button => {
    for (const option of buttons) {
      const active = option === button;
      option.setAttribute("aria-pressed", String(active));
      const panel = document.getElementById(option.getAttribute("aria-controls"));
      panel.hidden = !active;
      if (active) panel.querySelector("img").loading = "eager";
    }
  };
  buttons.forEach((button, i) => {
    button.addEventListener("click", () => select(button));
    button.addEventListener("keydown", event => {
      if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      const offset = event.key === "ArrowLeft" ? -1 : 1;
      const next = buttons[(i + buttons.length + offset) % buttons.length];
      next.focus();
      select(next);
    });
  });
}

// Preserve links to individual technical sections, including the previous site's anchors.
function revealAnchor() {
  const target = document.getElementById(location.hash.slice(1));
  if (target?.matches("details")) target.open = true;
}
revealAnchor();
window.addEventListener("hashchange", revealAnchor);

// Filters start on the selected work and can be linked directly.
const filter = document.querySelector('.filters');
if (filter) {
  const rows=[...document.querySelectorAll('.project-list .row')];
  const options=[...filter.querySelectorAll('button')];
  const toggle=document.querySelector('.list-end');
  const caption=toggle.firstChild.textContent;
  filter.hidden=false;
  const pick=(group, updateAddress=true)=>{
    const selected=options.find(el=>el.dataset.filter===group);
    if (!selected) return;
    for (const el of options) el.setAttribute('aria-pressed', String(el===selected));
    let count=0;
    for (const row of rows) {
      row.hidden=group!=='all'&&!row.dataset.group.split(' ').includes(group);
      if(!row.hidden) count++;
    }
    toggle.hidden=false;
    toggle.firstChild.textContent=(group==='all'?'Show selected projects ':caption);
    toggle.classList.toggle('collapse',group==='all');
    document.getElementById('filter-status').textContent=count+' projects shown';
    if (updateAddress) history.replaceState(null, '', '#'+(group==='featured'?'projects':group+'-work'));
  };
  const loadFilter=()=>{
    const group=location.hash.slice(1).replace('-work','');
    if (['all','mechanical','ai'].includes(group)) {
      pick(group,false);
      document.getElementById('projects').scrollIntoView();
    } else if (group==='projects') pick('featured',false);
  };
  pick('featured',false);
  loadFilter();
  window.addEventListener('hashchange',loadFilter);
  for(const el of options) el.addEventListener('click',()=>pick(el.dataset.filter));
  toggle.addEventListener('click',()=>{
    const active=toggle.classList.contains('collapse')?'featured':'all';
    pick(active);
    filter.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
    document.getElementById('projects').scrollIntoView();
  });
}

// The viewer uses pocket floors, fillet radii and holes measured on the imported STEP solids.
for (const widget of document.querySelectorAll('[data-cnc]')) {
  const records=JSON.parse(widget.getAttribute('data-cnc'));
  const canvas=widget.querySelector('canvas');
  const ctx=canvas.getContext('2d');
  const reset=widget.querySelector('[data-reset]');
  const labels=widget.querySelector('.cnc-notes');
  const desc=widget.querySelector('.cnc-state');
  let call=0, stage=1, yaw=.43, pitch=.71, origin=null;
  const outline='#1b252b';
  const rgb=(n,sat=1)=>'rgb('+Math.round(n-9*sat)+','+Math.round(n)+','+Math.round(n+12*sat)+')';
  const ring=(x,y,w,h,r)=>{
    if(!r)return [[x-w/2,y-h/2],[x+w/2,y-h/2],[x+w/2,y+h/2],[x-w/2,y+h/2]];
    const points=[],steps=26;
    for(let k=0;k<4;k++){
      const bx=x+(k===0||k===3?1:-1)*(w/2-r);
      const by=y+(k<2?1:-1)*(h/2-r);
      for(let j=0;j<=steps;j++){
        const theta=(k+j/steps)*Math.PI/2;
        points.push([bx+r*Math.cos(theta),by+r*Math.sin(theta)]);
      }
    }
    return points;
  };
  function draw(){
    // The dimension change preceded both fillets. Their calls completed at
    // +29.19 and +30.98 seconds. Preserve square corners until each edit.
    const rec=(call>=8&&call<=12)?{...records[1],pockets:records[1].pockets.map((p,i)=>
      (call===12&&i===0)?p:[...p.slice(0,5),0])}:records[stage===2?3:stage];
    const [x0,y0,z0,x1,y1]=rec.extents;
    const sn=Math.sin(yaw),cs=Math.cos(yaw),sp=Math.sin(pitch),cp=Math.cos(pitch);
    const scale=Math.min(3.9,556/(120*Math.abs(cs)+80*Math.abs(sn)),389/((120*Math.abs(sn)+80*Math.abs(cs))*sp+30*cp));
    const map=(point,z=0)=>[330+(point[0]*cs+point[1]*sn)*scale,
      232+((point[0]*sn-point[1]*cs)*sp-(z+15)*cp)*scale];
    ctx.setTransform(canvas.width/660,0,0,canvas.height/470,0,0);
    ctx.clearRect(0,0,660,470);
    ctx.lineJoin='round';
    const gradient=(x1,y1,x2,y2,colors)=>{
      const g=ctx.createLinearGradient(x1,y1,x2,y2);
      colors.forEach((color,k)=>g.addColorStop(k/(colors.length-1),color));
      return g;
    };
    function poly(vertices,fill,stroke,width=1){
      ctx.beginPath();
      vertices.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
      ctx.closePath();
      if(fill){ctx.fillStyle=fill;ctx.fill()}
      if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}
    }
    const top=ring(0,0,x1-x0,y1-y0,0);
    const upper=top.map(v=>map(v)),lower=top.map(v=>map(v,z0));
    ctx.save();ctx.shadowColor='#20283239';ctx.shadowBlur=27;ctx.shadowOffsetY=13;
    poly(lower,'#c2c4bd');ctx.restore();
    const sides=(pts,deep,inside,accent)=>{
      const n=pts.length;
      for(let i=0;i<n;i++){
        const a=pts[i],b=pts[(i+1)%n];
        const dx=b[0]-a[0],dy=b[1]-a[1],len=Math.hypot(dx,dy);
        if(len<1e-7||((dx*cs+dy*sn)*(inside?-1:1))<=0)continue;
        const v=[map(a),map(b),map(b,-deep),map(a,-deep)];
        const light=(inside?-1:1)*((.73*dx-.68*dy)*sn+(.73*dy+.68*dx)*cs)/len;
        const shade=inside?97+44*light:125+49*light;
        const curve=len<1&&accent;
        const fill=curve?'hsl(18,72%,'+(48+16*light)+'%)':rgb(shade);
        if(!inside){
          poly(v,gradient(v[0][0],v[0][1],v[2][0],v[2][1],[rgb(shade+14),rgb(shade-3),rgb(shade+4)]),outline,1.15);
        }else{
          poly(v,fill,fill,.75);
          if(n===4){
            ctx.beginPath();ctx.moveTo(...v[0]);ctx.lineTo(...v[3]);ctx.moveTo(...v[1]);ctx.lineTo(...v[2]);
            ctx.strokeStyle='#26313b';ctx.lineWidth=1;ctx.stroke();
          }
        }
      }
    };
    sides(top,-z0,false,false);
    poly(upper,gradient(100,40,545,349,['#e1e5e7','#c4cdd2','#d9dfe2','#b8c1c9']),outline,1.2);
    const cut=(loop,deep,accent=false,through=false)=>{
      const edge=loop.map(v=>map(v)),bottom=loop.map(v=>map(v,-deep));
      ctx.save();
      poly(edge,rgb(93));ctx.clip();
      poly(bottom,through?"#f7f6f0":gradient(88,52,440,333,[rgb(165),rgb(193),rgb(162)]),outline,.96);
      sides(loop,deep,true,accent);
      poly(bottom,null,'#23303a',.95);
      ctx.restore();
      poly(edge,null,outline,1.24);
    };
    for (const [x,y,w,h,d,r] of rec.pockets) cut(ring(x,y,w,h,r),d,r>0);
    for (const [x,y,dia,depth] of rec.holes) cut(ring(x,y,dia,dia,dia/2),depth,false,depth===-z0);
    if(stage===2){
      const [x,y]=rec.pockets[1];
      const profile=ring(x,y,24,10,0).map(v=>map(v));
      poly(profile,gradient(...profile[0],...profile[2],['#f66a2d','#ffb179']),'#963312',1.25);
    }
    if(call){
      const hot='#f54b18', cold='#3c6678';
      const accent=(kind,color=hot)=>{
        const [x,y,w,h,d,r]=rec.pockets[kind];
        poly(ring(x,y,w,h,r).map(p=>map(p)),color+'25',color,2);
      };
      const edgeDots=kind=>{
        const [x,y,w,h]=rec.pockets[kind];
        for(const point of ring(x,y,w,h,0)){
          ctx.beginPath();ctx.arc(...map(point),4.3,0,Math.PI*2);
          ctx.fillStyle=hot;ctx.fill();ctx.lineWidth=1.3;ctx.strokeStyle='#fff';ctx.stroke();
        }
      };
      if(call===2){accent(0,cold);accent(1,cold)}
      if(call===3){edgeDots(0);edgeDots(1)}
      if(call===5||call===8||call===13)accent(1);
      if(call===6||call===14||call===3){
        const [cx,cy]=map([0,-25]);
        ctx.beginPath();ctx.arc(cx,cy,14,0,Math.PI*2);
        ctx.strokeStyle=hot;ctx.lineWidth=2.5;ctx.stroke();
      }
      if(call>=7&&call<=9) {
        const y=rec.pockets[1][1]+rec.pockets[1][3]/2;
        poly([[15,y],[45,y],[45,40],[15,40]].map(p=>map(p)),'#fc521cbd',hot,1.9);
      }
      if(call===10||call===11)edgeDots(1);
      if(call===11)edgeDots(0);
      if(call===12)accent(0);
    }
    const neutral=Math.abs(yaw-.43)<.002&&Math.abs(pitch-.71)<.002;
    labels.style.visibility=neutral?'visible':'hidden';
    reset.disabled=neutral;
    if(neutral) {
      const pin=(name,point,x,y,x2,label)=>{
        const [u,v]=map(point);
        const group=labels.querySelector('.'+name);
        group.querySelector('path').setAttribute('d','M'+u+' '+v+'L'+x+' '+y+'H'+x2);
        group.querySelector('circle').setAttribute('cx',u);
        group.querySelector('circle').setAttribute('cy',v);
        const text=group.querySelector('text');
        text.setAttribute('x',x2);text.setAttribute('y',y-9);text.textContent=label;
      };
      pin('big',!rec.pockets[0][5]?[-45,25]:[-43.68,23.68],107,58,24,!rec.pockets[0][5]?'SHARP CORNERS':'4 × R4.5');
      pin('wall',stage===2?[30,33.3]:[29,stage===0?39.65:38.15],508,66,635,stage===2?'10 MM GAUGE':rec.wall_mm.toFixed(1)+' MM WALL');
      pin('drilling',[0,-25],188,396,24,'Ø2 × 20 DEEP');
    }
  }
  const setStage=n=>{
    stage=n;
    for (const btn of widget.querySelectorAll('[data-rev]'))btn.setAttribute('aria-pressed',String(+btn.dataset.rev===stage));
    desc.textContent=[
      'Original — Two sharp pockets, a thin wall and a deep hole.',
      'AI edit — Eight corners rounded. Wall thickness grew from 0.7 to 3.7 mm.',
      'Fit study — An 11 mm opening keeps the insert in place with 0.46 mm clearance.'
    ][n];
    canvas.setAttribute('aria-label',desc.textContent+' Drag or use the arrow keys to rotate. Home resets the view.');
    draw();
  };
  const orient=(a,p)=>{
    yaw=a;pitch=Math.max(.24,Math.min(1.57,p));draw();
  };
  const home=()=>orient(.43,.71);
  reset.addEventListener('click',home);
  for(const b of widget.querySelectorAll('[data-rev]')) b.addEventListener('click',()=>setStage(+b.dataset.rev));
  canvas.addEventListener('pointerdown',e=>{
    if(e.button!==0)return;
    origin={id:e.pointerId,x:e.clientX,y:e.clientY,yaw,pitch};
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(origin&&e.pointerId===origin.id)orient(origin.yaw+(e.clientX-origin.x)*.009,origin.pitch+(e.clientY-origin.y)*.007);
  });
  canvas.addEventListener('lostpointercapture',()=>{origin=null});
  canvas.addEventListener('dblclick',home);
  canvas.addEventListener('keydown',e=>{
    const keys={ArrowLeft:[-.14,0],ArrowRight:[.14,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]};
    if(e.key==='Home'){e.preventDefault();home()}
    if(Object.hasOwn(keys,e.key)){e.preventDefault();const [a,p]=keys[e.key];orient(yaw+a,p)}
  });
  // One click or playback interval advances one tool call. Times are original
  // completion timestamps relative to the prompt, independent of replay speed.
  const player=widget.querySelector('[data-replay]');
  if(player){
    const trace=JSON.parse(player.dataset.replay);
    const start=widget.querySelector('[data-show-run]');
    const choice=widget.querySelector('.modes');
    const play=player.querySelector('.run-play'),end=player.querySelector('.run-end');
    const previous=player.querySelector('.run-prev'),next=player.querySelector('.run-next');
    const line=player.querySelector('input'),stamp=player.querySelector('time');
    const timeLabel=widget.querySelector('.trace-tag');
    let timer=0, prior=1;
    function pause(){
      clearTimeout(timer);timer=0;
      play.classList.remove('playing');
      play.setAttribute('aria-label',call===trace.length?'Restart replay':'Play tool calls');
    }
    function show(index){
      call=Math.max(1,Math.min(trace.length,index));
      const row=trace[call-1];
      stage=call<8?0:1;
      desc.textContent=row.result;
      canvas.setAttribute('aria-label','Tool call '+call+'. '+row.result+' Drag to rotate.');
      previous.disabled=call===1;next.disabled=call===trace.length;
      line.value=String(call);
      line.setAttribute('aria-valuetext',call+' of '+trace.length+', '+row.tool+'. '+row.result);
      line.style.setProperty('--pc',100*(call-1)/(trace.length-1)+'%');
      player.querySelector('.readout').textContent=String(call).padStart(2,'0')+' / '+trace.length;
      player.querySelector('.run-name').textContent=row.tool;
      stamp.dateTime='PT'+row.elapsed_s+'S';
      stamp.textContent='+'+row.elapsed_s.toFixed(2)+' s';
      if(call===trace.length)pause();
      else if(!timer)play.setAttribute('aria-label','Play tool calls');
      draw();
    }
    const step=pos=>{pause();show(pos)};
    function proceed(){
      if(call===trace.length)show(1);
      play.classList.add('playing');
      play.setAttribute('aria-label','Pause replay');
      const tick=()=>{
        if(!widget.isConnected||player.hidden){pause();return}
        show(call+1);
        if(call<trace.length)timer=setTimeout(tick,2250);
      };
      timer=setTimeout(tick,2250);
    }
    function close(){
      pause();
      player.hidden=timeLabel.hidden=true;
      start.hidden=choice.hidden=false;
      call=0;
      setStage(prior);
      start.focus({preventScroll:true});
    }
    start.addEventListener('click',()=>{
      prior=stage;
      player.hidden=timeLabel.hidden=false;
      start.hidden=choice.hidden=true;
      yaw=.43;pitch=.71;
      show(1);
      if(!matchMedia('(prefers-reduced-motion: reduce)').matches)proceed();
      play.focus({preventScroll:true});
    });
    play.addEventListener('click',()=>timer?pause():proceed());
    previous.addEventListener('click',()=>step(call-1));
    next.addEventListener('click',()=>step(call+1));
    line.addEventListener('input',()=>step(Number(line.value)));
    end.addEventListener('click',close);
    widget.addEventListener('keydown',e=>{if(!player.hidden&&e.key==='Escape')close()});
    canvas.addEventListener('pointerdown',()=>{if(timer)pause()});
    canvas.addEventListener('keydown',()=>{if(timer)pause()});
  }
  setStage(1);
}

// All fit results are measured intersections of STEP solids, with two gauge placements.
for (const lab of document.querySelectorAll('[data-fit]')){
  const data=JSON.parse(lab.getAttribute('data-fit'));
  const trials=JSON.parse(lab.dataset.widths),slider=lab.querySelector('.width-control input');
  let stage=1,fixed=false;
  const at=s=>lab.querySelector(s);
  function update(){
    const trial=stage===3?trials[Number(slider.value)]:null;
    const row=trial||data[stage], pocket=trial?[30,33.3,30,trial.opening_mm,10,3.5]:row.pockets[1];
    const h=pocket[3],r=pocket[5],y=pocket[1],g=fixed?33.3:y;
    const top=43+(40-y-h/2)*11;
    for(const shape of lab.querySelectorAll('.pocket-shape')){
      shape.setAttribute('y',top);shape.setAttribute('rx',r*11);shape.setAttribute('height',h*11);
    }
    const gaugeY=43+(40-g-5)*11;
    for(const el of lab.querySelectorAll('.gauge'))el.setAttribute('y',gaugeY);
    at('.size').textContent=h+' MM';
    at('.size').setAttribute('y',top+h*5.5);
    at('.size').setAttribute('transform','rotate(-90 80 '+(top+h*5.5)+')');
    at('.size-line').setAttribute('d','M96 '+top+'h-10m5 0v'+(h*11)+'m5 0h-10');
    at('.center').setAttribute('d','M115 '+(gaugeY+55)+'h310');
    const issue=trial?trial.wall_check!=='Clear':stage===0;
    at('.fit-wall').textContent=Number(row.wall_mm.toFixed(2))+' mm'+(issue?' · '+(trial?trial.wall_check:'Major').toLowerCase()+' flag':'');
    at('.fit-wall').classList.toggle('reject',issue);
    const overlap=trial?trial.overlap_mm3:fixed?row.original_datum_overlap_mm3:row.centered_gauge_overlap_mm3;
    const gap=trial?trial.clearance_mm:row.centered_gauge_min_gap_mm;
    at('.fit-outcome').textContent=overlap>0?overlap.toFixed(2)+' mm³ overlap':gap.toFixed(2)+' mm clearance';
    at('.fit-outcome').classList.toggle('reject',overlap>0||gap<.25);
    at('.test-message').textContent=trial?[
      'The pocket is 1 mm too narrow even at the original center.',
      'The opening is still half a millimeter narrower than the insert.',
      'Equal widths still interfere. The square insert clips all four rounded corners.',
      'The straight sides clear by 0.25 mm. At the corners the gap drops to 0.21 mm.',
      'Only 11 mm meets both targets. The insert stays put and the wall clears the milling check.',
      'The insert fits. The 10 mm wall height is over ten times its thickness, a minor warning.',
      'The wall is back to 0.7 mm, below ClaudeSW’s 0.8 mm threshold for metal.'
    ][Number(slider.value)]:stage===0?'The insert fits. The original wall is too thin for the milling check.':stage===1?
      (fixed?'Keeping the original center makes the collision larger.':'The 9 mm opening is narrower than the 10 mm insert.'):
      fixed?'Moving the pocket leaves the insert in the wall. Try widths at the original center.':'The insert fits if it moves 3 mm with the pocket. Try locking its position.';
    at('.width-control').hidden=!trial;
    at('.location-control').hidden=!!trial;
    if(trial) {
      at('.width-number').textContent=h.toFixed(1)+' mm';
      slider.setAttribute('aria-valuetext',h.toFixed(1)+' millimeters');
      slider.style.setProperty('--pc',(Number(slider.value)/6*100)+'%');
      at('[data-narrow]').disabled=slider.value==='0';
      at('[data-widen]').disabled=slider.value==='6';
    }
    for(const btn of lab.querySelectorAll('[data-edit]'))btn.setAttribute('aria-pressed',String(+btn.dataset.edit===stage));
    for(const btn of lab.querySelectorAll('[data-at]'))btn.setAttribute('aria-pressed',String((btn.dataset.at==='fixed')===fixed));
    at('.plan').setAttribute('aria-label',h+' mm opening, 10 mm gauge, '+at('.fit-outcome').textContent);
  }
  for(const btn of lab.querySelectorAll('[data-edit]'))btn.addEventListener('click',()=>{stage=+btn.dataset.edit;update()});
  for(const btn of lab.querySelectorAll('[data-at]'))btn.addEventListener('click',()=>{fixed=btn.dataset.at==='fixed';update()});
  slider.addEventListener('input',update);
  at('[data-narrow]').addEventListener('click',()=>{slider.stepDown();update()});
  at('[data-widen]').addEventListener('click',()=>{slider.stepUp();update()});
  update();
}

const folds=document.querySelector('.folds');
if (folds) {
  const letters=[...folds.querySelectorAll('button')];
  const labels=[...document.querySelectorAll('.slips b')];
  const note=document.querySelector('.held-note');
  note.setAttribute('aria-live','polite');
  for(const btn of letters)btn.addEventListener('click',()=>{
    const key=btn.dataset.held;
    const order=letters.filter(b=>b!==btn).concat(btn);
    labels.forEach((el,i)=>el.textContent=order[i].dataset.held);
    for(const opt of letters) opt.setAttribute('aria-pressed',String(opt===btn));
    note.textContent='Estimate '+key+' before revealing its quote.';
  });
}

const copy = document.getElementById("copy");
if (copy) {
  copy.hidden = false;
  const email = copy.previousElementSibling;
  const status = copy.nextElementSibling;
  let messageTimer;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(email.textContent.trim());
      status.textContent = "Email copied";
    } catch {
      window.getSelection().selectAllChildren(email);
      status.textContent = "Email selected. Use your device’s Copy command.";
    }
    clearTimeout(messageTimer);
    messageTimer = setTimeout(() => { status.textContent = ""; }, 3500);
  });
}

for (const dialog of document.querySelectorAll("dialog")) {
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
}

const demo = document.querySelector(".demo");
if (demo?.showModal) {
  const video = demo.querySelector("video");
  const trigger = document.getElementById("play");
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    demo.showModal();
    // The native controls remain available if automatic playback is blocked.
    video.play().catch(() => {});
  });
  demo.addEventListener("close", () => video.pause());
}

const viewer = document.querySelector(".viewer");
if (viewer?.showModal) {
  const sources = [...document.querySelectorAll("a.zoom")];
  const image = viewer.querySelector("img");
  const [prev, next] = viewer.querySelectorAll(".stepper button");
  let index = 0;
  const show = n => {
    index = (n + sources.length) % sources.length;
    const source = sources[index];
    image.src = source.href;
    image.alt = source.querySelector("img").alt;
    viewer.querySelector(".original").href = source.href;
    viewer.querySelector("figcaption").textContent = source.dataset.caption;
    viewer.querySelector("[role=status]").textContent = (index + 1) + " / " + sources.length;
  };
  sources.forEach((source, i) => {
    source.setAttribute("aria-haspopup", "dialog");
    source.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      show(i);
      viewer.showModal();
    });
  });
  viewer.querySelector(".stepper").hidden = sources.length < 2;
  prev.addEventListener("click", () => show(index - 1));
  next.addEventListener("click", () => show(index + 1));
  viewer.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft") show(index - 1);
    if (event.key === "ArrowRight") show(index + 1);
  });
}

// Orthographic projection of the indexed STEP mesh. IDs refer to the original
// import. A small depth buffer lets the plate work offline without WebGL.
document.querySelectorAll("[data-housing]").forEach(section => {
  const {points,faces,groups}=JSON.parse(section.dataset.housing);
  const canvas=section.querySelector("canvas"), ctx=canvas.getContext("2d");
  const notes=section.querySelector(".cnc-notes"), reset=section.querySelector("[data-home-view]");
  const controls=[...section.querySelectorAll("[data-group]")];
  const views=[
    {yaw:-155,pitch:57,marks:[[-20.8,11,3,"1.6 MM RIB",false],[0,9,-25.5,"SNAP ARM",true]]},
    {yaw:19,pitch:72,marks:[[-1.6,29,5,"0.8 MM BARS",true]]},
    {yaw:15,pitch:81,marks:[[-49.5,4,29.5,"4 × Ø2.5",true],[49.5,4,-29.5,"20 DEEP",false]]},
    {yaw:56,pitch:35,marks:[[0,-1.5,-27.6,"SNAP LIP",true],[55,11.75,0,"SIDE PORT",false]]}
  ];
  const xyz=Float64Array.from(points,v=>v/10000);
  const uvw=new Float64Array(xyz.length);
  const colors=new Uint8Array(faces.length), rad=Math.PI/180;
  let yaw,pitch,mode,request,held=null;
  function draw(quick=false) {
    const ratio=quick?1:2.5;
    const W=660*ratio,H=470*ratio;
    if(canvas.width!==W){canvas.width=W;canvas.height=H}
    const frame=ctx.createImageData(W,H),rgba=frame.data;
    const depth=new Float32Array(W*H).fill(-1e6), ids=new Uint8Array(W*H);
    const c=Math.cos(yaw*rad),s=Math.sin(yaw*rad),h=Math.cos(pitch*rad),v=Math.sin(pitch*rad);
    const project=(x,y,z)=>[x*c-z*s,(x*s+z*c)*v-y*h,(x*s+z*c)*h+y*v];
    let x0=Infinity,y0=Infinity,x1=-Infinity,y1=-Infinity;
    for(let i=0;i<xyz.length;i+=3){
      const [x,y,z]=project(xyz[i],xyz[i+1],xyz[i+2]);
      uvw[i]=x;uvw[i+1]=y;uvw[i+2]=z;
      x0=Math.min(x0,x);x1=Math.max(x1,x);
      y0=Math.min(y0,y);y1=Math.max(y1,y);
    }
    const scale=Math.min(570/(x1-x0),350/(y1-y0),5.25);
    const ox=330-(x1+x0)*scale/2,oy=237-(y1+y0)*scale/2;
    for(let i=0;i<uvw.length;i+=3) {
      uvw[i]=(ox+uvw[i]*scale)*ratio;
      uvw[i+1]=(oy+uvw[i+1]*scale)*ratio;
    }
    colors.fill(0);
    groups[mode].forEach(face=>{colors[face]=1});
    for(let k=0;k<faces.length;k++){
      const f=faces[k],hot=colors[k];
      for(let t=0;t<f.length;t+=3){
        const a=3*f[t],b=3*f[t+1],d=3*f[t+2];
        const ax=uvw[a],ay=uvw[a+1],az=uvw[a+2];
        const bx=uvw[b],by=uvw[b+1],cx=uvw[d],cy=uvw[d+1];
        const ux=bx-ax,uy=by-ay,vx=cx-ax,vy=cy-ay;
        const det=ux*vy-uy*vx;
        if(det>=-0.00001)continue;
        const uz=uvw[b+2]-az,vz=uvw[d+2]-az;
        const dx=(uz*vy-uy*vz)/det,dy=(ux*vz-uz*vx)/det;
        const m=scale*ratio,nx=-dx*m,ny=-dy*m;
        const shade=(.54-.42*nx-.73*ny)/Math.hypot(nx,ny,1);
        const base=159+55*shade;
        const R=hot?236+shade*24:base-9;
        const G=hot?87+shade*35:base+3;
        const B=hot?34+shade*34:base+13;
        const left=Math.ceil(Math.min(ax,bx,cx)),right=Math.floor(Math.max(ax,bx,cx));
        const top=Math.ceil(Math.min(ay,by,cy)),bottom=Math.floor(Math.max(ay,by,cy));
        for(let y=top;y<=bottom;y++){
          let p=y*W+left;
          const b0=(y-ay)*vx,c0=(y-ay)*ux,z0=az+(y-ay)*dy;
          for(let x=left;x<=right;x++,p++){
            const w1=(x-ax)*vy-b0,w2=c0-(x-ax)*uy;
            if(w1>1e-6||w2>1e-6||w1+w2<det-1e-6)continue;
            const z=z0+(x-ax)*dx;
            if(z<=depth[p])continue;
            depth[p]=z;ids[p]=k+1;
            const i=4*p;
            const variation=hot?0:(x/W-y/H)*8;
            rgba[i]=R+variation;rgba[i+1]=G+variation;rgba[i+2]=B+variation;rgba[i+3]=255;
          }
        }
      }
    }
    // A fine ink line at face boundaries, with light shading at concave edges.
    const far=Math.round(4*ratio),near=Math.round(1.7*ratio),steps=[near,near*W,far,far*W];
    for(let p=W;p<W*(H-1);p++){
      const id=ids[p];
      if(!id)continue;
      const ink=id!==ids[p-1]||id!==ids[p-W]||(!quick&&(id!==ids[p+1]||id!==ids[p+W]));
      const edge=ink&&!colors[id-1];
      const i=4*p,z=depth[p];
      if(edge){
        rgba[i]=37;rgba[i+1]=44;rgba[i+2]=47;
      }else if(!quick){
        let amount=0;
        for(const step of steps){
          const diff=depth[p+step]-z,other=depth[p-step]-z;
          if(diff>.45&&other>-.45)amount++;
          if(other>.45&&diff>-.45)amount++;
        }
        const shade=1-Math.min(0.19,amount*.037);
        rgba[i]*=shade;rgba[i+1]*=shade;rgba[i+2]*=shade;
      }
    }
    ctx.putImageData(frame,0,0);
    notes.replaceChildren();
    if(quick||!reset.disabled)return;
    const svg=(tag,attrs,content)=>{
      const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
      for(const [k,val] of Object.entries(attrs))el.setAttribute(k,val);
      if(content)el.textContent=content;
      notes.append(el);
    };
    const screen=(x,y,z)=>{
      const [u,v]=project(x,14.5-y,-z);
      return [ox+u*scale,oy+v*scale];
    };
    if(mode===2)for(const x of [-49.5,49.5])for(const z of [-29.5,29.5]){
      const [cx,cy]=screen(x,4,z);
      svg("ellipse",{cx,cy,rx:11,ry:10.5,stroke:"#f54b18",fill:"none","stroke-width":"2"});
    }
    for(const [x,y,z,label,left] of views[mode].marks){
      const [u,v]=screen(x,y,z);
      const ty=left?46:426,tx=left?27:633,elbow=left?156:504;
      svg("path",{d:"M"+tx+" "+ty+" H"+elbow+" L"+u+" "+v,stroke:"#252926"});
      if(mode!==2)svg("circle",{cx:u,cy:v,r:5});
      svg("text",{x:tx,y:ty-8,"text-anchor":left?"start":"end"},label);
    }
  }
  const render=()=>{
    cancelAnimationFrame(request);
    request=requestAnimationFrame(()=>{if(section.isConnected)draw(Boolean(held))});
  };
  const choose=i=>{
    mode=i;yaw=views[i].yaw;pitch=views[i].pitch;held=null;
    reset.disabled=true;
    controls.forEach((btn,n)=>{
      btn.setAttribute("aria-pressed",String(i===n));
      section.querySelector("#review-"+n).hidden=i!==n;
    });
    canvas.setAttribute("aria-label","ABS enclosure. "+controls[i].textContent+" highlighted. Drag or use arrow keys to rotate.");
    render();
  };
  const rotate=(dx,dy)=>{
    yaw+=dx;pitch=Math.max(-88,Math.min(88,pitch+dy));
    reset.disabled=false;render();
  };
  controls.forEach((el,i)=>el.addEventListener("click",()=>choose(i)));
  reset.addEventListener("click",()=>choose(mode));
  canvas.addEventListener("keydown",e=>{
    const m={ArrowRight:[-9,0],ArrowLeft:[9,0],ArrowDown:[0,7],ArrowUp:[0,-7]}[e.key];
    if(m){e.preventDefault();rotate(...m)}
    if(e.key==="Home")choose(mode);
  });
  canvas.addEventListener("pointerdown",e=>{
    if(!e.isPrimary||e.button!==0)return;
    canvas.setPointerCapture(e.pointerId);held=e;
  });
  canvas.addEventListener("pointermove",e=>{
    if(!held||e.pointerId!==held.pointerId)return;
    const factor=145/canvas.clientWidth;
    rotate((held.clientX-e.clientX)*factor,(e.clientY-held.clientY)*factor);held=e;
  });
  canvas.addEventListener("lostpointercapture",()=>{held=null;render()});
  choose(0);
});


// Illustrative workflow states only. This diagram has no connection to the studio.
for(const map of document.querySelectorAll('.station')){
  const controls=[...map.querySelectorAll('[data-flow]')];
  const stories=[...map.querySelectorAll('.flow-note p')];
  const paths=map.querySelectorAll('.port-labels text');
  function show(i){
    map.dataset.view=i;
    paths[0].textContent=['BRIEF','REVIEW',''][i];
    paths[1].textContent=['PREVIEW','APPROVE','STATUS'][i];
    map.querySelector('.hub-map').setAttribute('aria-label',[
      'A Discord art request goes to one workstation and passes to Codex on the second. A preview returns to Discord.',
      'A reviewer on Discord approves only the current revision. The earlier preview is superseded.',
      'One phone tracks a job on a local GPU. A stop request waits for a checkpoint.'
    ][i]);
    controls.forEach((el,n)=>{
      el.setAttribute('aria-pressed',String(i===n));
      stories[n].hidden=i!==n;
    });
  }
  controls.forEach((el,i)=>{
    el.addEventListener('click',()=>show(i));
    el.addEventListener('keydown',event=>{
      if(!['ArrowLeft','ArrowRight'].includes(event.key))return;
      event.preventDefault();
      const next=(i+controls.length+(event.key==='ArrowRight'?1:-1))%controls.length;
      show(next); controls[next].focus();
    });
  });
  show(0);
}

// Silent simulation loops play while they are on screen, unless reduced motion is set or the visitor paused them.
const loops = document.querySelectorAll("video[data-loop]");
if (loops.length && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const watcher = new IntersectionObserver(entries => {
    for (const { target, isIntersecting } of entries) {
      if (isIntersecting && !target.dataset.held) target.play().catch(() => {});
      else if (!isIntersecting && !target.paused) { target.dataset.auto = ""; target.pause(); }
    }
  }, { threshold: .4 });
  for (const loop of loops) {
    loop.addEventListener("pause", () => {
      if ("auto" in loop.dataset) delete loop.dataset.auto; else loop.dataset.held = "1";
    });
    loop.addEventListener("play", () => delete loop.dataset.held);
    watcher.observe(loop);
  }
}
