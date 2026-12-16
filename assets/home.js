const stories=JSON.parse(document.getElementById('edition-data').textContent);
const E=(tag,cls,txt)=>{const a=document.createElement(tag);if(cls)a.className=cls;if(txt!=null)a.textContent=txt;return a};
const $=id=>document.getElementById(id);
const regions=['World','Americas','Europe','Africa','Asia','Oceania'];
const flag=code=>String.fromCodePoint(...Array.from(code,c=>127397+c.charCodeAt(0)));
let region='World', active=stories[0]?.code;
function art(s) {
 const a=E('div','art');const stamp=E('span','stamp kicker',s.region+' / '+s.topic);a.append(stamp);
 a.insertAdjacentHTML('beforeend','<svg viewBox="0 0 360 360" fill="none" aria-hidden="true"><circle cx="180" cy="180" r="158" stroke="currentColor"/><circle cx="180" cy="180" r="142" stroke="currentColor" opacity=".55"/><ellipse cx="180" cy="180" rx="94" ry="158" stroke="currentColor"/><ellipse cx="180" cy="180" rx="40" ry="158" stroke="currentColor"/><path d="M23 180h314M39 115h282M39 245h282M87 52h186M87 308h186" stroke="currentColor"/><circle cx="228" cy="115" r="7" fill="#f1dd94"/></svg>');
 a.append(E('strong',null,s.country));return a;
}
function render(){
 const q=$('q').value.trim().toLowerCase();
 const available=stories.filter(s=>region==='World'||s.region===region);
 const visible=available.filter(s=>s.country.toLowerCase().includes(q));
 if(!visible.some(s=>s.code===active)) active=visible[0]?.code;
 for(const b of $('regions').children)b.setAttribute('aria-pressed',b.textContent===region);
 $('coverage').textContent='Sample edition · '+available.length+' '+(available.length===1?'country':'countries');
 $('countries').replaceChildren(...visible.map(s=>{const b=E('button','row',flag(s.code)+'  '+s.country);b.setAttribute('aria-current',s.code===active);b.onclick=()=>{active=s.code;render();$('countries').querySelector('[aria-current=true]')?.focus()};return b}));
 const current=visible.find(s=>s.code===active);
 if(!current){$('story').replaceChildren(E('p','empty','No countries match that search.'));$('headlines').replaceChildren();return}
 const copy=E('div','copy');copy.append(E('div','meta kicker',current.topic),E('h1',null,current.title),E('p',null,current.brief));
 const link=E('a','brief-link','Read the brief');link.href=current.href;copy.append(link);
 $('story').replaceChildren(art(current),copy);
 const rest=visible.filter(s=>s.code!==active);
 $('headlines').replaceChildren(...(rest.length?rest.map(s=>{const b=E('button','row');b.append(E('small',null,s.country),E('span',null,s.title));b.onclick=()=>{active=s.code;render();const h=$('story').querySelector('h1');h.tabIndex=-1;h.focus();};return b}):[E('p',null,'One lead story in this view.')]));
}
for(const r of regions){const b=E('button',null,r);b.onclick=()=>{region=r;$('q').value='';render()};$('regions').append(b)}
$('q').oninput=render;
render();
