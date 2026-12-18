import unittest
import demo
from trv_math import face_chain, nearest, duplicate, EPS

class Geometry(unittest.TestCase):
    def setUp(self):
        self.pairs=[[(3230,'d'),(3000,'c')],[(230,'b'),(0,'a')]]
    def test_order(self):
        self.assertEqual(''.join(p[1] for p in face_chain(self.pairs)),'abcd')
    def test_overall(self):
        self.assertEqual(face_chain(self.pairs,True),[(0,'a'),(3230,'d')])
    def test_abutting(self):
        self.pairs[0][1]=(230+EPS/2,'c')
        self.assertEqual(len(face_chain(self.pairs)),3)
    def test_overlap(self):
        self.pairs[0][1]=(229,'c')
        self.assertRaises(ValueError,face_chain,self.pairs)
    def test_one(self):
        self.assertRaises(ValueError,face_chain,self.pairs[:1])
    def test_device(self):
        self.assertEqual(nearest([(4,'far'),(-2,'near')])[1],'near')
    def test_tie(self):
        self.assertRaises(ValueError,nearest,[(1,'a'),(-1,'b')])
    def test_coincident(self):
        self.assertRaises(ValueError,nearest,[(0,'a')])
    def test_reversed(self):
        self.assertTrue(duplicate([('b','a')],['a','b']))
        self.assertFalse(duplicate([('b','a')],['a','c']))
