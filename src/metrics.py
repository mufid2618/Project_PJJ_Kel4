import numpy as np

def from_confusion(cm, requested):
    a=np.asarray(cm,dtype=int)
    if a.shape!=(2,2) or np.any(a<0): raise ValueError('Confusion matrix must be 2x2')
    n=int(a.sum())
    if not n or n>requested: raise ValueError('Invalid sample count')
    p=np.divide(a.diagonal(),a.sum(0),out=np.zeros(2),where=a.sum(0)!=0)
    r=np.divide(a.diagonal(),a.sum(1),out=np.zeros(2),where=a.sum(1)!=0)
    f=np.divide(2*p*r,p+r,out=np.zeros(2),where=(p+r)!=0)
    acc=float(a.trace()/n); pe=float(a.sum(0)@a.sum(1)/n**2)
    return dict(n_requested=requested,n_valid=n,confusion_matrix=a.tolist(),overall_accuracy=acc,kappa=(acc-pe)/(1-pe) if pe<1 else None,macro_f1=float(f.mean()),mangrove_precision=float(p[1]),mangrove_recall=float(r[1]),mangrove_f1=float(f[1]))
