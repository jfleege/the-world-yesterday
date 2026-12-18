const stories=JSON.parse(document.getElementById('edition-data').textContent);
const directory=JSON.parse(document.getElementById('country-data').textContent);
const byCode=new Map(stories.map(s=>[s.code,s]));
const searchKey=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,'');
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
function readerBody(story) {
 const byParagraph=new Map();
 for(const link of story.links||[]){
  if(!byParagraph.has(link.paragraph)) byParagraph.set(link.paragraph,[]);
  byParagraph.get(link.paragraph).push(link);
 }
 return story.paragraphs.map((p,i)=>{
  const paragraph=E('p');
  const chars=Array.from(p);
  const spans=(byParagraph.get(i)||[]).sort((a,b)=>a.start-b.start);
  let offset=0;
  for(const span of spans){
   paragraph.append(chars.slice(offset,span.start).join(''));
   const url=new URL(span.url);
   if(url.protocol!=='https:'||url.username||url.password) throw new Error('Invalid article link');
   const a=E('a',null,chars.slice(span.start,span.end).join(''));a.href=url.href;
   paragraph.append(a);
   offset=span.end;
  }
  paragraph.append(chars.slice(offset).join(''));
  return paragraph;
 });
}
function readerSources(story){
 const sources=E('p','reader-credit',story.rights_note?story.rights_note+' ':'');
 const original=E('a',null,'Original source ↗');original.href=story.source_url;sources.append(original);
 if(story.rights_url){
  sources.append(' · ');
  const terms=E('a',null,story.reuse_code==='permission'?'Reuse terms':story.reuse_code);terms.href=story.rights_url;sources.append(terms);
 }
 return sources;
}
function render(){
 const q=searchKey($('q').value.trim());
 const available=directory.filter(s=>region==='World'||s.region===region);
 const availableStories=stories.filter(s=>region==='World'||s.region===region);
 const visible=available.filter(s=>(!$('with-briefs').checked||byCode.has(s.code))&&[s.country,s.code,...(s.aliases||[])].some(name=>searchKey(name).includes(q)));
 if(!visible.some(s=>s.code===active)) active=availableStories.find(s=>visible.some(c=>c.code===s.code))?.code??visible[0]?.code;
 for(const b of $('regions').children)b.setAttribute('aria-pressed',b.textContent===region);
 $('coverage').textContent=`${availableStories.length} of ${available.length} with a cleared English article`;
 $('countries').replaceChildren(...visible.map(s=>{
  const b=E('button','row',flag(s.code)+'  '+s.country);
  if(byCode.has(s.code)) b.append(E('small','has-brief','Full article available'));
  b.setAttribute('aria-current',s.code===active);
  b.onclick=()=>{active=s.code;render();$('countries').querySelector('[aria-current=true]')?.focus()};
  return b
 }));
 const country=visible.find(s=>s.code===active);
 const current=byCode.get(active);
 if(!country){
  $('story').replaceChildren(E('p','empty','No countries match those filters.'));
 }else if(!current){
  const copy=E('div','copy');
  copy.append(E('div','meta kicker','Coverage gap'),E('h1',null,country.country),E('p',null,'No full English article was cleared for this country in this edition. This doesn’t mean there was no local news.'));
  $('story').replaceChildren(art({...country,topic:'Coverage'}),copy);
 }else{
  const copy=E('div','copy');copy.append(E('div','meta kicker',current.topic),E('h1',null,current.title),E('p','reader-credit',`By ${current.author} · ${current.credit_text}`),...readerBody(current),readerSources(current));
  const link=E('a','brief-link','Article page and source credits');link.href=current.href;copy.append(link);
  $('story').replaceChildren(art(current),copy);
 }
 const rest=availableStories.filter(s=>s.code!==active);
 $('headlines').replaceChildren(...(rest.length?rest.map(s=>{const b=E('button','row');b.append(E('small',null,s.country),E('span',null,s.title),E('span','rail-summary',s.brief));b.onclick=()=>{$('q').value='';active=s.code;render();const h=$('story').querySelector('h1');h.tabIndex=-1;h.focus();};return b}):[E('p',null,availableStories.length?'One cleared article in this region.':'No cleared English articles in this region yet.')]));
}
for(const r of regions){const b=E('button',null,r);b.onclick=()=>{region=r;$('q').value='';render()};$('regions').append(b)}
$('q').oninput=render;
$('with-briefs').onchange=render;
render();
