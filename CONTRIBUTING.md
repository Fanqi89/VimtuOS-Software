# CONTRIBUTING.md · 给 VimtuOS 软件库投稿

本文件是**投稿操作手册**。字段的权威定义见 [`schema/package.schema.json`](schema/package.schema.json)，
角色与硬约束见 [`README.md` 第 0 节 AGENT CONTRACT](README.md)。三者冲突时以 README 第 0 节为准。

---

## 1. 先记住**三个容器**，别放错容器

> ⚠️ 「三层 / 三层结构」在本仓库是**多义词**，读文档前先分清指的是哪一个：
> - **三种格式角色** —— `.vap64` 软件本体（≈ ELF 可执行程序）、`vpm` 包管理器（≈ dpkg/apt）、
>   `.vpm` 分发包（≈ .deb），见 `README.md` 第 **0.2.1** 节「三层关系」。
> - **三个存放容器**（本节）—— 讲的是「文件放在哪里」，与上面三种格式不是一回事；
>   同一套说明也在 `README.md` 第 **2** 节「三个容器（不可混淆）」。

| 东西 | 放哪 |
|---|---|
| 贡献侧清单 `package.json`（文本） | 本仓库 `packages/<首字母>/<包名>/<版本>/`，进 `main` |
| 源索引 `Packages`（文本） | **不由人写**，`publish-index.yml` 生成后 commit 回 `main` |
| `.vpm` 包体（二进制） | GitHub **Release 附件**，不进 git、不进 tag |

`tag` 只是给某次 commit 起的名字，不装任何文件。**一个 Release 只装一个软件的 `.vpm`**，
tag 按「软件名-版本」命名（如 `oneko-1.0.0`、`greet-app-1.2.0`），不写裸版本号（如 `v1.0.0`）；
规则见 `README.md` 第 **5** 节「tag 策略」。

---

## 2. 最短正确路径（七步）

### Step 1 · 准备软件本体
用主仓 `Fanqi89/VimtuOS` 的 SDK 编译你的程序（ELF 或 `.vap64` 均可）。
`.vap64` 是**软件本体**，不是货架单元；它要被装进 `.vpm` 的 `files[]`（见 README 0.2.1）。

### Step 2 · 写打包输入 `spec.json`
在同版本目录放一份 `spec.json`，顶层**必须**是 `{"packages": [ ... ]}`
（这是主仓 `tools/vpm_build.py --spec` 的真实要求，不是单包对象）。

字段与 `package.json` 一一对应；`files[]` 的取数优先级是
`content`（内联文本）> `src`（宿主路径）> `--stage-dir` 探测。

仓库里 `packages/g/greet-app/1.2.0/spec.json` 是一份**最小可跑模板**：
只含一个 `content` 数据文件，不需要任何外部二进制，能直接打出真 `.vpm`。
要装真正的 `.vap64` 程序，把 `files[]` 换成 `src` 指向你编译好的产物，
并让 `manifest.exec` 指向包内路径（示例见 README 0.2.1）。

### Step 3 · 本地打包，拿到**实测** size 与 sha256
```bash
# 在主仓根目录执行
py -3 tools/vpm_build.py --spec <本仓库>/packages/g/greet-app/1.2.0/spec.json --out pkgs
# 产物：pkgs/<name>_<version>_<arch>.vpm

# Windows 取 sha256
certutil -hashfile pkgs\greet-app_1.2.0_vimtu64.vpm SHA256
# Linux / macOS
sha256sum pkgs/greet-app_1.2.0_vimtu64.vpm
# size 用文件属性里的字节数（不是 KB/MB 显示值）
```

**这一步不能跳。** README 0.4 明令禁止编造 sha256 / size。
模板清单里 `<64 位 hex>`、`<40 位 hex>`、`size: 0` 都是占位，标注为 `UNVERIFIED`。

### Step 4 · 把包体挂到自己 fork 的 Release
先把 `.vpm` 挂到**你自己 fork 的 Release**（或给出任意不可变直链），tag 用「软件名-版本」
（如 `oneko-1.0.0`、`greet-app-1.2.0`），**不要**用裸版本号（如 `v1.0.0`）。
GitHub 会给出 `size` 与 `sha256 digest`，与 Step 3 的结果互相核对。

合入后由**维护者**把包体转存到本仓库该软件的专属 tag Release（一个 Release 只装一个包体），
清单的 `asset.tag` / `asset.url` 最终指向**本仓库** Release；上游链接只是投稿期的临时来源。
tag 推送后不移动、不删除；包体要改就发下一个版本 tag（如 `oneko-1.0.1`），别在旧 tag 下换附件。

**直链必须钉具体 tag + 附件名**，不许用 `latest`、不许指向 `main` 分支的 raw 地址。

### Step 5 · 填 `package.json`
路径固定：`packages/<包名首字母小写>/<包名>/<版本>/package.json`。
例：`greet-app` → `packages/g/greet-app/1.2.0/package.json`。

把 Step 3/4 得到的实测值填进 `asset`：
`tag` / `filename` / `size` / `sha256` / `url`，并把 `status` 从 `TEMPLATE` 改成 `active`，
`source_commit` 填该清单进入本仓库的 40 位 commit sha（首次提交时可先留占位，合入后补一条 follow-up）。

> `status: TEMPLATE` 的清单**只作模板**：`verify_package.py` 会校验它的结构但标 `UNVERIFIED`，
> `build_packages.py` **不会**把它写进 `Packages`。只有 `active` 且哈希为实测值的清单才进索引。

