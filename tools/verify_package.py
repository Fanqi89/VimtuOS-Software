#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_package.py —— 贡献侧清单校验（无第三方依赖）

真源：schema/package.schema.json。本脚本直接读取该文件的 pattern / required /
enum / const / x-* 规则，不在代码里另写一套正则，防止两套规则漂移。

用法：
  python3 tools/verify_package.py --all
  python3 tools/verify_package.py --file packages/g/greet-app/1.2.0/package.json
  python3 tools/verify_package.py --all --strict-active   # 要求至少存在一条 active 清单

退出码：0 = 全部通过；1 = 有错误；2 = 用法/环境错误。
--file 模式不检查目录散列与重名（那两项只在 --all 时有意义）。
"""

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA = os.path.join(ROOT, "schema", "package.schema.json")
PKG_DIR = os.path.join(ROOT, "packages")

HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def die(msg):
    print("FAIL  " + msg)
    return 1


def load_schema():
    with open(SCHEMA, "r", encoding="utf-8") as f:
        return json.load(f)


def patterns_of(props):
    return {k: re.compile(v["pattern"]) for k, v in props.items() if "pattern" in v}


def is_placeholder(s):
    return isinstance(s, str) and s.startswith("<") and s.endswith(">")


def suspicious_hash(s):
    """active 清单里，全 0 / 全 f / 全同字符一律视为伪造或占位。"""
    if not HEX64.match(s or ""):
        return True
    return len(set(s)) == 1


def safe_path(p):
    if not p or p.startswith("/") or " " in p or "\t" in p:
        return False, "路径含前导 / 或空白"
    if ".." in p.split("/"):
        return False, "路径含 .. 段"
    if len(p.encode("utf-8")) >= 128:
        return False, "整条路径 >= 128 字节"
    for seg in p.split("/"):
        if not seg or not re.match(r"^[A-Za-z0-9]", seg):
            return False, "段名非法：%r" % seg
        if len(seg.encode("utf-8")) > 31:
            return False, "单段 >31 字节：%r" % seg
    return True, ""


def check_one(path, schema, check_layout, unverified_sink):
    errors = []
    props = schema["properties"]
    pat = patterns_of(props)
    apat = patterns_of(props["asset"]["properties"])
    fprops = schema["definitions"]["fileEntry"]["properties"]
    fpat = patterns_of(fprops)

    if not os.path.isfile(path):
        return ["文件不存在：%s" % path]
    try:
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
    except Exception as e:
        return ["JSON 解析失败：%s：%s" % (path, e)]
    if not isinstance(d, dict):
        return ["顶层必须是对象：%s" % path]

    # 字段集合：只放行 schema 定义的键与 _ 开头的注释键
    allowed = set(props.keys())
    for k in d:
        if k not in allowed and not k.startswith("_"):
            errors.append("未知字段 %r（schema additionalProperties=false）" % k)
    for k in schema["required"]:
        if k not in d:
            errors.append("缺必填字段 %r" % k)

    # 标量字段正则
    for k in ("name", "version", "arch", "status", "source_commit"):
        if k in d:
            v = d[k]
            if k == "status":
                if v not in props["status"]["enum"]:
                    errors.append("status 必须是 %s，实际 %r" % (props["status"]["enum"], v))
            elif not isinstance(v, str) or not pat[k].match(v):
                errors.append("%s 不合正则：%r" % (k, v))
    if "type" in d and d["type"] != props["type"]["const"]:
        errors.append("type 必须是 %r，实际 %r" % (props["type"]["const"], d["type"]))

    for k in ("depends", "conflicts", "provides", "replaces"):
        if k in d and (not isinstance(d[k], list) or len(d[k]) > 32):
            errors.append("%s 必须是数组且 ≤32 条" % k)
    for k, cap in (("section", 32), ("summary", 80), ("description", 256), ("source", 128)):
        if k in d and (not isinstance(d[k], str) or len(d[k]) > cap):
            errors.append("%s 超长（>%d）或非字符串" % (k, cap))

    # manifest
    man = d.get("manifest") or {}
    if not isinstance(man, dict):
        errors.append("manifest 必须是对象")
    else:
        for k in schema["properties"]["manifest"]["required"]:
            if k not in man:
                errors.append("manifest 缺 %r" % k)
        for k in ("display", "exec", "icon"):
            if k in man and not isinstance(man[k], str):
                errors.append("manifest.%s 必须是字符串" % k)

    # files[]：路径安全 + mode
    files = d.get("files")
    if not isinstance(files, list):
        errors.append("files 必须是数组")
    else:
        seen = set()
        for i, ent in enumerate(files):
            if not isinstance(ent, dict):
                errors.append("files[%d] 必须是对象" % i)
                continue
            for k in ent:
                if k not in fprops and not k.startswith("_"):
                    errors.append("files[%d] 未知字段 %r" % (i, k))
            p = ent.get("path", "")
            if not isinstance(p, str) or not fpat["path"].match(p):
                errors.append("files[%d].path 不合正则：%r" % (i, p))
            else:
                ok, why = safe_path(p)
                if not ok:
                    errors.append("files[%d].path %s" % (i, why))
            if p in seen:
                errors.append("files[] 路径重复：%r" % p)
            seen.add(p)
            m = ent.get("mode")
            if not isinstance(m, str) or not fpat["mode"].match(m):
                errors.append("files[%d].mode 必须是 4 位八进制字符串" % i)
            if "sha256" in ent and not is_placeholder(ent["sha256"]) and not HEX64.match(ent["sha256"]):
                errors.append("files[%d].sha256 必须是 64 位小写 hex 或占位" % i)

    # asset
    a = d.get("asset") or {}
    if not isinstance(a, dict):
        errors.append("asset 必须是对象")
    else:
        for k in schema["properties"]["asset"]["required"]:
            if k not in a:
                errors.append("asset 缺 %r" % k)
        for k in ("tag", "filename", "sha256", "url"):
            if k in a and (not isinstance(a[k], str) or not apat[k].match(a[k])):
                errors.append("asset.%s 不合正则：%r" % (k, a[k]))
        if "size" in a and (not isinstance(a["size"], int) or isinstance(a["size"], bool) or a["size"] < 0):
            errors.append("asset.size 必须是非负整数")
        # 文件名与 name/version/arch 逐字一致
        if all(k in d for k in ("name", "version", "arch")) and "filename" in a:
            want = "%s_%s_%s.vpm" % (d["name"], d["version"], d["arch"])
            if a["filename"] != want:
                errors.append("asset.filename 必须逐字等于 %r，实际 %r" % (want, a["filename"]))
        url = a.get("url", "")
        if "latest" in url.lower():
            errors.append("asset.url 含 latest，必须钉具体 tag")
        if "/main/" in url or url.rstrip("/").endswith("/main"):
            errors.append("asset.url 指向 main 分支，必须钉不可变 tag")
        if not url.startswith("https://"):
            errors.append("asset.url 必须是 https 不可变直链")

    # status 相关的实测要求
    status = d.get("status")
    if status == "active":
        if is_placeholder(a.get("sha256", "")) or suspicious_hash(a.get("sha256", "")):
            errors.append("active 清单的 asset.sha256 必须是实测 64 位 hex（占位/全同字符一律拒绝）")
        if not a.get("size", 0) or a.get("size", 0) <= 0:
            errors.append("active 清单的 asset.size 必须是实测正整数字节数")
        if is_placeholder(a.get("tag", "")):
            errors.append("active 清单的 asset.tag 必须是具体 Release tag")
        if is_placeholder(d.get("source_commit", "")) or not HEX40.match(d.get("source_commit", "")):
            errors.append("active 清单的 source_commit 必须是 40 位 commit sha")
        if any(is_placeholder(x) for x in (a.get("url", ""),)):
            errors.append("active 清单的 asset.url 不得含占位")
    else:
        unverified_sink.append(
            "%s：status=%s，占位字段标注 UNVERIFIED（不进 Packages）"
            % (os.path.relpath(path, ROOT), status)
        )

    # 目录散列（仅 --all）
    if check_layout:
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        m = re.match(r"^packages/([a-z0-9])/([^/]+)/([^/]+)/package\.json$", rel)
        if not m:
            errors.append("清单路径不合 packages/<首字母>/<包名>/<版本>/package.json：%s" % rel)
        else:
            c, nm, ver = m.group(1), m.group(2), m.group(3)
            name = d.get("name", "")
            if not name or c != name[0].lower():
                errors.append("首字母目录 %r 与包名 %r 不一致" % (c, name))
            if nm != name:
                errors.append("目录包名 %r 与 name %r 不一致" % (nm, name))
            if "version" in d and ver != d["version"]:
                errors.append("目录版本 %r 与 version %r 不一致" % (ver, d["version"]))

    return errors


def main():
    ap = argparse.ArgumentParser(description="校验 VimtuOS-Software 贡献侧清单")
    ap.add_argument("--all", action="store_true", help="扫描 packages/ 下全部清单")
    ap.add_argument("--file", metavar="PATH", help="只校验单个文件（跳过目录散列与重名）")
    ap.add_argument("--strict-active", action="store_true", help="要求至少存在一条 active 清单")
    args = ap.parse_args()
    if not args.all and not args.file:
        print("用法：--all 或 --file PATH", file=sys.stderr)
        return 2
    try:
        schema = load_schema()
    except Exception as e:
        print("读 schema 失败：%s" % e, file=sys.stderr)
        return 2

    if args.file:
        paths = [args.file if os.path.isabs(args.file) else os.path.join(ROOT, args.file)]
        check_layout = False
    else:
        paths = []
        for base, _dirs, names in os.walk(PKG_DIR):
            for n in sorted(names):
                if n == "package.json":
                    paths.append(os.path.join(base, n))
        paths.sort()
        check_layout = True

    if not paths:
        print("FAIL  没有找到任何 package.json")
        return 1

    rc = 0
    unverified = []
    keys = {}
    for p in paths:
        errs = check_one(p, schema, check_layout, unverified)
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        if errs:
            rc = 1
            for e in errs:
                print("FAIL  %s：%s" % (rel, e))
        else:
            print("OK    %s" % rel)
        if args.all:
            try:
                with open(p, "r", encoding="utf-8") as f:
                    d = json.load(f)
                k = (d.get("name"), d.get("version"), d.get("arch"))
                if k in keys:
                    rc = 1
                    print("FAIL  重名：%r 同时出现在 %s 与 %s" % (k, keys[k], rel))
                else:
                    keys[k] = rel
            except Exception:
                pass

    if args.strict_active:
        actives = 0
        for p in paths:
            try:
                with open(p, "r", encoding="utf-8") as f:
                    if json.load(f).get("status") == "active":
                        actives += 1
            except Exception:
                pass
        if actives == 0:
            print("FAIL  --strict-active：没有任何 active 清单")
            rc = 1

    for u in unverified:
        print("UNVERIFIED  " + u)
    print("SUMMARY  files=%d  status=%s" % (len(paths), "FAIL" if rc else "OK"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
