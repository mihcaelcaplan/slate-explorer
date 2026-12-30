"""Do the path measures compute what the paper defines? Run: python scripts/shapes/check.py"""
import sys,time,itertools,numpy as np; import paths as p
r=np.random.default_rng(0); bad=0; t=time.time()
for k in range(300):
    n=r.integers(4,10); X=r.normal(size=(n,300 if k%2 else 2)); D=p.distances(X)
    e=min(D[0,q[0]]+sum(D[a,b] for a,b in zip(q,q[1:]))+D[q[-1],n-1] for q in itertools.permutations(range(1,n-1))); h=p.shortest(D,0,n-1); assert h>=e-1e-9; bad+=h>e*1.0001
print('not optimal',bad,'of 300')
X=r.normal(size=(45,300)); D=p.distances(X); o=p.shuffles(np.arange(45)//4,'all',500,r); t=time.time(); m=p.measure(D,o); print('500 x T=45',time.time()-t,m.mean(0))
# volume against an iterative minimum-volume ellipsoid (Khachiyan) in the spanned subspace
def khachiyan(X,tol=1e-7):
    U,s,Vt=np.linalg.svd(X-X.mean(0),full_matrices=False); q=len(X)-1; Y=(U*s)[:,:q]; n,d=Y.shape; Q=np.column_stack([Y,np.ones(n)]).T; u=np.ones(n)*r.dirichlet(np.ones(n)*5)
    for _ in range(200000):
        M=np.einsum('ij,ji->i',Q.T@np.linalg.inv(Q*u@Q.T),Q); j=M.argmax(); st=(M[j]-d-1)/((d+1)*(M[j]-1)); nu=(1-st)*u; nu[j]+=st
        if np.linalg.norm(nu-u)<tol: break
        u=nu
    c=Y.T@u; A=np.linalg.inv((Y.T*u)@Y-np.outer(c,c))/d; return np.exp(np.mean(np.log(1/np.sqrt(np.linalg.eigvalsh(A)))))
X=r.normal(size=(8,300)); print('volume closed form',p.volume(X),'iterative',khachiyan(X))
