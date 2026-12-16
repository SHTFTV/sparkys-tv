from pathlib import Path
from html import escape as e
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from email.utils import format_datetime
import json, re
from xml.etree import ElementTree as ET
now=datetime.now(timezone.utc).replace(microsecond=0)
zone=ZoneInfo("America/Los_Angeles")
today=now.astimezone(zone).date()
stamp=now.isoformat()
date=today.strftime('%B %d, %Y').replace(' 0',' ')
q=Path('editorial/queue.json')
log=Path('editorial/releases.json')
stock=Path('site/editorial-stock.json')
items=json.loads(q.read_text())
history=json.loads(log.read_text())
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
if any(datetime.fromisoformat(x['published']).astimezone(zone).date()>=today for x in history):
 print('Already released today')
 raise SystemExit(0)
if not items:raise SystemExit('No reviewed items in queue')
a=items.pop(0)
slug=a['slug']
assert re.fullmatch('[a-z0-9-]+',slug)
path='/guides/'+slug+'/'
url='https://sparkys.tv'+path
article=Path('site'+path+'index.html')
assert not article.exists() and not any(x['title'].lower()==a['title'].lower() for x in history)
t=e(a['title']);desc=e(a['intro']);cat=e(a['category'])
img='/images/'+a['image']+'.jpg'
assert a['image'] in ['residential-lighting','commercial-lighting','electrical-projects']
schema={'@context':'https://schema.org','@type':'BlogPosting','headline':a['title'],'description':a['intro'],'datePublished':stamp,'dateModified':stamp,'mainEntityOfPage':url,'image':'https://sparkys.tv'+img,'author':{'@type':'Organization','name':'Sparkys.tv'},'publisher':{'@id':'https://sparkys.tv/#organization'}}
template=Path('site/guides/lighting-plan-before-fixtures/index.html').read_text()
head=template.split('<title>')[0]+f'<title>{t} | Sparkys.tv</title><meta name="description" content="{desc}"><link rel="canonical" href="{url}"><link rel="alternate" type="application/rss+xml" href="/feed.xml"><link rel="stylesheet" href="/sparkys.css"><script defer src="/sparkys.js"></script><script type="application/ld+json">'+json.dumps(schema).replace('<','\\u003c')+'</script><link rel="icon"'+template.split('<link rel="icon"',1)[1].split('<main')[0].replace('/images/residential-lighting.jpg',img).replace('Concept living room and kitchen with pendant, recessed and accent lighting',cat+' concept illustration')
timed=f'<time datetime="{stamp}">{date}</time>'
body=f'<main id="main"><article class="wrap section content"><a class="crumb" href="/guides/">← Sparkys journal</a><h1>{t}</h1><p class="article-date">{cat} · Published {timed} · Sparkys editorial</p><p class="lead">{desc}</p><figure class="service-visual"><img src="{img}" width="1536" height="1024" alt="{cat} concept illustration"><figcaption>AI-generated concept illustration</figcaption></figure>'
for h,*paras in a['sections']:body+='<h2>'+e(h)+'</h2>'+''.join('<p>'+e(p)+'</p>' for p in paras)
body+='<p><a href="/guides/electrical-project-brief/">Prepare an electrical project brief →</a></p><p><a href="/guides/">Explore the journal</a></p></article></main>'
article.parent.mkdir(parents=True)
article.write_text(head+body+template.split('</main>',1)[1])
card=f'<article class="journal-card"><a href="{path}"><img src="{img}" width="1536" height="1024" loading="lazy" alt="{cat} concept illustration"><div><p class="eyebrow">{cat}</p><p class="article-date">Published {timed}</p><h3>{t}</h3><span>Read the story →</span><small>Concept illustration</small></div></a></article>'
for f in ['site/index.html','site/guides/index.html']:
 p=Path(f);s=p.read_text()
 mark='<div class="journal-grid">'
 assert s.count(mark)==1 and path not in s
 s=s.replace(mark,mark+card,1)
 if f=='site/index.html':
  s,n=re.subn('Latest content update: <time.*?</time>','Latest content update: '+timed,s,count=1)
  assert n==1
  before,grid=s.split(mark,1)
  cards=re.findall('<article class="journal-card">.*?</article>',grid)
  for old in cards[4:]:grid=grid.replace(old,'',1)
  before,n=re.subn(r'(<div [^>]*class="journal-track"[^>]*>)(?:<article class="journal-card">.*?</article>){4}',lambda m:m[1]+''.join(cards[:4]),before,count=1)
  assert n==1
  s=before+mark+grid
  assert path in grid and len(cards)>=4
 if 'href="/feed.xml"' not in s:s=s.replace('</head>','<link rel="alternate" type="application/rss+xml" href="/feed.xml"></head>')
 p.write_text(s)
history.insert(0,dict(slug=slug,title=a['title'],intro=a['intro'],published=stamp))
rss=ET.Element('rss',version='2.0')
ch=ET.SubElement(rss,'channel')
for tag,val in [('title','Sparkys Journal'),('link','https://sparkys.tv/guides/'),('description','Electrical project planning and design')]:ET.SubElement(ch,tag).text=val
for row in history[:50]:
 item=ET.SubElement(ch,'item')
 u='https://sparkys.tv/guides/'+row['slug']+'/'
 for tag,val in [('title',row['title']),('link',u),('guid',u),('description',row['intro']),('pubDate',format_datetime(datetime.fromisoformat(row['published'])))]:ET.SubElement(item,tag).text=val
ET.ElementTree(rss).write('site/feed.xml',encoding='utf-8',xml_declaration=True)
p=Path('site/sitemap.xml');s=p.read_text()
assert url not in s and '</urlset>' in s
s=s.replace('</urlset>',f'<url><loc>{url}</loc><lastmod>{stamp}</lastmod></url></urlset>')
ET.fromstring(s);p.write_text(s)
save(q,items);save(log,history)
save(stock,dict(site='sparkys.tv',ready=len(items),checkedAt=stamp))
print(url)
