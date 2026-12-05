import re
from pathlib import Path
import fitz
TYPES=['Квартира','Многоквартирный дом','Частный дом','Общежитие','Выставочный павильон','Кафе / ресторан / столовая','Школа / детский сад','Университет / колледж','Офис','Магазин / ТЦ','Музей / библиотека','Театр / кинотеатр','Спортивное сооружение','Гостиница','Больница / поликлиника']
TOPICS=['Площади и габариты','Эвакуация и пожарная безопасность','Доступность МГН','Санитарные помещения','Освещение','Вентиляция','Вместимость','Инженерные системы']
def load_documents(folder):
 out=[]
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
 return [c for c in ranked if any(w in c[2].lower() for w in words)][:limit]
