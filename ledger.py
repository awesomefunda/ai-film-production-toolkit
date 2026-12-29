"""Provider-neutral, conservative generation-cost ledger. No remote actions."""
from pathlib import Path
from datetime import datetime, timezone
import json
import film


def load(path):
    p = Path(path)
    return film.read_json(p) if p.exists() else {"approved": False, "attempts": []}


def save(path, state):
    p = Path(path)
    p.parent.mkdir(parents=True,exist_ok=True)
    # Atomic JSON replacement; single writer only.
    tmp = p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(state,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    tmp.replace(p)


def spent(state):
    return sum(a["cost"] for a in state["attempts"])


def selected(state, key):
    return any(a["take"]==key and a["status"] in ("accepted","provisional") for a in state["attempts"])


def reserve(config,state,take,cost):
    if not state["approved"]:raise ValueError("Approve the script before reserving any generation.")
    film.shot(config,take)
    film.number(cost,"actual quoted cost")
    pending=sum(film.estimate(config,s) for s in config["takes"]
                if s["id"]!=take and not selected(state,s["id"]))
    b=config.get("budget")
    if b and spent(state)+cost+pending>b["limit"]:
        raise ValueError("Reservation would consume the first-pass budget for remaining takes.")
    n=sum(a["take"]==take for a in state["attempts"])+1
    a={"id":f"{take}_v{n:02}","take":take,"cost":cost,"status":"reserved",
       "time":datetime.now(timezone.utc).isoformat()}
    state["attempts"].append(a)
    return a


def review(state,attempt,status,notes,file=None):
    a=next((a for a in state["attempts"] if a["id"]==attempt),None)
    if not a or a["status"]!="reserved":raise ValueError("Attempt not found or already resolved.")
    if status not in ("accepted","rejected","provisional"):raise ValueError("Invalid review status.")
    if not notes.strip():raise ValueError("Provide actual review notes.")
    if status in ("accepted","provisional") and (not file or not Path(file).is_file()):
        raise ValueError("Review the downloaded media before selecting a take.")
    a.update(status=status,notes=notes)
    if file:a["file"]=str(file)
    return a


def dispatch(args):
    config=film.manifest(args.manifest)
    state=load(args.ledger)
    if args.action=="status":
        print(json.dumps({"approved":state["approved"],"committed":spent(state),"budget":config.get("budget"),"attempts":state["attempts"]},indent=2))
        return
    if args.action=="approve": state["approved"]=True
    elif args.action=="reserve": print(json.dumps(reserve(config,state,args.take,args.cost),indent=2))
    elif args.action=="review": print(json.dumps(review(state,args.attempt,args.status,args.notes,args.file),indent=2))
    save(args.ledger,state)


def parser(sub):
    p=sub.add_parser("ledger",help="Local budget reservation and review ledger")
    p.add_argument("manifest");p.add_argument("--ledger",required=True)
    a=p.add_subparsers(dest="action",required=True)
    a.add_parser("status");a.add_parser("approve")
    q=a.add_parser("reserve");q.add_argument("take");q.add_argument("--cost",type=float,required=True)
    q=a.add_parser("review");q.add_argument("attempt");q.add_argument("--status",choices=["accepted","provisional","rejected"],required=True);q.add_argument("--notes",required=True);q.add_argument("--file")
