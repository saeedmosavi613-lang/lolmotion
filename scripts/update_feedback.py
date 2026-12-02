import json
from pathlib import Path

def update(path, category, decision):
    if decision not in ("approve","reject"): raise ValueError("invalid decision")
    if not category or category=="unknown": raise ValueError("category required")
    data={"category_weights":{},"approved":0,"rejected":0}
    if path.exists(): data.update(json.loads(path.read_text(encoding="utf-8")))
    weights=data.setdefault("category_weights",{})
    old=float(weights.get(category,1.0))
    weights[category]=round(max(.25,min(3.0,old+(.15 if decision=="approve" else -.15))),2)
    key="approved" if decision=="approve" else "rejected"
    data[key]=int(data.get(key,0))+1
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return data

if __name__=="__main__":
    import os
    event=json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    payload=event["client_payload"]
    result=update(Path("data/feedback.json"),payload["category"],payload["decision"])
    print(json.dumps({"category":payload["category"],"decision":payload["decision"],"weight":result["category_weights"][payload["category"]]},ensure_ascii=False))
