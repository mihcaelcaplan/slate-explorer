"""Is the distance between two shows' moves from one layer to another worth anything beyond nearness in the two layers?
Per pair of layers and for two kinds of move (raw: second layer turned onto the first, less the first; against peers: where a show ends less where the 30 shows nearest at the
start end): how many of the ten nearest by move are near at the start or the end anyway; how alike they are against shows paired at random; whether alike moves go with
alike moves to a third layer; and whether the move helps to tell pairs by one maker (AUC, two layers alone and with the move). About 15 seconds."""
import json,numpy as np,itertools,collections
import os;D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','public','data','');J=lambda f:json.load(open(D+f));n=len(J('pool-shows.json')['shows']);LA=['hook','genre','engine','character_question','theme'];V={};has=np.ones(n,bool)
un=lambda X:X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-9)
for l in LA:
    V[l]=un(np.fromfile(D+f'map-{l}.bin',np.int8).reshape(n,-1).astype(np.float32)); has[J(f'map-{l}.json')['without']]=False
rows=np.flatnonzero(has); X={l:V[l][rows]-V[l][rows].mean(0) for l in LA}; m=len(rows); rng=np.random.default_rng(2)
cards=J('map-cards.json')['shows']; by=collections.defaultdict(list); at={r:k for k,r in enumerate(rows)}
for i,c in enumerate(cards):
    if c and i in at:
        for w in c.get('makers',[]): by[w].append(at[i])
mk=np.array(sorted({(min(a,b),max(a,b)) for v in by.values() if len(v)<=12 for a,b in itertools.combinations(v,2) if a!=b})); print(m,'shows',len(mk),'same-maker pairs')
def aligned(a,b):
    U,_,W=np.linalg.svd(X[a].T@X[b],full_matrices=False); Y=X[b]@(U@W).T; return un(Y)-un(X[a])
def resid(a,b,k=30):
    S=X_[a]@X_[a].T; np.fill_diagonal(S,-9); nb=np.argpartition(-S,k,1)[:,:k]; return X[b]-X[b][nb].mean(1)
X_={l:un(X[l]) for l in LA}
def auc(p,q): r=np.argsort(np.argsort(np.r_[p,q])); return (r[:len(p)].sum()-len(p)*(len(p)-1)/2)/len(p)/len(q)
P=rng.integers(0,m,(200000,2));P=P[P[:,0]!=P[:,1]]; cos=lambda M,p:np.einsum('ij,ij->i',M[p[:,0]],M[p[:,1]])
z=lambda x:(x-x.mean())/x.std()
def part(y,xs): # standardised effect of last x beyond others
    A=np.column_stack([*(z(x) for x in xs),np.ones(len(y))]); w=np.linalg.lstsq(A,z(y),rcond=None)[0]; return w[len(xs)-1]
for a,b,c in [('genre','theme','engine'),('hook','theme','engine'),('genre','engine','theme'),('engine','character_question','theme'),('hook','genre','theme'),('character_question','theme','engine')]:
    SA=X_[a]@X_[a].T;SB=X_[b]@X_[b].T
    rA=np.argsort(np.argsort(-SA,1),1);rB=np.argsort(np.argsort(-SB,1),1)
    for nm,f in (('raw',aligned),('against peers',resid)):
        M=un(f(a,b)); S=M@M.T; np.fill_diagonal(S,-9); T=np.argpartition(-S,10,1)[:,:10]; I=np.arange(m)[:,None]; ia=(rA[I,T]<=50).mean(); ib=(rB[I,T]<=50).mean(); neither=((rA[I,T]>200)&(rB[I,T]>200)).mean(); tight=np.take_along_axis(S,T,1).mean()
        # chance: pair the shows' second layer at random
        keep=X[b],X_[b]; q=rng.permutation(m); X[b],X_[b]=keep[0][q],keep[1][q]; N=un(f(a,b)); X[b],X_[b]=keep; Sn=N@N.T; np.fill_diagonal(Sn,-9); tn=np.sort(np.partition(-Sn,10,1)[:,:10],1).mean()*-1
        C=un(f(a,c)); y=cos(C,P); eff=part(y,[cos(X_[a],P),cos(X_[b],P),cos(M,P)])
        # makers: does the move help beyond the two layers?
        neg=P[:60000]; F=lambda p:np.c_[cos(X_[a],p),cos(X_[b],p),cos(M,p)]; Fp,Fn=F(mk),F(neg); mu,sd=Fn.mean(0),Fn.std(0); Fp,Fn=(Fp-mu)/sd,(Fn-mu)/sd
        def lda(ix):
            h=np.arange(len(Fp))%2==0; g=np.arange(len(Fn))%2==0; s=0
            for u,v in ((h,g),(~h,~g)): w=np.linalg.solve(np.cov(Fp[u][:,ix].T)+np.cov(Fn[v][:,ix].T)+1e-6*np.eye(len(ix)),Fp[u][:,ix].mean(0)-Fn[v][:,ix].mean(0)); s+=auc(Fp[~u][:,ix]@w,Fn[~v][:,ix]@w)/2
            return s
        print(f"{a}>{b} {nm:13s} 10 nearest: near at start {ia:.0%}, near at end {ib:.0%}, neither {neither:.0%}; cos {tight:.3f} chance {tn:.3f}; third layer effect {eff:+.3f}; makers AUC two layers {lda([0,1]):.3f} +move {lda([0,1,2]):.3f} move alone {auc(Fp[:,2],Fn[:,2]):.3f}")
