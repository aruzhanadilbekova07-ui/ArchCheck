import unittest
from status_logic import split_results,status_message
from core import check
class Cases(unittest.TestCase):
 def test_distinguishes_references(self):
  rules=[dict(cat='bedroom',field='area',val=10,kind='порог',text='Площадь',src='source',url='url',classes=['III']),dict(cat='bedroom',field='height',val=2.5,kind='справка',text='Высота',src='source',url='url',classes=['III'])]
  rows=[dict(name='Спальня',cat='bedroom',area=20,height=3)]
  p=split_results(check(rows,rules,2,'Одна квартира','III'))
  self.assertEqual((len(p['passed']),len(p['references']),len(p['unknown'])),(1,1,0))
 def test_no_unproven_pass(self):
  rules=[dict(cat='bedroom',field='area',val=10,kind='порог',text='Площадь',src='source',url='url',classes=['III'])]
  r=check([dict(name='Спальня',cat='bedroom',area=20)],rules,1,'Одна квартира','Неизвестно')
  self.assertEqual(len(split_results(r)['passed']),0)
 def test_red_if_below_minimum(self):
  rules=[dict(cat='bedroom',field='area',val=10,kind='порог',text='Площадь',src='source',url='url',classes=['III'])]
  r=check([dict(name='Спальня',cat='bedroom',area=8)],rules,1,'Одна квартира','III')
  self.assertEqual(len(split_results(r)['failed']),1)
if __name__=='__main__':unittest.main()
