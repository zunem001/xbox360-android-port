"""Guard the input boundary and capture a reproducible ShiftGlue codegen attempt."""
import argparse, hashlib, json, os, re, subprocess, sys, tomllib
from pathlib import Path
from dispatch import ranges


def is_link(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0)
                                  & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


def walk(root):
    # pathlib.rglob may silently skip a directory on a permissions error.
    for p in sorted(root.iterdir()):
        if is_link(p):
            raise ValueError(f"Refusing a link or reparse point: {p}")
        if p.is_dir():
            yield from walk(p)
        else:
            yield p


def snapshot(root):
    if is_link(root):
        raise ValueError("Choose the original input directory")
    root=root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected an input directory")
    records={}
    for p in walk(root):
        if not p.resolve().is_relative_to(root):
            raise ValueError(f"Refusing a link or external path: {p}")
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


def review(config):
    """Accept only the single-image dialect this wrapper can inventory."""
    root = config.parent
    m = tomllib.loads(config.read_text(encoding="utf-8-sig"))
    project, entry = m["project"], m["entrypoint"]
    if (set(m) != {"project", "entrypoint"} or
            set(project) != {"name", "sdk_version", "game_root"} or
            set(entry) - {"file_path", "out_directory_path", "includes"}):
        raise ValueError("Expected the minimal single-image manifest")
    if not re.fullmatch("[a-z][a-z0-9_]{0,47}", project["name"]):
        raise ValueError("Invalid project name")
    if not re.fullmatch(r"\d+\.\d+\.\d+", project["sdk_version"]):
        raise ValueError("Invalid SDK version")
    image = (root / entry["file_path"]).resolve(strict=True)
    data = (root / project["game_root"]).resolve(strict=True)
    rel = Path(entry["out_directory_path"])
    out = root / rel
    if (not rel.parts or rel.anchor or ".." in rel.parts or rel.parts[0].lower() == "evidence"
            or any(p.is_symlink() or (p.exists() and is_link(p))
                   for p in [out, *out.parents] if p.is_relative_to(root))
            or out.exists() or not out.resolve().is_relative_to(root)
            or root.is_relative_to(data) or data.is_relative_to(root)
            or not image.is_relative_to(data) or not image.is_file()
            or image.suffix.lower() != ".xex"):
        raise ValueError("Use a fresh relative output and a separate .xex input tree")
    inc = entry.get("includes", [])
    if not isinstance(inc, list):
        raise ValueError("Use a list of function table paths")
    includes = [(root / p).resolve(strict=True) for p in inc]
    if len(set(includes)) != len(includes):
        raise ValueError("Duplicate include")
    for p in includes:
        if not p.is_file() or p.suffix.lower() != ".toml" or p.is_relative_to(data):
            raise ValueError("Keep TOML function tables outside the input directory")
    ranges(includes)
    return data, includes


def run(tool, config):
    tool=tool.resolve(strict=True)
    config=config.resolve(strict=True)
    root=config.parent
    data, includes = review(config)
    if not tool.is_file() or tool.is_relative_to(data):
        raise ValueError("Select a trusted host tool outside the input tree")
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
        try:
            after=snapshot(data)
        except (ValueError, OSError) as exc:
            write_json(ev/'result.json',dict(exit_code=status,changed=None,integrity_error=str(exc)))
            raise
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
    a=commands.add_parser('review',help='validate a fresh single-image manifest without launching a tool')
    a.add_argument('config',type=Path)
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
    elif opts.op=='review':
        data, includes = review(opts.config.resolve(strict=True))
        print(json.dumps({"game_root":str(data),"includes":list(map(str, includes))},indent=2))
    else:return run(opts.tool,opts.config)
    return 0


if __name__=='__main__':
    try:sys.exit(main())
    except (OSError,ValueError,KeyError,TypeError) as e:sys.exit(str(e))
