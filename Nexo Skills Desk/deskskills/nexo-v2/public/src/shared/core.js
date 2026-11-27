/* ==========================================================================
   NEXO v2 — core.js  (vanilla, sem dependências, ~ES2018)
   Restrições do Maestro que este arquivo respeita:
   - nunca escreve "{{" (o Maestro interpreta como variável). O build falha se aparecer.
   - não depende de localStorage/cookies (iframe sandbox sem same-origin) — NX.mem cai para memória.
   - fetch só para as URLs de webhook informadas pela página (window.NX_URLS / constantes).
   ========================================================================== */
(function(w,d){
  'use strict';
  var NX=w.NX=w.NX||{};

  /* ---------- helpers básicos ---------- */
  NX.$=function(s,r){return (r||d).querySelector(s)};
  NX.$$=function(s,r){return Array.prototype.slice.call((r||d).querySelectorAll(s))};
  NX.esc=function(v){var x=d.createElement('div');x.textContent=(v==null?'':v);return x.innerHTML.replace(/"/g,'&quot;').replace(/'/g,'&#39;')};
  NX.icon=function(n,c){return '<svg class="nx-i '+(c||'')+'" aria-hidden="true"><use href="#i-'+n+'"/></svg>'};
  NX.uuid=function(){return (w.crypto&&crypto.randomUUID)?crypto.randomUUID():(Date.now()+'-'+Math.random().toString(16).slice(2))};
  NX.debounce=function(fn,ms){var t;return function(){var a=arguments,c=this;clearTimeout(t);t=setTimeout(function(){fn.apply(c,a)},ms||300)}};
  NX.num=function(v){if(v==null||v==='')return 0;if(typeof v==='number')return v;var s=String(v).trim();if(s.indexOf(',')>-1)s=s.replace(/\./g,'').replace(',','.');var n=parseFloat(s);return isNaN(n)?0:n};
  NX.money=function(v,o){var n=NX.num(v);return n.toLocaleString('pt-BR',{style:'currency',currency:(o&&o.cur)||'BRL'})};
  NX.moneyShort=function(v){var n=NX.num(v);if(n>=1e6)return 'R$ '+(n/1e6).toLocaleString('pt-BR',{maximumFractionDigits:1})+' mi';if(n>=1e3)return 'R$ '+(n/1e3).toLocaleString('pt-BR',{maximumFractionDigits:0})+' mil';return NX.money(n)};
  NX.pct=function(v,dec){return NX.num(v).toLocaleString('pt-BR',{minimumFractionDigits:dec==null?1:dec,maximumFractionDigits:dec==null?1:dec})+'%'};
  NX.date=function(s,withTime){if(!s)return '—';var m=String(s).match(/(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}:\d{2}))?/);if(m)return m[3]+'/'+m[2]+'/'+m[1]+(withTime&&m[4]?' '+m[4]:'');var b=String(s).match(/^(\d{2})\/(\d{2})\/(\d{4})/);return b?b[0]:NX.esc(s)};
  NX.toDate=function(s){if(!s)return null;var t=String(s).trim(),m=t.match(/^(\d{2})\/(\d{2})\/(\d{4})/);if(m)return new Date(+m[3],+m[2]-1,+m[1]);m=t.match(/^(\d{4})-(\d{2})-(\d{2})/);if(m)return new Date(+m[1],+m[2]-1,+m[3]);var x=new Date(t);return isNaN(x)?null:x};
  NX.plural=function(n,a,b){return n+' '+(n===1?a:b)};

  /* memória segura (localStorage pode lançar em iframe sandbox) */
  var _mem={};
  NX.mem={get:function(k,def){try{var v=w.localStorage.getItem('nx:'+k);if(v!=null)return v}catch(e){}return (k in _mem)?_mem[k]:(def==null?'':def)},
          set:function(k,v){_mem[k]=String(v);try{w.localStorage.setItem('nx:'+k,String(v))}catch(e){}}};

  /* ---------- embutido na casca? ---------- */
  try{if(w.self!==w.top)d.documentElement.classList.add('is-embedded')}catch(e){d.documentElement.classList.add('is-embedded')}
  var qs=new URLSearchParams(w.location.search);
  if(qs.get('theme'))d.documentElement.setAttribute('data-theme',qs.get('theme'));

  /* ---------- botão em carregamento ---------- */
  NX.busy=function(btn,on,label){if(!btn)return;if(on){btn._t=btn.innerHTML;btn.classList.add('is-loading');btn.disabled=true;if(label)btn.setAttribute('aria-label',label)}else{btn.classList.remove('is-loading');btn.disabled=false;btn.removeAttribute('aria-label')}};

  /* ---------- toast ---------- */
  var toasts;
  NX.toast=function(msg,type,ms){
    if(!toasts){toasts=d.createElement('div');toasts.className='nx-toasts';toasts.setAttribute('role','status');toasts.setAttribute('aria-live','polite');d.body.appendChild(toasts)}
    var t=d.createElement('div');t.className='nx-toast '+(type||'ok');
    var ic=type==='err'?'alert':(type==='warn'?'alert':'check-circle');
    t.innerHTML=NX.icon(ic)+'<span>'+NX.esc(msg)+'</span>';
    toasts.appendChild(t);
    setTimeout(function(){t.style.transition='opacity .2s';t.style.opacity='0';setTimeout(function(){t.remove()},220)},ms||(type==='err'?5200:3600));
    return t;
  };

  /* ---------- modal / drawer (foco preso, Esc, restaura foco, trava scroll) ---------- */
  var stack=[];
  var FOCUSABLE='a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';
  NX.open=function(id){
    var el=typeof id==='string'?d.getElementById(id):id;if(!el)return;
    el._prev=d.activeElement;el.classList.add('is-open');el.removeAttribute('hidden');
    d.body.style.overflow='hidden';stack.push(el);
    if(!el.getAttribute('role')&&!el.querySelector('[role=dialog]'))el.setAttribute('role','dialog');
    el.setAttribute('aria-modal','true');
    setTimeout(function(){var f=el.querySelector('[autofocus]')||el.querySelector(FOCUSABLE);if(f)f.focus()},30);
    return el;
  };
  NX.close=function(id){
    var el=typeof id==='string'?d.getElementById(id):id;if(!el)return;
    el.classList.remove('is-open');stack=stack.filter(function(x){return x!==el});
    if(!stack.length)d.body.style.overflow='';
    if(el._prev&&el._prev.focus)try{el._prev.focus()}catch(e){}
    if(el.onclosed)el.onclosed();
  };
  d.addEventListener('keydown',function(e){
    var top=stack[stack.length-1];if(!top)return;
    if(e.key==='Escape'){e.preventDefault();NX.close(top)}
    if(e.key==='Tab'){var f=NX.$$(FOCUSABLE,top).filter(function(x){return x.offsetParent!==null});if(!f.length)return;
      var first=f[0],last=f[f.length-1];
      if(e.shiftKey&&d.activeElement===first){e.preventDefault();last.focus()}
      else if(!e.shiftKey&&d.activeElement===last){e.preventDefault();first.focus()}}
  });
  d.addEventListener('mousedown',function(e){var t=e.target;if(t&&t.classList&&t.classList.contains('nx-overlay')&&t.dataset.static!=='1')NX.close(t)});
  d.addEventListener('click',function(e){var c=e.target.closest&&e.target.closest('[data-close]');if(c){var ov=c.closest('.nx-overlay,.nx-drawer');if(ov)NX.close(ov)}});

  /* confirm / prompt no design system (substitui window.confirm / window.prompt) */
  function dlg(html){
    var ov=d.createElement('div');ov.className='nx-overlay';ov.dataset.static='1';
    ov.innerHTML='<div class="nx-dialog sm" role="alertdialog" aria-modal="true">'+html+'</div>';
    d.body.appendChild(ov);return ov;
  }
  NX.confirm=function(o){
    return new Promise(function(res){
      var ov=dlg('<div class="nx-dialog-head"><div><h3>'+NX.esc(o.title||'Confirmar')+'</h3></div></div><div class="nx-dialog-body"><p class="muted">'+NX.esc(o.message||'')+'</p></div><div class="nx-dialog-foot"><button class="nx-btn ghost" data-a="0">'+NX.esc(o.cancelText||'Cancelar')+'</button><button class="nx-btn '+(o.danger?'danger':'')+'" data-a="1" autofocus>'+NX.esc(o.confirmText||'Confirmar')+'</button></div>');
      var done=function(v){NX.close(ov);ov.remove();res(v)};
      ov.onclosed=function(){res(false)};
      ov.addEventListener('click',function(e){var b=e.target.closest('[data-a]');if(b){ov.onclosed=null;done(b.dataset.a==='1')}});
      NX.open(ov);
    });
  };
  NX.prompt=function(o){
    return new Promise(function(res){
      var ov=dlg('<div class="nx-dialog-head"><div><h3>'+NX.esc(o.title||'Informe')+'</h3></div></div><div class="nx-dialog-body"><div class="nx-field"><label for="nxp">'+NX.esc(o.label||'')+'</label><input id="nxp" class="nx-input" maxlength="'+(o.max||80)+'" placeholder="'+NX.esc(o.placeholder||'')+'" value="'+NX.esc(o.value||'')+'" autofocus></div></div><div class="nx-dialog-foot"><button class="nx-btn ghost" data-a="0">Cancelar</button><button class="nx-btn" data-a="1">'+NX.esc(o.confirmText||'OK')+'</button></div>');
      var inp=ov.querySelector('input');
      var done=function(v){ov.onclosed=null;NX.close(ov);ov.remove();res(v)};
      ov.onclosed=function(){res(null)};
      ov.addEventListener('click',function(e){var b=e.target.closest('[data-a]');if(b)done(b.dataset.a==='1'?inp.value.trim():null)});
      inp.addEventListener('keydown',function(e){if(e.key==='Enter'){e.preventDefault();done(inp.value.trim())}});
      NX.open(ov);
    });
  };

  /* ---------- abas acessíveis: NX.tabs(container, onChange) ---------- */
  NX.tabs=function(root,onChange){
    var tabs=NX.$$('[role=tab]',root),panels=tabs.map(function(t){return d.getElementById(t.getAttribute('aria-controls'))});
    function sel(i,focus){tabs.forEach(function(t,k){var on=k===i;t.setAttribute('aria-selected',on);t.tabIndex=on?0:-1;if(panels[k])panels[k].hidden=!on});if(focus)tabs[i].focus();if(onChange)onChange(tabs[i].dataset.tab,i)}
    tabs.forEach(function(t,i){t.addEventListener('click',function(){sel(i)});t.addEventListener('keydown',function(e){var n=null;if(e.key==='ArrowRight')n=(i+1)%tabs.length;if(e.key==='ArrowLeft')n=(i-1+tabs.length)%tabs.length;if(e.key==='Home')n=0;if(e.key==='End')n=tabs.length-1;if(n!=null){e.preventDefault();sel(n,true)}})});
    var start=tabs.findIndex(function(t){return t.getAttribute('aria-selected')==='true'});sel(start<0?0:start);
    return {select:function(name){var i=tabs.findIndex(function(t){return t.dataset.tab===name});if(i>-1)sel(i)}};
  };

  /* ---------- máscaras ---------- */
  NX.mask={
    cnpj:function(el){el.addEventListener('input',function(){var v=el.value.replace(/\D/g,'').slice(0,14);v=v.replace(/^(\d{2})(\d)/,'$1.$2').replace(/^(\d{2})\.(\d{3})(\d)/,'$1.$2.$3').replace(/\.(\d{3})(\d)/,'.$1/$2').replace(/(\d{4})(\d)/,'$1-$2');el.value=v})},
    money:function(el){el.addEventListener('input',function(){var dg=el.value.replace(/\D/g,'').slice(0,15);if(!dg){el.value='';return}var f=(parseInt(dg,10)/100).toFixed(2).split('.');f[0]=f[0].replace(/\B(?=(\d{3})+(?!\d))/g,'.');el.value=f[0]+','+f[1]})},
    decimal:function(el,places){places=places==null?3:places;el.addEventListener('input',function(){var v=el.value.trim();if(v.indexOf(',')>-1&&v.indexOf('.')>-1)v=v.replace(/\./g,'');else v=v.replace('.',',');v=v.replace(/[^\d,]/g,'');var hc=v.indexOf(',')>-1,p=v.split(',');var whole=(p.shift()||'0').replace(/^0+(?=\d)/,'');el.value=whole+(hc?','+p.join('').slice(0,places):'')})},
    integer:function(el){el.addEventListener('input',function(){var m=parseInt(el.maxLength,10);el.value=el.value.replace(/\D/g,'').slice(0,m>0?m:10)})},
    apply:function(root){NX.$$('[data-mask]',root).forEach(function(el){var k=el.dataset.mask;if(NX.mask[k]&&!el._m){el._m=1;NX.mask[k](el)}})}
  };

  /* ---------- mapeamento de status -> cor (uma regra só, usada por todas as telas) ---------- */
  NX.tone=function(s){
    var t=String(s||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
    if(/reprov|devolv|erro|nao selecion|não selecion|inv[aá]lid|cancel/.test(t))return 'err';
    if(/aprovad|vencedor|enviada ao erp|respondid|conforme|ok\b|sucesso/.test(t))return 'ok';
    if(/aguard|convidad|gerad|recomend|pendent|aten[cç]/.test(t))return 'warn';
    if(/abert|novo|rascunho/.test(t))return '';
    return 'info';
  };
  NX.statusBadge=function(s,extra){var tn=NX.tone(s);return '<span class="nx-badge dot '+tn+' '+(extra||'')+'">'+NX.esc(s||'—')+'</span>'};
  NX.urgBadge=function(u){var s=String(u||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,''),c='baixa',l='Baixa';if(s.indexOf('crit')>-1){c='critica';l='Crítica'}else if(s.indexOf('alta')>-1){c='alta';l='Alta'}else if(s.indexOf('med')>-1||s.indexOf('méd')>-1){c='media';l='Média'}else if(!s){return '<span class="nx-urg baixa">—</span>'}return '<span class="nx-urg '+c+'">'+l+'</span>'};

  /* ---------- API: POST JSON no webhook do Maestro ----------
     Uso: NX.api(url, {acao:'Listar'}) -> objeto (nunca lança; em falha devolve {ok:'N',erro:'…'})
     Em desenvolvimento, se window.NX_MOCK existir, ele responde no lugar do webhook. */
  NX.api=function(url,payload,opt){
    opt=opt||{};
    if(w.NX_MOCK){return Promise.resolve().then(function(){return w.NX_MOCK(url,payload)}).then(function(r){return new Promise(function(ok){setTimeout(function(){ok(r)},opt.mockDelay==null?220:opt.mockDelay)})})}
    var ctl=('AbortController' in w)?new AbortController():null,timer=ctl&&setTimeout(function(){ctl.abort()},opt.timeout||70000);
    return fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),signal:ctl&&ctl.signal})
      .then(function(r){return r.text().then(function(t){return {r:r,t:t}})})
      .then(function(o){var j;try{j=JSON.parse(o.t)}catch(e){return {ok:'N',erro:'Resposta inesperada do servidor',raw:String(o.t).slice(0,180),http:o.r.status}}return NX.unwrap(j)})
      .catch(function(e){return {ok:'N',erro:(e&&e.name==='AbortError')?'Tempo esgotado. Tente novamente.':'Falha de rede: '+(e&&e.message||e)}})
      .then(function(x){if(timer)clearTimeout(timer);return x});
  };
  /* respostas do Maestro às vezes vêm embrulhadas em RESPONSE_BODY / response */
  NX.unwrap=function(d0){var x=d0;if(x&&x.RESPONSE_BODY!==undefined){x=x.RESPONSE_BODY;if(typeof x==='string'){try{x=JSON.parse(x)}catch(e){return {ok:'N',erro:x}}}}if(x&&x.response&&typeof x.response==='object')x=x.response;return x||{}};
  NX.parseJSON=function(s,def){try{return JSON.parse(s)}catch(e){return def}};
  NX.failed=function(r){return !r||r.ok==='N'||r.ok===false||!!r.erro&&r.ok!=='S'};

  /* estado vazio / skeleton / erro reutilizáveis */
  NX.empty=function(title,text,icon){return '<div class="nx-empty">'+NX.icon(icon||'file')+'<b>'+NX.esc(title)+'</b>'+(text?'<span>'+NX.esc(text)+'</span>':'')+'</div>'};
  NX.skeleton=function(rows,h){var o='';for(var i=0;i<(rows||3);i++)o+='<div class="nx-skel" style="height:'+(h||44)+'px;margin-bottom:10px"></div>';return o};
  NX.errorBox=function(msg,retryId){return '<div class="nx-callout err">'+NX.icon('alert')+'<div><div class="ttl">Não foi possível carregar</div>'+NX.esc(msg||'')+(retryId?'<div class="nx-mt-2"><button class="nx-btn sm ghost" id="'+retryId+'">Tentar novamente</button></div>':'')+'</div></div>'};

  /* SVG simples (sem lib): barras horizontais e linha */
  NX.svgLine=function(pts,o){o=o||{};var W=o.w||520,H=o.h||140,P=10;if(!pts.length)return '';var mx=Math.max.apply(null,pts)||1,mn=Math.min(0,Math.min.apply(null,pts));var x=function(i){return P+i*(W-2*P)/Math.max(1,pts.length-1)},y=function(v){return H-P-(v-mn)*(H-2*P)/((mx-mn)||1)};var dd=pts.map(function(v,i){return (i?'L':'M')+x(i).toFixed(1)+' '+y(v).toFixed(1)}).join(' ');return '<svg viewBox="0 0 '+W+' '+H+'" width="100%" role="img" aria-label="'+NX.esc(o.label||'Tendência')+'" preserveAspectRatio="none"><path d="'+dd+' L'+x(pts.length-1).toFixed(1)+' '+(H-P)+' L'+x(0)+' '+(H-P)+'Z" fill="var(--brand-soft)"/><path d="'+dd+'" fill="none" stroke="var(--brand)" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"/></svg>'};

  /* ícone de tema (claro/escuro) manual — só para telas standalone */
  NX.toggleTheme=function(){var r=d.documentElement,cur=r.getAttribute('data-theme');r.setAttribute('data-theme',cur==='dark'?'light':'dark')};

  /* utilitário: injeta HTML e liga máscaras */
  NX.html=function(el,h){if(typeof el==='string')el=d.getElementById(el);if(el){el.innerHTML=h;NX.mask.apply(el)}return el};

  /* ready */
  NX.ready=function(fn){if(d.readyState==='loading')d.addEventListener('DOMContentLoaded',fn);else fn()};
})(window,document);