### Step 6 · 提 PR
**一个 PR 只改一个 `package.json`**（可连带改它自己的 `spec.json`）。
`validate.yml` 会跑：schema 必填、包名/版本/架构正则、重名、路径越权、
`asset.filename` 与 `name_version_arch.vpm` 一致、哈希格式、URL 不可变性、
以及一条**负向对照**：故意把 sha256 改坏，校验必须报红。

### Step 7 · 合入后
`publish-index.yml` 扫描全部 `active` 清单，按
`Package 升序 → Version 降序 → Filename 升序` 重生成 `Packages` 并 commit 回 `main`。
维护者此时打 tag / 发 Release，保证 ref 指向的快照里索引与所有清单自洽。

---

## 3. 字段映射（写死，禁止两套漂移）

`schema/package.schema.json` 的 `x-vpm-mapping` 是唯一字段真源。摘要：

| `package.json` | → `Packages` stanza | 说明 |
|---|---|---|
| `name` | `Package` | 过主仓 `vp_name_ok()` 正则 |
| `version` | `Version` | dpkg 语义 |
| `arch` | `Architecture` | 用 `vimtu64` |
| `type` | `Type` | 固定 `native` |
| `depends` / `conflicts` / `provides` / `replaces` | 同名，逗号空格连接 | 数组 |
| `section` / `summary` / `description` | 同名 | 单行，换行折叠成空格 |
| `manifest.display/exec/icon` | `Manifest-Display` / `Manifest-Exec` / `Manifest-Icon` | 展开 |
| `asset.filename` / `asset.size` / `asset.sha256` | `Filename` / `Size` / `SHA256` | 必填 |
| `source` | `Source` | 可选 |
| `source_commit` | **不进 Packages** | 本仓库审核用 |
| `files[]` | **不进 Packages** | 它是 `.vpm` 包内 `control` 的 `File:` 行，用于逐文件校验；索引里不放 |

> 最后两行最容易写错：`Packages` 是**源索引**，`File:` 行在**包体内部**。
> 本仓库的 `build_packages.py` 不输出 `File:` 行，只输出上表列出的索引字段。

### `package.json` 与 `spec.json` 的关系（本仓库选定「翻译层」）
README 0.5 允许二选一，本仓库**选翻译层**，理由很实在：
主仓 `vpm_build.py` 要求 `spec.json` 顶层是 `{"packages":[...]}` 数组，
而贡献侧清单是**单包对象**。两者字段同名同义，只差一层包装：

```bash
# 从 package.json 生成 spec.json（去掉 asset / source_commit / status，包进 packages 数组）
python3 tools/package_to_spec.py packages/g/greet-app/1.2.0/package.json
```
> 本批未附 `package_to_spec.py`：模板目录里两份文件已并列给出且字段逐项对齐，
> 先用「人工同步」；若后续出现漂移，再补生成器并把它接进 `validate.yml` 做逐字段比对。
> **禁止**让两份文件的同名字段出现不同值。

---

## 4. 明确拒绝

- ❌ 二进制 / 压缩包 / 图标 / 字库 / `.vpm` 进 git
- ❌ 手写或直接 commit `Packages`
- ❌ 清单命名成 `manifest.json`（主仓已被图标包清单占用）或 `.vap64` / `.vap` 后缀
- ❌ 脚本式安装器、`preinst` / `postinst`、维护者脚本、任何安装期执行逻辑
- ❌ `latest` / 可变直链 / 指向 `main` 的 raw 地址
- ❌ 编造 sha256、size、URL、commit sha、PASS 数或串口/像素证据
- ❌ 把「规划中 / 未实现」写成「已实现 / 已取证」
- ❌ 在本仓库改主仓源码、`type=github` 适配器、`/etc/vpm/sources.list` 或商店 GUI

## 5. 包体托管模型（本仓库的 Release 就是货架）

一个软件 = 一个 Release；`.vpm` 作为该 Release 的**唯一附件**，`.vpm` 只适用于 VimtuOS，**永不进 git 树**。

**投稿方（你）**：把打好的 `.vpm` 挂到**自己 fork 的 Release**（或任意不可变直链），
PR 里只改清单，并写清包体来源直链、实测 `size` / `sha256`。

**维护者（合入时）**：合入 PR 后把包体下载并**转存到本仓库该软件的专属 tag Release**，
把清单的 `asset.tag` / `asset.url` 指到本仓库 Release，再由 CI 重生成 `Packages`。
客户端最终只从本仓库取货，上游链接仅是投稿期的临时来源。

所以别误解成「本仓库只存外链、二进制由发布者自己长期托管」——**最终托管方是本仓库**；
但也**永远不要把二进制提交进 git**。

## 6. 本地先自检再推

```bash
python3 tools/verify_package.py --all          # 结构 + 哈希 + 重名 + 路径越权
python3 tools/build_packages.py --check        # 只算不写，看会生成几条 stanza
```

`--check` 输出 `records=0` 是正常的：模板清单是 `TEMPLATE`，不进索引。
等你把 `status` 改成 `active` 并填实测哈希，它才会变成 `records=1`。

---

**口径**：装得上 ≠ 跑得起来 ≠ 日常能用；代码路径已写 ≠ 语义已取证。
UNCERTAIN / UNVERIFIED 一律如实写在 PR 说明里。
