import math

def num(x):
 try:
  v=float(x); return v if math.isfinite(v) and v>0 else None
 except (TypeError,ValueError): return None

def totals(rows):
 rs=[r for r in rows if r.get('cat') not in ('door','door_stair','apartment')]
 return {'area':sum(num(r.get('area')) or 0 for r in rs ),'living':sum(num(r.get('area')) or 0 for r in rs if r.get('cat') in ('living','bedroom')),'missing':sum(num(r.get('area')) is None for r in rs)}

def check(rows,rules,count,scope,building_class='Неизвестно'):
 out=[]
 for row in rows:
  for u in rules:
   if row.get('cat')!=u['cat']: continue
   if u.get('classes') and building_class not in u['classes'] and building_class!='Неизвестно': continue
   if count and not u.get('minRooms',0)<=count<=u.get('maxRooms',999): continue
   v=num(row.get(u['field']))
   if u['kind']=='справка' or (u.get('classes') and building_class=='Неизвестно') or (u.get('minRooms') and not count) or (scope!='Одна квартира' and u['cat']!='concierge') or (scope=='Одна квартира' and u['cat']=='concierge'): status='Уточнить применимость'
   elif v is None: status='Нет данных'
   else: status='Соответствует правилу базы' if v>=u['val'] else 'Отклонение'
   out.append(dict(room=row.get('name'),rule=u['text'],status=status,actual=v,required=u['val'],source=u['src']+' | '+u['url'], kind=u.get('kind','порог'), field=u['field'], category=u['cat'], rule_id=u.get('id','')))
 return out
