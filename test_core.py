import unittest,json
from core import check,totals
class Test(unittest.TestCase):
 def test_rules(self):
  with open('norms.json') as f: rules=json.load(f)
  rows=[dict(name='Кухня',cat='kitchen',area=7),dict(name='Спальня',cat='bedroom',area=12)]
  a=check(rows,rules,2,'Одна квартира','III'); self.assertTrue(any(x['status']=='Отклонение' for x in a)); self.assertEqual(totals(rows)['living'],12); self.assertTrue(any(x['status']=='Нет данных' for x in a)); self.assertFalse(any(x['status']=='Отклонение' for x in check(rows,rules,2,'Одна квартира')))
