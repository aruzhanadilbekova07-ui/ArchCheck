import re, math
import pytesseract
from PIL import ImageOps, Image
PATTERNS=[('kitchen_dining',r'кухня[-– ]столовая'),('bedroom',r'спальня|жилая(?:\s+комната)?|комната|bedroom|жатын бөлме'),('living',r'гостиная|общая комната|living room|қонақ бөлме'),('kitchen',r'кухня|kitchen|ас үй'),('corridor',r'коридор|прихожая|hall|дәліз'),('bathroom',r'санузел|ванная|bathroom|[сc]\s*\.?\s*[уy]\.'),('other',r'кладовая|гардероб|балкон|лоджия')]
def row(name,cat,area=None,evidence=''):
 return dict(name=name,cat=cat,area=area,floor=None,width=None,height=None,evidence=evidence)
def extract(text):
 rows=[]
 for line in text.splitlines():
  for cat,pat in PATTERNS:
   m=re.search(pat,line,re.I)
   if m:
    a=re.search(r'(\d{1,4}(?:[.,]\d{1,3})?)\s*(?:м\s*[²2]|m\s*[²2]|кв\.?\s*м)',line[m.end():],re.I)
    rows.append(row(m.group(),cat,float(a.group(1).replace(',','.')) if a else None,line)); break
 return rows

def recognize(img,hint=''):
 img=ImageOps.exif_transpose(img).convert('RGB'); w,h=img.size
 scale=min(4,3000/max(w,h)); im=ImageOps.autocontrast(ImageOps.grayscale(img.resize((int(w*scale),int(h*scale)),Image.Resampling.LANCZOS)))
 labels=[]; nums=[]; texts=[]
 for psm in (11,6):
  d=pytesseract.image_to_data(im,lang='rus+eng+kaz',config=f'--psm {psm}',output_type=pytesseract.Output.DICT,timeout=40)
  for i,t in enumerate(d['text']):
   t=t.strip(); x=(d['left'][i]+d['width'][i]/2)/im.width; y=(d['top'][i]+d['height'][i]/2)/im.height
   if not t: continue
   texts.append(t)
   for cat,pat in PATTERNS:
    if re.fullmatch(pat,t,re.I):
     if not any(c==cat and abs(x-a)<.10 and abs(y-b)<.05 for _,c,a,b in labels): labels.append((t,cat,x,y))
     break
   m=re.fullmatch(r'(\d{1,3}[.,]\d{2})[.]?',t)
   if m:
    v=float(m.group(1).replace(',','.'))
    if not any(v==n and abs(x-a)<.05 and abs(y-b)<.05 for n,a,b in nums): nums.append((v,x,y))
 # Pair nearby labels and decimal annotations, preferring numbers below labels.
 # Large standalone totals are deliberately not assigned as room areas.
 pairs=[]
 for i,(_,cat,x,y) in enumerate(labels):
  for j,(v,a,b) in enumerate(nums):
   if v>=60 or b<y-.025 or abs(x-a)>.25 or b-y>.24: continue
   cost=math.hypot((x-a)*1.4,b-y)+(.12 if b<y else 0)
   pairs.append((cost,i,j))
 used=set(); assigned={}
 for _,i,j in sorted(pairs):
  if i not in assigned and j not in used: assigned[i]=j; used.add(j)
 rows=[]
 for i,(name,cat,x,y) in enumerate(labels):
  v=nums[assigned[i]][0] if i in assigned else None
  rows.append(row(name,cat,v,'OCR: '+name+(f' / {v} (предположение)' if v else '')))
 return rows or extract(hint),'OCR с координатами; площади предположительные', ' '.join(texts)

def pdf_schedule(page):
    """Read schedule by spatial alignment, not PDF stream order."""
    text=page.get_text()
    anchors=page.search_for('Экспликация помещений')
    for anchor in anchors:
        clip=(max(0,anchor.x0-page.rect.width*.12),anchor.y0,page.rect.width,page.rect.height)
        words=page.get_text('words',clip=clip)
        lines=[]
        for w in sorted(words,key=lambda w:( (w[1]+w[3])/2,w[0])):
            y=(w[1]+w[3])/2
            if not lines or abs(y-lines[-1][0])>3: lines.append((y,[w]))
            else: lines[-1][1].append(w)
        rows=[]; total=None
        for _, ws in lines:
            s=' '.join(w[4] for w in sorted(ws,key=lambda w:w[0]))
            m=re.fullmatch(r'\s*\d+\s+([А-Яа-яЁёA-Za-z][А-Яа-яЁёA-Za-z\s–-]+?)\s+(\d+[,.]\d{2})\s*(?:м[²2])?\s*',s)
            if m:
                name=m[1]; cat=next((c for c,p in PATTERNS if re.fullmatch(p,name,re.I)), 'other')
                if re.fullmatch(r'кухня[-– ]гостиная',name,re.I): cat='kitchen_living'
                rows.append(row(name,cat,float(m[2].replace(',','.')),'Экспликация PDF: '+s))
            elif rows and re.search(r'\d+[,.]\d{2}\s*м[²2]',s):
                total=float(re.search(r'(\d+[,.]\d{2})\s*м[²2]',s)[1].replace(',','.')); break
        if rows: return rows,total
    return [],None
