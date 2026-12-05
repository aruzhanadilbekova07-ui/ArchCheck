import re,json
from pathlib import Path
import fitz
TYPES=['Квартира','Многоквартирный дом','Частный дом','Общежитие','Выставочный павильон','Кафе / ресторан / столовая','Школа / детский сад','Университет / колледж','Офис','Магазин / ТЦ','Музей / библиотека','Театр / кинотеатр','Спортивное сооружение','Гостиница','Больница / поликлиника']
TOPICS=['Площади и габариты','Эвакуация и пожарная безопасность','Доступность МГН','Санитарные помещения','Освещение','Вентиляция','Вместимость','Инженерные системы']
def load_documents(folder, object_type=None):
 out=[]
 catalog=Path(folder)/"catalog.json"
 if catalog.exists():
  for r in json.loads(catalog.read_text(encoding="utf-8")):
   if object_type is None or object_type in r["types"]:
    out.append((r["title"]+" | "+r["url"],r["point"],r["text"]))
 for f in sorted(Path(folder).glob('*.pdf')):
  with fitz.open(f) as doc:
   for i,p in enumerate(doc):
    text=p.get_text().strip()
    for start in range(0,len(text),1800):
     out.append((f.name,i+1,text[start:start+2100]))
 return out

def retrieve(chunks,query,limit=8):
 words=set(re.findall(r'\w{4,}',query.lower()))
 ranked=sorted(chunks,key=lambda c:sum(w in c[2].lower() for w in words),reverse=True)
 return ranked[:limit]
