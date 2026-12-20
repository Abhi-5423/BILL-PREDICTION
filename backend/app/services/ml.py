"""Small, auditable regression models using only the Python standard library."""
from math import cos, pi, sin, sqrt
from random import Random

def features(values):
    rows=[]; targets=[]
    for i in range(3,len(values)):
        month=(i%12)+1
        rows.append([values[i-1],values[i-2],sum(values[i-3:i])/3,sin(2*pi*month/12),cos(2*pi*month/12)])
        targets.append(values[i])
    return rows,targets

def linear_fit(x,y):
    means=[sum(row[j] for row in x)/len(x) for j in range(len(x[0]))]
    scales=[sqrt(sum((row[j]-means[j])**2 for row in x)/len(x)) or 1 for j in range(len(means))]
    z=[[(row[j]-means[j])/scales[j] for j in range(len(means))] for row in x]
    weights=[0.0]*len(means); intercept=sum(y)/len(y); rate=.025
    for _ in range(2500):
        errors=[intercept+sum(w*v for w,v in zip(weights,row))-target for row,target in zip(z,y)]
        intercept-=rate*sum(errors)/len(errors)
        for j in range(len(weights)): weights[j]-=rate*(sum(err*row[j] for err,row in zip(errors,z))/len(errors)+.0001*weights[j])
    return lambda row: intercept+sum(w*(v-m)/s for w,v,m,s in zip(weights,row,means,scales))

def build_tree(x,y,rng,depth=0,max_depth=4):
    value=sum(y)/len(y)
    if depth>=max_depth or len(y)<5: return (value,)
    dimensions=len(x[0]); candidates=rng.sample(range(dimensions),max(1,int(sqrt(dimensions))))
    best=None; parent=sum((v-value)**2 for v in y)
    for feature in candidates:
        ordered=sorted({row[feature] for row in x})
        thresholds=[(a+b)/2 for a,b in zip(ordered,ordered[1:])]
        for threshold in thresholds:
            left=[i for i,row in enumerate(x) if row[feature]<=threshold]; right=[i for i,row in enumerate(x) if row[feature]>threshold]
            if len(left)<2 or len(right)<2: continue
            score=sum((y[i]-sum(y[j] for j in left)/len(left))**2 for i in left)+sum((y[i]-sum(y[j] for j in right)/len(right))**2 for i in right)
            if best is None or score<best[0]: best=(score,feature,threshold,left,right)
    if best is None or best[0]>=parent: return (value,)
    _,feature,threshold,left,right=best
    return (feature,threshold,build_tree([x[i] for i in left],[y[i] for i in left],rng,depth+1,max_depth),build_tree([x[i] for i in right],[y[i] for i in right],rng,depth+1,max_depth))

def tree_predict(tree,row):
    while len(tree)>1: tree=tree[2] if row[tree[0]]<=tree[1] else tree[3]
    return tree[0]

def model_predictions(x_train,y_train,x_test):
    linear=linear_fit(x_train,y_train); rng=Random(42); forest=[]
    for _ in range(48):
        indexes=[rng.randrange(len(y_train)) for _ in y_train]
        forest.append(build_tree([x_train[i] for i in indexes],[y_train[i] for i in indexes],rng))
    rf=lambda row:sum(tree_predict(tree,row) for tree in forest)/len(forest)
    return {"linear_regression":[linear(row) for row in x_test],"random_forest":[rf(row) for row in x_test]}, {"linear_regression":linear,"random_forest":rf}

def evaluate_models(values):
    if len(values)<12: raise ValueError("Import or enter at least 12 monthly readings before training the models.")
    x,y=features(values); split=max(1,int(len(y)*.8)); split=min(split,len(y)-1)
    x_train,x_test=x[:split],x[split:]; y_train,y_test=y[:split],y[split:]
    predictions,models=model_predictions(x_train,y_train,x_test)
    next_month=(len(values)%12)+1
    next_features=[values[-1],values[-2],sum(values[-3:])/3,sin(2*pi*next_month/12),cos(2*pi*next_month/12)]
    result=[]
    for name,preds in predictions.items():
        errors=[p-actual for p,actual in zip(preds,y_test)]; mae=sum(abs(e) for e in errors)/len(errors); rmse=sqrt(sum(e*e for e in errors)/len(errors)); avg=sum(y_test)/len(y_test); total=sum((v-avg)**2 for v in y_test)
        result.append({"model_name":name,"sample_count":len(values),"train_count":len(y_train),"test_count":len(y_test),"mae":round(mae,2),"rmse":round(rmse,2),"r2":round(1-sum(e*e for e in errors)/total,4) if total else 0,"next_units":round(max(0,models[name](next_features)),2)})
    return result
