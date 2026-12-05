import re
from core import num

def reconcile(primary, secondary):
    def key(r): return re.sub(r'[^\w]','',str(r.get('name','')).lower().replace('ё','е'))
    out=[]
    for r in primary:
        r=dict(r); matches=[s for s in secondary if key(s)==key(r)]
        if len(matches)==1 and sum(key(p)==key(r) for p in primary)==1:
            s=matches[0]
            for f in ('area','width','height','floor'):
                a,b=num(r.get(f)),num(s.get(f))
                if a is not None and b is not None and abs(a-b)>.02:
                    r[f]=None; r['evidence']=str(r.get('evidence',''))+f' | Расхождение {f}: {a} / {b}; сверить.'
        out.append(r)
    return out

FOOD={'Кафе':1.6,'Ресторан':1.8,'Ресторан с эстрадой и танцплощадкой':2.0,'Общедоступная столовая':1.8,'Быстрое обслуживание':1.2,'Столовая школы или вуза':.8}
def food_check(kind,seats,area,confirmed):
    threshold=FOOD[kind]*seats if seats else None
    actual=num(area)
    status='Уточнить применимость' if not confirmed else 'Нет данных' if not threshold or actual is None else 'Соответствует правилу базы' if actual>=threshold else 'Отклонение'
    return dict(room='Обеденный зал',rule='Минимальная площадь зала без раздаточной',status=status,actual=actual,required=threshold,source='ҚР ДСМ-16, приложение 1 | https://adilet.zan.kz/rus/docs/V2200026866')
