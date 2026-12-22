import numpy as np
from collections import defaultdict

def groups(pos,faces,keep):
    keys=[tuple(np.round(v,3)) for v in pos]
    adj=defaultdict(set)
    for t in faces:
        ids=[keys[i] for i in t if keep[i]]
        for k in ids: adj[k].update(ids)
    visited=set(); labels={}
    for k in adj:
        if k in visited:continue
        todo=[k]
        while todo:
            x=todo.pop()
            if x in visited:continue
            visited.add(x);labels[x]=k;todo.extend(adj[x]-visited)
    result=defaultdict(list)
    for i,k in enumerate(keys):
        if keep[i] and k in labels:result[labels[k]].append(i)
    return list(result.values())
