import re
import pytesseract
from PIL import ImageOps
PATTERNS=[('kitchen_dining',r'кухня[-– ]столовая'),('bedroom',r'спальня|bedroom|жатын бөлме'),('living',r'гостиная|общая комната|living room|қонақ бөлме'),('kitchen',r'кухня|kitchen|ас үй'),('corridor',r'коридор|прихожая|hall|дәліз'),('bathroom',r'санузел|ванная|bathroom'),('other',r'кладовая|гардероб|балкон|лоджия')]
def extract(text):
 rows=[]
 for line in text.splitlines():
  for cat,pat in PATTERNS:
   m=re.search(pat,line,re.I)
   if not m: continue
   tail=line[m.end():]; a=re.search(r'(\d{1,4}(?:[.,]\d{1,3})?)\s*(?:м\s*[²2]|m\s*[²2]|кв\.?\s*м)',tail,re.I)
   rows.append(dict(name=m.group(),cat=cat,area=float(a.group(1).replace(',','.')) if a else None,floor=None,width=None,height=None,evidence=line.strip()))
   break
 return rows

def recognize(img,hint=''):
 rows=extract(hint)
 if rows and any(r['area'] is not None for r in rows): return rows,'Текст PDF/DXF',hint
 text=pytesseract.image_to_string(ImageOps.autocontrast(ImageOps.grayscale(img)),lang='rus+eng+kaz',config='--psm 11',timeout=40)
 return extract(text) or rows,'OCR Tesseract (нейросетевое распознавание текста)',text
