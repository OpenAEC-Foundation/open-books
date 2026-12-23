"""Verbind de overlappende opnamen van de drie uitvouwplaten uit deel X."""
import cv2
import numpy as np
from wattjes_scans import OUT, inventory, atomic
from wattjes_vector import ink, trace

# Van rechter naar linker scan. Projecties afgeleid van corresponderende
# SIFT-kenmerken, met respectievelijk 2084, 1323 en 1729 overeenkomsten.
PLATES=[
    (173,171,[[.99086567,.02282966,851.501711],[-.026572634,.995934142,25.96397],
              [-.000002145352,-.000000883408,1]],(690,55,3160,1445),1960),
    (175,174,[[.994905979,.00643275,1594.86928],[-.007599668,.999339754,-.85985],
              [.0000015746,.00000013015,1]],(695,62,3880,1444),2215),
    (177,176,[[.993496209,-.054868682,1224.60387],[.053098707,.998195398,11.9505075],
              [-.000001779192,.00000039713,1]],(130,92,3490,1684),1990),
]


def connect(left,right,seam):
    # Kies door de overlapping een doorgaande naad met minimaal inktverlies.
    low=seam-120
    a,b=[img[:,low:seam+120].astype(np.float32) for img in (left,right)]
    cost=np.abs(a-b)+np.maximum(0,200-np.minimum(a,b))*1.8
    cost+=np.abs(np.arange(240)-120)*.04
    back=np.zeros(cost.shape,np.int8)
    for y in range(1,len(cost)):
        prev=np.pad(cost[y-1],1,constant_values=np.inf)
        opts=np.stack([prev[:-2]+3,prev[1:-1],prev[2:]+3])
        back[y]=np.argmin(opts,axis=0)-1
        cost[y]+=opts.min(axis=0)
    x=cost[-1].argmin()
    out=left.copy()
    for y in range(len(cost)-1,-1,-1):
        out[y,low+x:]=right[y,low+x:]
        x+=back[y,x]
    return out


if __name__=='__main__':
    scans=inventory()[10]
    for i,(l,r,H,(x,y,u,v),seam) in enumerate(PLATES,1):
        A,B=[cv2.imread(str(scans[n]),0) for n in (l,r)]
        H=np.array(H)
        shift=np.array([[1.,0,0],[0,1,0],[0,0,1]])
        if i==3:
            shift[0,2]=1250
            shift=shift@np.linalg.inv(H)
        def panel(img,M):
            return cv2.warpPerspective(img,M,(u,v),flags=cv2.INTER_CUBIC,borderValue=255)[y:,x:]
        together=connect(panel(A,shift),panel(B,shift@H),seam-x)
        svg=trace(ink(together),'Deel X · Plaat '+'I'*i,90 if i==2 else 0)
        atomic(OUT/f'platen/10-{i}.svg',svg)
        print(i,svg.count('<path'),flush=True)
