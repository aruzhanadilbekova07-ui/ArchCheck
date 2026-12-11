"""Compact, honest rule summary. Reference entries never inflate check counters."""
PASS='Соответствует правилу базы'
FAIL='Отклонение'

def split_results(results):
    """Numerical checks vs informational references; keep status for traceability."""
    scored=[r for r in results if r.get('kind','порог') != 'справка']
    references=[r for r in results if r.get('kind','порог') == 'справка']
    passed=[r for r in scored if r.get('status')==PASS]
    failed=[r for r in scored if r.get('status')==FAIL]
    unknown=[r for r in scored if r.get('status') not in (PASS,FAIL)]
    return {'scored':scored,'references':references,'passed':passed,'failed':failed,'unknown':unknown}

def status_message(parts):
    p,f,u=[len(parts[k]) for k in ('passed','failed','unknown')]
    if not (p+f+u):return 'Нет применимых числовых правил для выбранного объекта. Проверьте назначение помещений и библиотеку норм.'
    if p+f==0:return f'Не удалось выполнить числовые проверки. {u} правил требуют исходных данных или подтверждения применимости.'
    return f'Проверено численно: {p+f}. Соответствует: {p}. Отклонения: {f}. Не удалось проверить: {u}.'
