"""Command-line entry point for the offline Registry Steward."""
import argparse,json
from pathlib import Path
from .steward import RegistrySteward
from .store import EvidenceStore

def main(argv=None) -> int:
    parser=argparse.ArgumentParser(prog="venice-oracle",description="Offline fixture-only Registry Steward")
    parser.add_argument("--data",default=str(Path(__file__).with_name("data")))
    parser.add_argument("--grant",default=None,help="local authority grant JSON; default denies")
    parser.add_argument("--db",default="oracle-steward.sqlite3")
    parser.add_argument("--principal",default="urn:venice:oracle:agent:registry-steward")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("registry-list")
    interview=sub.add_parser("interview"); interview.add_argument("resource_id")
    sub.add_parser("evidence-list")
    args=parser.parse_args(argv)
    grant=json.loads(Path(args.grant).read_text(encoding="utf-8")) if args.grant else None
    store=EvidenceStore(args.db)
    try:
        steward=RegistrySteward(args.data,store,grant,args.principal)
        if args.command=="registry-list": result=steward.list_resources()
        elif args.command=="interview": result=steward.interview(args.resource_id)
        else: result=store.list_evidence()
        print(json.dumps(result,indent=2,sort_keys=True)); return 0
    except (RuntimeError,OSError,ValueError,json.JSONDecodeError) as exc:
        print(json.dumps({"error":str(exc)},indent=2)); return 2
    finally: store.close()

if __name__=="__main__": raise SystemExit(main())
