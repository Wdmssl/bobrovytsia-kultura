  const burger=document.getElementById('burger'),nav=document.getElementById('nav');
  burger.addEventListener('click',()=>{const o=nav.classList.toggle('open');burger.setAttribute('aria-expanded',o)});
  nav.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>{nav.classList.remove('open');burger.setAttribute('aria-expanded',false)}));
  // ---- версія для людей з порушенням зору: налаштування зберігаються між сторінками ----
  (function(){
    const btn=document.getElementById('a11y'),panel=document.getElementById('a11yPanel'),B=document.body;
    const DEF={fs:'0',c:'',ls:'0',img:'0'};
    let S=Object.assign({},DEF);
    try{Object.assign(S,JSON.parse(localStorage.getItem('a11y')||'{}'))}catch(_){}
    function apply(){
      B.classList.remove('fs1','fs2','c-bw','c-wb','c-yb','ls1','noimg');
      if(S.fs!=='0')B.classList.add('fs'+S.fs);
      if(S.c)B.classList.add('c-'+S.c);
      if(S.ls==='1')B.classList.add('ls1');
      if(S.img==='1')B.classList.add('noimg');
      panel.querySelectorAll('[data-a11y][data-v]').forEach(b=>b.setAttribute('aria-pressed',String(S[b.dataset.a11y]===b.dataset.v)));
      try{localStorage.setItem('a11y',JSON.stringify(S))}catch(_){}
    }
    const isOn=()=>JSON.stringify(S)!==JSON.stringify(DEF);
    btn.addEventListener('click',()=>{panel.hidden=!panel.hidden;btn.setAttribute('aria-expanded',String(!panel.hidden));if(!panel.hidden)panel.querySelector('button').focus()});
    panel.addEventListener('click',e=>{
      const b=e.target.closest('[data-a11y]');if(!b)return;
      if(b.dataset.a11y==='reset'){S=Object.assign({},DEF);apply();panel.hidden=true;btn.setAttribute('aria-expanded','false');btn.focus();return}
      S[b.dataset.a11y]=b.dataset.v;apply();
    });
    document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!panel.hidden){panel.hidden=true;btn.setAttribute('aria-expanded','false');btn.focus()}});
    apply(); if(isOn()){panel.hidden=false;btn.setAttribute('aria-expanded','true')}
  })();
  const $=id=>document.getElementById(id);
  // ---- старі посилання на розділи головної (#about, #novyna-… тощо) ведуть на окремі сторінки ----
  (function(){
    const MAP={about:'pro-viddil.html',institutions:'zaklady.html',festivals:'festyvali.html',events:'novyny.html',tourism:'turyzm.html',history:'istoriya.html',gallery:'foto.html',contacts:'kontakty.html'};
    const h=location.hash.slice(1); if(!h||document.getElementById(h)) return;
    if(/^novyna-/.test(h)&&!$('archiveGrid')){location.replace('novyny.html#'+h);return}
    if(MAP[h]) location.replace(MAP[h]);
  })();
  if($('form')) $('form').addEventListener('submit',e=>{
    e.preventDefault();const f=e.target,msg=document.getElementById('formMsg');
    if(!f.n.value.trim()||!f.c.value.trim()||!f.m.value.trim()){msg.style.color='#a33';msg.textContent='Будь ласка, заповніть усі поля.';return}
    msg.style.color='';msg.textContent='Дякуємо! Ваше звернення прийнято.';f.reset();
  });
  if($('lb')&&$('gal')){
    const lb=$('lb'),lbi=lb.querySelector('img');
    $('gal').addEventListener('click',e=>{const a=e.target.closest('a');if(!a)return;e.preventDefault();lbi.src=a.href;lbi.alt=a.title;lb.classList.add('open')});
    lb.addEventListener('click',()=>lb.classList.remove('open'));
    document.addEventListener('keydown',e=>{if(e.key==='Escape')lb.classList.remove('open')});
  }
  // ---- новини: спершу 9 свіжих (news-latest.json), архів (news.json) — коли знадобиться ----
  const esc=t=>String(t).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const MON=['січня','лютого','березня','квітня','травня','червня','липня','серпня','вересня','жовтня','листопада','грудня'];
  const fmt=d=>{const [y,m,dd]=d.split('-');return `${+dd} ${MON[m-1]} ${y}`};
  const card=n=>{
    const inner=`<div class="thumb">${n.image?`<img src="${esc(n.image)}" alt="" loading="lazy" onerror="this.remove()">`:''}${n.video?'<span class="vbadge">▶ Відео</span>':''}</div>
      <div class="body"><span class="meta">${fmt(n.date)} · ${esc(n.category)}</span><h3 style="margin-top:4px">${esc(n.title)}</h3><p>${esc(n.summary)}</p><span class="src">${n.no_text?(n.video?'Дивитися →':'Переглянути →'):(n.body?'Читати →':'Читати повністю →')}</span></div>`;
    return (n.body||n.no_text)?`<a class="card news" href="#novyna-${esc(n.id)}" data-id="${esc(n.id)}">${inner}</a>`:`<a class="card news" href="${esc(n.link)}" target="_blank" rel="noopener">${inner}</a>`;
  };
  // ---- головна: три свіжі новини, клік веде на сторінку «Новини» ----
  if($('latestGrid')){
    fetch('content/news-latest.json').then(r=>r.json()).then(d=>{
      const l=d.items.filter(n=>!n.hidden).sort((a,b)=>b.date.localeCompare(a.date)).slice(0,3);
      $('latestGrid').innerHTML=l.map(n=>card(n).replace(`href="#novyna-`,`href="novyny.html#novyna-`)).join('');
    }).catch(()=>{});
  }
  if($('archiveGrid')){
  let ALL=[],TOTAL=0,FULL=null,cat='Усі',shown=9;
  const sortNews=l=>l.filter(n=>!n.hidden).sort((a,b)=>b.date.localeCompare(a.date));
  function loadAll(){
    if(!FULL){
      document.getElementById('more').textContent='Завантаження…';
      FULL=fetch('content/news.json').then(r=>r.json()).then(d=>{ALL=sortNews(d.items||d);TOTAL=ALL.length;document.getElementById('more').textContent='Показати ще';return ALL});
    }
    return FULL;
  }
  function renderArchive(){
    const q=document.getElementById('q').value.trim().toLowerCase();
    const filtered=cat!=='Усі'||q;
    const list=ALL.filter(n=>(cat==='Усі'||n.category===cat)&&(!q||(n.title+' '+n.summary).toLowerCase().includes(q)));
    document.getElementById('archiveGrid').innerHTML=list.slice(0,shown).map(card).join('');
    document.getElementById('empty').hidden=list.length>0;
    document.getElementById('more').hidden=(filtered?list.length:TOTAL)<=shown;
  }
  const withAll=fn=>loadAll().then(fn).catch(()=>{});
  fetch('content/news-latest.json').then(r=>r.json()).then(d=>{
    ALL=sortNews(d.items);TOTAL=d.total||ALL.length;
    const chips=document.getElementById('chips');
    chips.innerHTML=['Усі',...(d.categories||[])].map(c=>`<button class="chip${c==='Усі'?' on':''}" data-c="${esc(c)}">${esc(c)}</button>`).join('');
    chips.addEventListener('click',e=>{const b=e.target.closest('.chip');if(!b)return;cat=b.dataset.c;shown=9;chips.querySelectorAll('.chip').forEach(x=>x.classList.toggle('on',x===b));withAll(renderArchive)});
    renderArchive();
    openFromHash();
  }).catch(()=>withAll(renderArchive));
  document.getElementById('q').addEventListener('input',()=>{shown=9;withAll(renderArchive)});
  document.getElementById('q').addEventListener('focus',()=>loadAll(),{once:true});
  document.getElementById('more').addEventListener('click',()=>{shown+=9;withAll(renderArchive)});
  // ---- повний текст новини у вікні; у кожної новини своє посилання #novyna-… ----
  const nm=document.getElementById('nm');
  function showNews(n){
    nm.querySelector('.nm-body').innerHTML=`${n.image?`<img src="${esc(n.image)}" alt="">`:''}
      <span class="meta">${fmt(n.date)} · ${esc(n.category)}</span><h2>${esc(n.title)}</h2>${n.body||(n.no_text?`<p>${esc(n.summary)}</p>`:'')}
      ${(n.gallery||[]).length?`<div class="nm-gal">${n.gallery.map(g=>`<img src="${esc(g)}" alt="" loading="lazy">`).join('')}</div>`:''}
      <div class="nm-actions">
      ${n.source==='facebook'
        ?`<a class="btn primary" href="${esc(n.link)}" target="_blank" rel="noopener">${n.video?'Дивитися відео й усі фото у Facebook':(n.media>1?`Усі фото (${n.media}) у Facebook`:'Допис у Facebook')} →</a>`
        :(n.fb_link?`<a class="btn primary" href="${esc(n.fb_link)}" target="_blank" rel="noopener">${n.video?'Відео й усі фото у Facebook':'Усі фото у Facebook'} →</a>`
          :((n.photos_total||0)>(n.gallery||[]).length?`<a class="btn primary" href="${esc(n.link)}" target="_blank" rel="noopener">Усі фото (${n.photos_total}) на сайті громади →</a>`:''))}
      <button type="button" class="btn ghost-dark" id="nmShare">🔗 Поділитися</button></div><div class="share-box" id="nmShareBox" hidden></div>`;
    const url=location.href.split('#')[0]+'#novyna-'+n.id;
    history.replaceState(null,'','#novyna-'+n.id);
    document.getElementById('nmShare').onclick=()=>{
      const box=document.getElementById('nmShareBox'); box.hidden=!box.hidden; if(box.hidden)return;
      const u=encodeURIComponent(url), t=encodeURIComponent(n.title);
      box.innerHTML=`<input type="text" readonly value="${esc(url)}" aria-label="Посилання на новину">
        <div class="share-row">
          <button type="button" class="sh" data-act="copy">📋 Копіювати</button>
          <a class="sh" target="_blank" rel="noopener" href="https://www.facebook.com/sharer/sharer.php?u=${u}">Facebook</a>
          <a class="sh" target="_blank" rel="noopener" href="viber://forward?text=${t}%20${u}">Viber</a>
          <a class="sh" target="_blank" rel="noopener" href="https://t.me/share/url?url=${u}&text=${t}">Telegram</a>
          ${navigator.share?'<button type="button" class="sh" data-act="native">Інше…</button>':''}
        </div><span class="share-ok" role="status"></span>`;
      const inp=box.querySelector('input'), ok=box.querySelector('.share-ok');
      inp.addEventListener('focus',()=>inp.select());
      box.querySelector('[data-act="copy"]').onclick=async()=>{
        let done=false;
        try{ await navigator.clipboard.writeText(url); done=true }catch(_){}
        if(!done){ inp.focus(); inp.select(); inp.setSelectionRange(0,url.length); try{ done=document.execCommand('copy') }catch(_){} }
        ok.textContent=done?'✓ Посилання скопійовано':'Виділіть посилання вище й скопіюйте його';
      };
      const nat=box.querySelector('[data-act="native"]');
      if(nat) nat.onclick=()=>navigator.share({title:n.title,url}).catch(()=>{});
    };
    if(!nm.open) nm.showModal();
    nm.scrollTop=0;
  }
  function openFromHash(){
    const m=location.hash.match(/^#novyna-(.+)$/); if(!m)return;
    const id=decodeURIComponent(m[1]);
    const found=ALL.find(n=>n.id===id);
    if(found){showNews(found);return}
    loadAll().then(()=>{const n=ALL.find(n=>n.id===id); if(n){renderArchive();showNews(n)}});
  }
  window.addEventListener('hashchange',openFromHash);
  document.getElementById('archiveGrid').addEventListener('click',e=>{
    const a=e.target.closest('a[data-id]'); if(!a)return; e.preventDefault();
    const n=ALL.find(x=>x.id===a.dataset.id); if(n) showNews(n);
  });
  nm.addEventListener('click',e=>{if(e.target===nm||e.target.closest('.nm-x'))nm.close()});
  nm.addEventListener('close',()=>{ if(location.hash.startsWith('#novyna-')) history.replaceState(null,'',location.pathname+location.search) });
  }
  // ---- зміна фото в банері ----
  (function(){
    const sl=[...document.querySelectorAll('.hero .slide')],cap=document.getElementById('heroCap'),dots=document.getElementById('heroDots');
    if(sl.length<2)return;
    let i=0,t;
    dots.innerHTML=sl.map((s,k)=>`<button aria-label="${s.dataset.cap}"${k?'':' class="on"'}></button>`).join('');
    const db=[...dots.children];
    function go(n){sl[i].classList.remove('on');db[i].classList.remove('on');i=(n+sl.length)%sl.length;sl[i].classList.add('on');db[i].classList.add('on');cap.textContent=sl[i].dataset.cap}
    function start(){clearInterval(t);if(!matchMedia('(prefers-reduced-motion: reduce)').matches&&!/\b(c-|fs|noimg)/.test(document.body.className))t=setInterval(()=>go(i+1),6000)}
    db.forEach((b,k)=>b.addEventListener('click',()=>{go(k);start()}));
    start();
  })();
  // ---- привітання зі святами (content/holidays.json); перевірка: ?date=2026-11-09 ----
  (function(){
    const MRE=["січн","лют","берез","квіт","травн","черв","лип","серп","верес","жовт","листопад","груд"];
    const WRE=["неділ","понеділ","вівтор","серед","четвер","п.ятниц","субот"];
    const ORD=[["перш",1],["друг",2],["трет",3],["четверт",4],["п.ят",5],["останн",-1]];
    function hdate(rule,year){
      const s=String(rule||"").toLowerCase().replace(/[’ʼ']/g,"'").trim();
      let m=s.match(/^(\d{1,2})[./](\d{1,2})$/); if(m) return new Date(year,+m[2]-1,+m[1]);
      const w=s.split(/\s+/); if(w.length<3) return null;
      const o=ORD.find(([x])=>new RegExp("^"+x).test(w[0]));
      const wi=WRE.findIndex(x=>new RegExp("^"+x).test(w[1]));
      const mi=MRE.findIndex(x=>w.slice(2).join(" ").startsWith(x));
      if(mi<0||wi<0||!o) return null;
      if(o[1]>0){const d=new Date(year,mi,1);d.setDate(1+((wi-d.getDay()+7)%7)+(o[1]-1)*7);return d.getMonth()===mi?d:null}
      const d=new Date(year,mi+1,0); d.setDate(d.getDate()-((d.getDay()-wi+7)%7)); return d;
    }
    function today(){
      const q=new URLSearchParams(location.search).get("date"), m=q&&q.match(/^(\d{4})-(\d{2})-(\d{2})$/);
      const d=m?new Date(+m[1],+m[2]-1,+m[3]):new Date(); d.setHours(0,0,0,0); return d;
    }
    const closed=()=>{try{return JSON.parse(sessionStorage.getItem("hol-closed")||"[]")}catch(e){return[]}};
    fetch('content/holidays.json').then(r=>r.json()).then(H=>{
      const span=Math.max(1,parseInt(H.show_days,10)||2), t=today(), out=[];
      for(const h of H.items||[]){
        if(h.enabled===false||!h.title||closed().includes(h.title)) continue;
        for(const y of [t.getFullYear(),t.getFullYear()-1]){
          const d=hdate(h.date,y); if(!d) continue;
          const diff=Math.round((t-d)/864e5);
          if(diff>=0&&diff<span){out.push({...h,day:d,diff});break}
        }
      }
      out.sort((a,b)=>a.diff-b.diff);
      const box=document.getElementById('holiday'); if(!out.length) return;
      box.className='holiday';
      box.innerHTML=out.slice(0,3).map(h=>`<div class="hol-item"><div class="wrap">
        <div class="hol-ic" aria-hidden="true">${esc(h.icon||"🎉")}</div>
        <div class="hol-body"><span class="hol-when">${h.diff===0?'Сьогодні':`${h.day.getDate()} ${MON[h.day.getMonth()]}`} — ${esc(h.title)}</span>
          ${h.text?`<p>${esc(h.text)}</p>`:''}<span class="hol-sign">${esc(H.signature||'')}</span></div>
        <button class="hol-close" aria-label="Закрити привітання" data-t="${esc(h.title)}">×</button></div></div>`).join('');
      box.addEventListener('click',e=>{
        const b=e.target.closest('.hol-close'); if(!b) return;
        try{const a=closed();a.push(b.dataset.t);sessionStorage.setItem("hol-closed",JSON.stringify(a))}catch(_){}
        b.closest('.hol-item').remove(); if(!box.querySelector('.hol-item')) box.remove();
      });
    }).catch(()=>{});
  })();
