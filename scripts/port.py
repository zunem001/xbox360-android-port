"""Guard the input boundary and capture a reproducible ShiftGlue codegen attempt."""
import argparse, hashlib, json, os, re, subprocess, sys, tomllib
from pathlib import Path


def snapshot(root):
    root=root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected an input directory")
    records={}
    for p in sorted(root.rglob("*")):
        if p.is_symlink() or not p.resolve().is_relative_to(root):
            raise ValueError(f"Refusing a link or external path: {p}")
        if p.is_dir():
            continue
        if not p.is_file():
            raise ValueError(f"Not an ordinary file: {p}")
        s=p.stat()
        with p.open('rb') as f:
            digest=hashlib.file_digest(f,'sha256').hexdigest()
        if (s.st_size,s.st_mtime_ns)!=(p.stat().st_size,p.stat().st_mtime_ns):
            raise ValueError(f"Input changed during capture: {p}")
        records[p.relative_to(root).as_posix()]=[s.st_size,s.st_mtime_ns,digest]
    if not records:
        raise ValueError("Empty input directory")
    return records


def write_json(path, data):
    with path.open('x',encoding='utf-8') as f:
        json.dump(data,f,indent=2,sort_keys=True)


def differences(a,b):
    return [k for k in sorted(a.keys() | b.keys()) if a.get(k)!=b.get(k)]


def manifest(name, image, dest, version):
    if not re.fullmatch('[a-z][a-z0-9_]{0,47}',name):
        raise ValueError("Use a short lowercase C++ identifier")
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',version):
        raise ValueError("Use the numeric SDK manifest version")
    image=image.resolve(strict=True)
    dest=dest.resolve()
    if not image.is_file() or image.suffix.lower()!='.xex' or dest.is_relative_to(image.parent):
        raise ValueError("Choose a supplied .xex and an output outside its directory")
    def rel(p):
        try:return Path(os.path.relpath(p,dest)).as_posix()
        except ValueError:return p.as_posix()
    q=lambda p: json.dumps(rel(p),ensure_ascii=False)
    doc=f'''[project]
name = "{name}"
sdk_version = "{version}"
game_root = {q(image.parent)}

[entrypoint]
file_path = {q(image)}
out_directory_path = "generated/default"
includes = []
'''
    tomllib.loads(doc)
    dest.mkdir(parents=True,exist_ok=False)
    output=dest/(name+'_manifest.toml')
    output.write_text(doc,encoding='utf-8')
    return output


def run(tool, config):
    tool=tool.resolve(strict=True)
    config=config.resolve(strict=True)
    root=config.parent
    m=tomllib.loads(config.read_text(encoding="utf-8"))
    entry=m['entrypoint']
    image=(root/entry['file_path']).resolve(strict=True)
    data=(root/m['project']['game_root']).resolve(strict=True)
    out=(root/entry['out_directory_path']).resolve()
    if (out.exists() or out==root or not out.is_relative_to(root) or
        root.is_relative_to(data) or not image.is_relative_to(data) or not image.is_file()):
        raise ValueError("Expected a fresh output below the manifest folder and a separate input tree")
    includes=[(root/p).resolve(strict=True) for p in entry.get('includes',[])]
    ev=root/'evidence'
    ev.mkdir(exist_ok=False)
    argv=[str(tool),'codegen',config.name]
    before=snapshot(data)
    write_json(ev/'before.json',before)
    build={'argv':argv,'cwd':str(root),'sha256':{}}
    for path in [tool,config,*includes]:
        with path.open('rb') as f:build['sha256'][str(path)]=hashlib.file_digest(f,'sha256').hexdigest()
    write_json(ev/'command.json',build)
    status=None
    try:
        with (ev/'output.log').open('xb') as log:
            status=subprocess.run(argv,cwd=root,stdout=log,stderr=subprocess.STDOUT).returncode
    finally:
        after=snapshot(data)
        delta=differences(before,after)
        write_json(ev/'after.json',after)
        write_json(ev/'result.json',dict(exit_code=status,changed=delta))
        print("Exit", status,"changed inputs",len(delta),"log",ev/'output.log')
        if delta:raise ValueError("Input changes detected. Stop and investigate.")
    return status


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='op',required=True)
    a=commands.add_parser('snapshot')
    a.add_argument('folder',type=Path);a.add_argument('output',type=Path)
    a=commands.add_parser('compare')
    a.add_argument('before',type=Path);a.add_argument('after',type=Path)
    a=commands.add_parser('manifest')
    a.add_argument('name');a.add_argument('image',type=Path);a.add_argument('destination',type=Path)
    a.add_argument('--sdk',required=True)
    a=commands.add_parser('codegen')
    a.add_argument('tool',type=Path);a.add_argument('config',type=Path)
    a.add_argument('--authorized-unprotected',action='store_true',required=True,
                   help='Confirm the local executable is an authorized unprotected build')
    opts=parser.parse_args()
    if opts.op=='snapshot':
        if opts.output.resolve().is_relative_to(opts.folder.resolve()):
            raise ValueError("Keep the inventory outside its input tree")
        files=snapshot(opts.folder);write_json(opts.output,files);print(len(files),"files")
    elif opts.op=='compare':
        delta=differences(*(json.loads(p.read_bytes()) for p in (opts.before,opts.after)))
        print(json.dumps({"changed":delta},indent=2))
        return int(bool(delta))
    elif opts.op=='manifest':print(manifest(opts.name,opts.image,opts.destination,opts.sdk))
    else:return run(opts.tool,opts.config)
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,KeyError) as e:sys.exit(str(e))
