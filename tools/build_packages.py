#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_packages.py —— 贡献侧清单 → vpm 源索引 Packages（纯标准库）

设计要点（与 README 第 0 节 / CONTRIBUTING.md 一致）：
  1. 只输出 Debian 风格纯文本 stanza，空行分隔；不写 index.json。
  2. 只输出 x-vpm-mapping 里映射非 null 的字段；files[] 属于 .vpm 包内 control
     的 File: 行，不进源索引；source_commit / status / asset.tag / asset.url 也不进。
  3. status=TEMPLATE 的清单跳过（占位哈希，标注 UNVERIFIED），不写进索引。
  4. 排序：Package 升序 → Version 降序 → Filename 升序。
     版本降序为字符串字典序近似；精确 dpkg 语义由主仓 vp_vercmp 在合并时负责，
     本脚本只负责生成确定性的文本顺序（同一批清单两次生成逐字节一致）。
  5. 防清空：若现有 Packages 已含 stanza 而本次结果为 0 条，直接报错退出
     （防止 CI 配错把源清空，学 ghr-pypi 的 refuse-empty-index）。
     仅「首次初始化」允许 0 条 —— 生成一个只有注释头的空索引并打 WARN。
  6. 拒绝假值：active 清单里出现占位 / 全同字符哈希 / size<=0 一律报错，
     绝不写出来冒充已验证。

用法：
  python3 tools/build_packages.py --check
  python3 tools/build_packages.py --out Packages
  python3 tools/build_packages.py --packages-dir /tmp/fixture --check

