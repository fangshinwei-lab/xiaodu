import sys,os,shutil,datetime,pathlib
base=pathlib.Path.home()/"workspace/self_improvement/backups"; base.mkdir(parents=True,exist_ok=True)
files=["SOUL.md","IDENTITY.md","USER.md","TOOLS.md","HEARTBEAT.md","AGENTS.md","MEMORY.md"]
cmd=sys.argv[1] if len(sys.argv)>1 else "health-check"
if cmd=="snapshot":
    d=base/(datetime.datetime.now().strftime("%Y%m%d-%H%M%S-")+str(datetime.datetime.now().microsecond//1000)); d.mkdir(exist_ok=True)
    for f in files:
        src=pathlib.Path.home()/f
        if src.exists(): shutil.copy(src,d/f)
    g=pathlib.Path.home()/"workspace/custom-connectors/custom.gemini/bin/gemini_ask.py"
    if g.exists(): shutil.copy(g,d/"gemini_ask.py")
    cs=pathlib.Path.home()/"workspace/custom-skills"
    if cs.exists(): shutil.copytree(cs,d/"custom-skills",dirs_exist_ok=True)
    print("snapshot",d.name)
elif cmd=="list": print("\n".join(sorted(os.listdir(base))))
elif cmd=="rollback":
    if len(sys.argv)<3 or not (base/sys.argv[2]).exists(): print("error: backup not found",file=sys.stderr); sys.exit(1)
    pre=base/("pre-rollback-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-")+str(datetime.datetime.now().microsecond//1000)); pre.mkdir(exist_ok=True)
    for f in files:
        src=pathlib.Path.home()/f
        if src.exists(): shutil.copy(src,pre/f)
    d=base/sys.argv[2]
    for f in files:
        if (d/f).exists(): shutil.copy(d/f,pathlib.Path.home()/f)
    print("rolled back",sys.argv[2])
else:
    for f in files:
        p=pathlib.Path.home()/f; print(f,p.stat().st_size if p.exists() else "missing")
    print("health OK")
