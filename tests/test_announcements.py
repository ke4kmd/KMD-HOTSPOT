import unittest
from datetime import datetime
from kmd.announcements import due,validate
class AnnouncementTests(unittest.TestCase):
    def test_idle(self):
        r=validate(dict(profile='test',kind='idle',message='Test group'),{'test':{'number':'1'}})
        self.assertIsNone(due(r,1000,599,{})); self.assertTrue(due(r,1000,600,{})); self.assertIsNone(due(r,1000,600,{r['id']:{'at':500}}))
    def test_daily_weekly(self):
        now=datetime(2026,11,16,9,0).timestamp(); r=validate(dict(profile='test',kind='weekly',message='Net',clock='09:00',day=0),{'test':{}})
        self.assertEqual(due(r,now,10,{}),'2026-11-16'); self.assertIsNone(due(r,now,10,{r['id']:{'key':'2026-11-16'}}));r['enabled']=False; self.assertIsNone(due(r,now,10,{}))
    def test_manual(self):
        r=validate(dict(profile='test',kind='manual',message='Hello'),{'test':{}})
        self.assertEqual(due(r,r['created']+10,2,{}),'once'); self.assertIsNone(due(r,r['created']+121,2,{}))