退出码：0 = 成功；1 = 校验失败；2 = 用法/环境错误。
"""

import argparse
import json
import os
import re
import sys
from functools import cmp_to_key

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA = os.path.join(ROOT, "schema", "package.schema.json")

HEADER = (
    "# VimtuOS-Software 源索引\n"
    "# 本文件由 tools/build_packages.py 从 packages/**/package.json 生成；人工与 Agent 禁改。\n"
    "# 格式：Debian 风格纯文本 stanza，空行分隔；客户端拼 <url>/Packages 拉取。\n"
    "# 包体不在此文件中，按 Filename 拼 <url>/<Filename> 下载， integrity 靠 SHA256。\n"
)

# stanza 里的字段输出顺序（确定性要求：固定顺序，不依赖 dict 插入顺序）
FIELD_ORDER = [
    "Package", "Version", "Architecture", "Type", "Section",
    "Summary", "Description", "Source",
    "Depends", "Conflicts", "Provides", "Replaces",
    "Manifest-Display", "Manifest-Exec", "Manifest-Icon",
    "Filename", "Size", "SHA256",
]
REQUIRED_STANZA = ("Package", "Version", "Architecture", "Filename", "Size", "SHA256")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def is_placeholder(v):
    return isinstance(v, str) and v.startswith("<") and v.endswith(">")


def suspicious_hash(s):
    return not HEX64.match(s or "") or len(set(s)) == 1


def load_schema():
    with open(SCHEMA, "r", encoding="utf-8") as f:
        return json.load(f)


def scalar(d, dotted):
    cur = d
    for part in dotted.split("."):
        if not isinstance(cur, dict):
            return ""
        cur = cur.get(part)
    return cur


def to_stanza(d, mapping):
    """package.json → dict(stanza field -> text)。只取 mapping 里非 null 的字段。"""
    out = {}
    for src, dst in mapping.items():
        if src.startswith("_") or dst is None or dst not in FIELD_ORDER:
            continue
        v = scalar(d, src)
        if isinstance(v, list):
            v = ", ".join(str(x) for x in v)
        elif isinstance(v, bool):
            v = ""
        elif v is None:
            v = ""
        else:
            v = str(v)
        # 单行：折叠换行，避免破坏 stanza
        v = " ".join(v.split())
        if v == "" and dst not in REQUIRED_STANZA:
            continue
        out[dst] = v
    return out


def cmp_stanza(a, b):
    if a["Package"] != b["Package"]:
        return -1 if a["Package"] < b["Package"] else 1
    if a["Version"] != b["Version"]:
        return -1 if a["Version"] > b["Version"] else 1  # Version 降序（字符串近似）
    if a["Filename"] != b["Filename"]:
        return -1 if a["Filename"] < b["Filename"] else 1
    return 0


def render(records):
    chunks = [HEADER]
    for r in records:
        lines = []
        for k in FIELD_ORDER:
            if k in r:
                lines.append("%s: %s" % (k, r[k]))
        chunks.append("\n".join(lines) + "\n")
    # 结尾：有 stanza 时以单个空行收口，保证空行分隔且文件以 \n 结束
    text = "\n".join(chunks)
    return text if text.endswith("\n") else text + "\n"


def existing_has_stanza(path):
    if not os.path.isfile(path):
        return False
    try:
        with open(path, "r", encoding="utf-8") as f:
            return any(line.startswith("Package:") for line in f)
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(description="由贡献侧清单生成 Packages 源索引")
    ap.add_argument("--out", default=os.path.join(ROOT, "Packages"), help="输出路径")
    ap.add_argument("--check", action="store_true", help="只计算并打印摘要，不写文件")
    ap.add_argument("--packages-dir", default=os.path.join(ROOT, "packages"),
                    help="清单根目录（CI 负向对照可注入临时夹具）")
    args = ap.parse_args()

    try:
        schema = load_schema()
        mapping = schema["x-vpm-mapping"]
    except Exception as e:
        print("读 schema / x-vpm-mapping 失败：%s" % e, file=sys.stderr)
        return 2

    if not os.path.isdir(args.packages_dir):
        print("FAIL  清单目录不存在：%s" % args.packages_dir)
        return 1

    paths = []
    for base, _dirs, names in os.walk(args.packages_dir):
        for n in sorted(names):
            if n == "package.json":
                paths.append(os.path.join(base, n))
    paths.sort()

    records = []
    skipped = []
    n_active = 0
    rc = 0
    for p in paths:
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
        except Exception as e:
            print("FAIL  %s：JSON 解析失败 %s" % (rel, e))
            rc = 1
            continue
        status = d.get("status")
        if status != "active":
            skipped.append(rel)
            continue
        n_active += 1
        a = d.get("asset") or {}
        # active 硬校验：绝不写出假值
        bad = []
        if is_placeholder(a.get("sha256", "")) or suspicious_hash(a.get("sha256", "")):
            bad.append("asset.sha256 不是实测值")
        if not isinstance(a.get("size"), int) or a.get("size", 0) <= 0:
            bad.append("asset.size 不是实测正整数")
        if is_placeholder(a.get("tag", "")):
            bad.append("asset.tag 是占位")
        if is_placeholder(a.get("url", "")) or "latest" in str(a.get("url", "")).lower():
            bad.append("asset.url 不是不可变直链")
        name, ver, arch = d.get("name"), d.get("version"), d.get("arch")
        if a.get("filename") != "%s_%s_%s.vpm" % (name, ver, arch):
            bad.append("asset.filename 与 name_version_arch.vpm 不一致")
        if bad:
            for b in bad:
                print("FAIL  %s：%s" % (rel, b))
            rc = 1
            continue
        st = to_stanza(d, mapping)
        miss = [k for k in REQUIRED_STANZA if k not in st or st[k] == ""]
        if miss:
            print("FAIL  %s：stanza 缺必填字段 %s" % (rel, miss))
            rc = 1
            continue
        records.append(st)

    if rc:
        print("SUMMARY  records=%d  status=FAIL（有清单不合规，未生成索引）" % len(records))
        return 1

    # 确定性去重：同一 (Package, Version, Architecture, Filename) 只留一条
    seen = {}
    for r in records:
        k = (r["Package"], r["Version"], r["Architecture"], r["Filename"])
        if k in seen:
            print("FAIL  重复索引键 %r（%s）" % (k, r["Filename"]))
            rc = 1
        seen[k] = True
    if rc:
        return 1

    records.sort(key=cmp_to_key(cmp_stanza))

    # 防清空
    if existing_has_stanza(args.out) and len(records) == 0:
        print("FAIL  拒绝生成空索引：现有 %s 已含 stanza，本次结果为 0 条。" % args.out)
        print("       这通常是 CI 配错或清单路径写错； refusing-empty-index（学 ghr-pypi）。")
        return 1

    text = render(records)
    print("SUMMARY  scanned=%d  active_seen=%d  skipped=%d  records=%d  bytes=%d  mode=%s"
          % (len(paths), n_active, len(skipped), len(records), len(text.encode("utf-8")),
             "check" if args.check else "write"))
    for s in skipped:
        print("SKIP   %s（status != active，占位标注 UNVERIFIED，不进索引）" % s)
    if len(records) == 0:
        print("WARN   首次初始化：生成只含注释头的空 Packages；这是正常状态，不是错误。")

    if args.check:
        return 0

    # 写入：先写临时文件再替换，避免半截文件
    tmp = args.out + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        os.replace(tmp, args.out)
    except Exception as e:
        print("FAIL  写 %s 失败：%s" % (args.out, e))
        return 1
    print("WROTE  %s" % args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
