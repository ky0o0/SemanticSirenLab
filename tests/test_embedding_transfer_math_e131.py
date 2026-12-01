"""Synthetic optimizer math only; no real classifier or dataset accuracy."""
import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from yamnet_embedding_transfer_e131 import loss_and_gradient,adam_step


class Gradient(unittest.TestCase):
    def setUp(self):
        rng=np.random.default_rng(7);self.x=rng.normal(size=(5,3));self.y=np.array([0,1,2,1,0])
        self.w=rng.normal(size=(3,3));self.b=rng.normal(size=3);self.weights=np.array([1.,2.,.5,1.,.5])
    def loss(self,w,b,penalty=.01):return loss_and_gradient(self.x,self.y,w,b,self.weights,penalty)
    def test_gradient_finite_difference(self):
        _,gw,gb=self.loss(self.w,self.b);eps=1e-6
        for index in np.ndindex(self.w.shape):
            plus=self.w.copy();minus=self.w.copy();plus[index]+=eps;minus[index]-=eps
            numerical=(self.loss(plus,self.b)[0]-self.loss(minus,self.b)[0])/(2*eps)
            self.assertAlmostEqual(gw[index],numerical,places=8)
        for index in range(3):
            plus=self.b.copy();minus=self.b.copy();plus[index]+=eps;minus[index]-=eps
            numerical=(self.loss(self.w,plus)[0]-self.loss(self.w,minus)[0])/(2*eps)
            self.assertAlmostEqual(gb[index],numerical,places=8)
    def test_common_logit_offset_invariant(self):
        a=self.loss(self.w,self.b);b=self.loss(self.w,self.b+1000)
        for first,second in zip(a,b):np.testing.assert_allclose(first,second,atol=1e-12)
    def test_l2_penalizes_weights_not_bias(self):
        a=self.loss(self.w,self.b,0);b=self.loss(self.w,self.b,.01)
        self.assertAlmostEqual(b[0]-a[0],.005*np.sum(self.w*self.w),places=12)
        np.testing.assert_allclose(b[1]-a[1],.01*self.w,atol=1e-15);np.testing.assert_array_equal(a[2],b[2])
    def test_zero_logits_balanced_loss(self):
        loss,_,_=self.loss(np.zeros((3,3)),np.zeros(3),0)
        self.assertAlmostEqual(loss,np.mean(self.weights)*np.log(3),places=12)
    def test_softmax_bias_gradient_sums_to_zero(self):self.assertAlmostEqual(float(self.loss(self.w,self.b)[2].sum()),0.,places=12)
    def test_adam_resume_keeps_step_and_both_moments(self):
        gradients=[np.array([.2+i/10,-.4+i/20]) for i in range(8)]
        value=np.array([1.,-2.]);m=np.zeros(2);v=np.zeros(2)
        checkpoints=[]
        for i,g in enumerate(gradients,1):
            value,m,v=adam_step(value,g,m,v,i)
            if i==3:checkpoints=[value.copy(),m.copy(),v.copy()]
        resumed,rm,rv=checkpoints
        for i in range(3,8):resumed,rm,rv=adam_step(resumed,gradients[i],rm,rv,i+1)
        np.testing.assert_array_equal(resumed,value);np.testing.assert_array_equal(rm,m);np.testing.assert_array_equal(rv,v)


if __name__=='__main__':unittest.main()
