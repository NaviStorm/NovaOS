"""Read catalogue fact histories and compare two observed editions without inferring withdrawals."""
import argparse
import json
from site_data import datasets, projected_rows


def profiles(provider,module,arch,edition=None):
    return sorted((m for _,d in datasets() for m in d["modules"]
                  if m["provider"]==provider and m["module"]==module and m["architecture"]==arch and
                  (edition is None or m["edition"]==edition)),key=lambda m:(m["edition"],m.get("assembly","")))


def changes(before,after):
    a,b=iter(before),iter(after)
    first,second=next(a,None),next(b,None)
    while first is not None or second is not None:
        if second is None or (first and first[0]<second[0]):
            yield ["not-observed-in-second",first[0],first[1]]
            first=next(a,None)
        elif first is None or second[0]<first[0]:
            yield ["only-observed-in-second",second[0],second[1]]
            second=next(b,None)
        else:
            if first!=second:
                fields=[name for name,x,y in zip(("id","name","kind","declaration","facts"),first,second) if x!=y]
                yield ["changed",first[0],fields,first,second]
            first,second=next(a,None),next(b,None)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["list","history","diff"])
    p.add_argument("provider")
    p.add_argument("module")
    p.add_argument("architecture")
    p.add_argument("--edition")
    p.add_argument("--against")
    p.add_argument("--id")
    args=p.parse_args()
    def emit(obj):
        print(json.dumps(obj,ensure_ascii=False,separators=(",",":")))
    selected=profiles(args.provider,args.module,args.architecture,args.edition)
    if not selected:
        p.error("unknown profile")
    if args.action=="diff":
        old=profiles(args.provider,args.module,args.architecture,args.against)
        if not args.edition or not args.against or len(selected)!=1 or len(old)!=1:
            p.error("two unambiguous edition profiles required")
        for event in changes(projected_rows(old[0]),projected_rows(selected[0])):
            emit(event)
    else:
        if args.action=="history" and not args.id:
            p.error("--id required")
        for m in selected:
            for row in projected_rows(m):
                if not args.id or args.id==row[0]:
                    emit({"edition":m["edition"],"assembly":m.get("assembly"),"reference":m["reference"],"record":row})


if __name__=="__main__":
    main()
