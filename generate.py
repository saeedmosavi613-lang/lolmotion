import argparse, json, logging, os
from lolmotion import LOLMOTION

def main():
    parser=argparse.ArgumentParser(description="LOLMOTION autonomous video factory")
    parser.add_argument("--dry-run",action="store_true",help="Render and quality-check without Telegram delivery")
    parser.add_argument("--count",type=int,default=int(os.getenv("DAILY_VIDEO_TARGET","2")))
    args=parser.parse_args()
    logging.basicConfig(level=os.getenv("LOG_LEVEL","INFO"),format="%(asctime)s %(levelname)s %(message)s")
    results=LOLMOTION().run(count=max(1,args.count),dry_run=args.dry_run)
    print(json.dumps(results,ensure_ascii=False,indent=2))
    if not results or all(x["status"]=="rejected" for x in results): raise SystemExit(1)

if __name__=="__main__": main()
