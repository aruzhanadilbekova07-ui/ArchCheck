import unittest
from quality import reconcile,food_check
class Quality(unittest.TestCase):
 def test_conflict(self):
  self.assertIsNone(reconcile([{'name':'Спальня','area':20}],[{'name':'Спальня','area':59}])[0]['area'])
 def test_food(self):
  self.assertEqual(food_check('Кафе',20,30,True)['status'],'Отклонение')
  self.assertEqual(food_check('Кафе',20,32,True)['status'],'Соответствует правилу базы')
  self.assertEqual(food_check('Кафе',20,32,False)['status'],'Уточнить применимость')
