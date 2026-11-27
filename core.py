import math

def num(x):
 try:
  v=float(x); return v if math.isfinite(v) and v>0 else None
 except (TypeError,ValueError): return None

def totals(rows):
 rs=[r for r in rows if r.get('cat') not in ('door','door_stair','apartment')]
 return {'area':sum(num(r.get('area')) or 0 for r in rs if r.get('cat')!='kitchen_dining'),'living':sum(num(r.get('area')) or 0 for r in rs if r.get('cat') in ('living','bedroom')),'missing':sum(num(r.get('area')) is None or r.get('cat')=='kitchen_dining' for r in rs)}

def check(rows,rules,count,scope):
 out=[]
 for r in rows:
  for u in rules:
   if r.get('cat')!=u['cat']: continue
   if u['cat']=='apartment': continue
   v=num(r.get(u['field'])); conditional=u['id'] in ('R15','R16','R17','R18','R20')
   if conditional: status='Уточнить применимость'
   elif ('minRooms' in u or 'maxRooms' in u) and (not count or scope!='Одна квартира'): status='Уточнить число комнат'
   elif count and not (u.get('minRooms',0)<=count<=u.get('maxRooms',999)): continue
   elif v is None: status='Нет данных'
   else: status='Соответствует правилу базы' if v>=u['val'] else 'Отклонение'
   out.append(dict(room=r.get('name'),rule=u['text'],status=status,actual=v,required=u['val'],source=u['src']))
 return out
