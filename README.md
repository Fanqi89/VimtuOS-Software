# VimtuOS 软件库（VimtuOS-Software）

> VimtuOS 的**自家生态软件源** —— `vpm` 原生包的索引与贡献侧清单仓库。
> 本仓库**只存文本**：源索引、每款软件的贡献侧清单、schema 与校验脚本。
> 编译好的 `.vpm` 包体不进 git，挂在 GitHub Release 附件上。

**文档状态**：规范先行 / 客户端接入中。
**对应主仓**：[Fanqi89/VimtuOS](https://github.com/Fanqi89/VimtuOS)。

> ⚠️ 版本口径：主仓系统版本会持续换代，本仓库 **不锁定具体版本号**，也不登记某一版的源码行号与常量数值。
> 需要确认当前版本时，一律以主仓 `build64.sh` 的 `VIMTUOS_VERSION` 为准；
> 主页 README 与 Release 页的 "Latest" 标记可能滞后，不作为现状依据。
> 下文所有客户端能力边界同理，随主仓源码演进，接入前一律现场复核当前源码。

---

## 0. AGENT CONTRACT（面向 AI / Agent 的权威契约）

> **本节是本文件的权威摘要。若与下文任何叙述冲突，以本节为准。**
> 设计目标：让自动化 Agent 在不读取外部上下文的情况下，仅凭本文件即可判断
> 「这个仓库是什么」「允许改什么」「禁止改什么」「如何为它交付一个软件」。

### 0.1 角色判定（ROLE）

| 判定项 | 结论 |
|---|---|
| 本仓库是什么 | VimtuOS 自家生态的**软件目录 / 索引层**（catalog / manifest repository） |
| 本仓库不是什么 | 操作系统源码、`vpm` 客户端、应用商店 GUI、软件下载站、SDK、代码库（library） |
| 主仓是什么 | `Fanqi89/VimtuOS`：内核、`vpm` 客户端、商店 GUI、`sources.list` 均在主仓 |
| 包体在哪里 | GitHub **Release 附件**，不在 git 树、不在 `main`、不在 `tag` |
| 客户端是谁 | 主仓 `user/vpm/` 里的 `vpm`，按本仓库索引取货并安装 |

### 0.2 格式事实（FORMAT · 从主仓源码核实，禁止改写）

> 真源：主仓 `user/vpm/vpm.h` 文件头「三个真源」、`tools/vpm_build.py`、
> `tools/vpm_repo.py`、`tools/vpm_pack_win.py`、`kernel/explorer64.cpp`。

| 项 | 确证值 |
|---|---|
| **自家生态包后缀** | **`.vpm`**（`type=native` 唯一收这个；格式名 **VPM1**） |
| 包文件 magic | 8 字节 `VPM64\0\0\0` |
| 包体二进制布局 | 64 B 前导（magic / header_len / flags / file_count / header_crc32 / u64 payload_len / payload_stored / reserved）+ Debian control 风格文本 + 逐文件 `File: <sha256hex> <size> <mode octal> <path>` + payload（默认 gzip） |
| **包文件名** | **`<name>_<version>_<arch>.vpm`**，例：`libgreet_1.0.0_vimtu64.vpm` |
| **包名规则** | `vp_name_ok()`：首字符 `[A-Za-z0-9]`，其余 `[A-Za-z0-9._+-]`，长度 ≤ 63；例 `greet-app` / `libcore` / `libgreet` |
| 版本规则 | dpkg 语义；主仓打包器正则 `^[A-Za-z0-9][A-Za-z0-9.+~:_-]*$`，长度 ≤ 33 |
| 架构 | 打包器正则 `^[A-Za-z0-9][A-Za-z0-9._-]*$`，长度 ≤ 16；实际使用 `vimtu64` |
| `Type` 字段 | `.vpm` 默认 **`native`**；`.deb` 默认 `linux`；带 PE 载荷的包为 `windows` |
| **源索引文件名** | **`Packages`**（Debian 风格纯文本 stanza，空行分隔），**不是 `index.json`** |
| `Packages` 必填字段 | `Package` / `Version` / `Architecture` / `Filename` / `Size` / `SHA256` |
| `Packages` 可选字段 | `Type` / `Section` / `Summary` / `Description` / `Depends` / `Conflicts` / `Provides` / `Replaces` / `Source` / `Manifest-Display` / `Manifest-Exec` / `Manifest-Icon` |
| 打包输入 | 主仓 `tools/vpm_build.py --spec spec.json`；**输入叫 `spec.json`，不是 `manifest.json`** |
| 索引生成器 | 主仓 `tools/vpm_repo.py --dir <含 *.vpm/*.deb 的目录> --out Packages` |
| 客户端取货 | 拼 `<url>/Packages` 拉索引，再拼 `<url>/<Filename>` 拉包体 |

### 0.2.1 三层关系（最重要，防 Agent 把软件本体拒之门外）

| 层 | 是什么 | 源码依据 |
|---|---|---|
| **`.vap` / `.vap64`** | **软件本体** —— VimtuOS 自有「可安装应用」格式，32 B 头、magic `VAP64\0\0\0`、平铺代码段 | `kernel/app64.h` 文件头原文「VAP64：Vimtu64 自有『可安装应用』格式」；同文件应用注册表字段说明中明写开始菜单 `exec` 卷内路径「ELF / .vap64 都行，按**文件头魔数**分派」 |
| **`vpm`** | **包管理器** —— `/bin/vpm` 这个程序（install / update / remove / list / verify） | `user/vpm/` 整目录 |
| **`.vpm`** | **分发包** —— 装软件的盒子，格式名 VPM1 | `user/vpm/vpm.h` 头部「三个真源①」、`tools/vpm_pack_win.py` 的 `type=native -> 自研 .vpm 包（本发行版的自家生态）` |

类比 Linux：`.vap64 ≈ ELF 可执行程序`、`vpm ≈ dpkg/apt`、`.vpm ≈ .deb`。
**三者不矛盾**：`.vpm` 是盒子，盒子里装的可以就是 `.vap64` 软件。

主仓 `tools/vpm_build.py` 的 `files[]` 取的是**任意字节流**直接拼进 payload（逐条 `resolve_entry_bytes` → `b"".join(blobs)`），**不做格式检查**。因此把 VAP64 程序打进原生包是合法且最正宗的形态：

```json
{
  "name": "hello-app", "version": "1.0.0", "arch": "vimtu64", "type": "native",
  "manifest": {"display": "Hello", "exec": "/usr/share/hello-app/hello.vap64", "icon": "terminal"},
  "files": [
    {"path": "usr/share/hello-app/hello.vap64", "mode": "0755",
     "src": "build64/sdk/hello.vap"}
  ]
}
```

装完 `exec` 指向该路径，内核按 `VAP64` 魔数启动。**证据边界**：`user/vpm/` 全目录零处 `vap64` 命中 —— 即 `vpm` 不把 `.vap64` 当**包**解析，但完全当**内容**落盘；这是「角色不同」，不是「不支持」。

**三个极易混淆、且不属于本仓库格式的东西：**

- **`.vap64` / `.vap`**：是**软件本体**，不是货架单元。SDK `sdk/software-template/packaging/vap64_pack.py` 产出 `.vap`，旧 vpkg 商店示例包用 `.vap64`（`tools/store_pack_win.py --make-shipped` 造的旧仓库里摆的就是它们 + `/opt/vpkg/index.json`）。**不要把它当包直接放进 Release 货架**：`tools/vpm_repo.py` 只扫 `*.vpm` / `*.deb`，客户端扫不到；正确做法是装进 `.vpm` 的 `files[]`。
- **`.deb`**：Linux 源（`type=linux`），不是 VimtuOS 原生包。
- **`.exe`**：Windows PE（`type=windows` 的载荷 / 双击由 `peload` 直跑），不是包体后缀。
- **`index.json`**：真实存在于主仓，但那是**旧 vpkg 商店**的 `/opt/vpkg/index.json`（JSON）；`vpm` 源索引是 `Packages`。新商店（GUI）是 `vpm` 的前端壳，通过管道调 `vpm list --json / install / remove`，不读源索引文件。
- **`manifest.json`**：主仓里这个名字属于**图标包**的逐图 sha256 清单（`iconpack_ext.py`），不是软件包清单。本仓库不得复用此名，避免语义撞车。

### 0.3 允许的操作（MAY）

1. 新增或更新 `packages/<首字母小写>/<包名>/<版本>/package.json`（本仓库**贡献侧清单**，字段名见下）
2. 新增或修正 `schema/`、`tools/`、`.github/workflows/`、文档类文件
3. 按 `CONTRIBUTING.md` 提交 PR，且**一个 PR 只改一个贡献侧清单**

### 0.4 禁止的操作（MUST NOT · 硬约束）

- **MUST NOT** 把 `.vpm` 或任何二进制、压缩包、可执行文件、图标、字库提交进 git —— 一律走 Release 附件
- **MUST NOT** 手写、覆盖或直接 commit `Packages` —— 它由 CI 用 `tools/vpm_repo.py` 同款逻辑生成，人工与 Agent 均禁改
- **MUST NOT** 把源索引做成 `index.json` 并宣称 `vpm` 可读；`vpm` 读的是 `Packages` 纯文本 stanza
- **MUST NOT** 把**贡献侧清单文件**命名成 `manifest.json`（已被图标包清单占用）或 `.vap64` / `.vap` 后缀 —— 这是清单文件名约束，不是说 `.vpm` 包里不能装 VAP64 软件
- **MUST NOT** 编造 `sha256`、`size`、`Filename`、包体 URL、`commit sha`、测试 PASS 数或串口/像素证据；未知字段一律留占位并在 PR 说明中标注 `UNVERIFIED`
- **MUST NOT** 使用 `latest`、可变直链，或指向 `main` 分支的 raw 地址作为包体来源
- **MUST NOT** 添加脚本式安装器、`preinst` / `postinst`、维护者脚本或任意安装期执行逻辑
- **MUST NOT** 在本仓库修改主仓源码、`type=github` 适配器、`/etc/vpm/sources.list` 或商店 GUI —— 那些属于主仓
- **MUST NOT** 把本仓库当作 library / SDK 使用，不得放入 `.so`、`.a`、头文件或库代码
- **MUST NOT** 把「规划中 / 未实现」写成「已实现 / 已取证」；不得把「仓库可访问」写成「生态已可用」

### 0.5 为它开发软件的最短正确路径（HOW TO SUBMIT）

```
Step 1  写 spec.json  按主仓 tools/vpm_build.py 的 spec 格式填：
                      name / version / arch / type=native / depends / conflicts /
                      manifest / files[{path,mode,src|content}]
                      包名须过 vp_name_ok()，arch 用 vimtu64
                      ★ files[] 内容不限格式，可直接放 .vap64 软件本体；
                        Manifest-Exec 指向它（见 0.2.1）
Step 2  打  包       py -3 tools/vpm_build.py --spec spec.json --out pkgs
                      产出 <name>_<version>_<arch>.vpm（magic VPM64\0\0\0）
Step 3  上  架       在某个 GitHub Release 上传为附件，记录 tag、附件名、size、sha256 digest
Step 4  写  清单     填 packages/<首字母>/<包名>/<版本>/package.json：
                      asset 直链钉「具体 tag + 附件名」，不用 latest
Step 5  提  PR       一 PR 一包；validate.yml 校验；「故意改错 sha256」负向用例必须报红
Step 6  合  入       publish-index.yml 用全部贡献侧清单生成 Packages（Debian stanza），
                      并 commit 回 main；维护者打 tag 并发 Release
Step 7  客 户 端     vpm 拉 <url>/Packages → 按 Filename 下载 .vpm → 逐文件验 SHA-256
                      → 依赖闭包 / 拓扑排序 / 事务 / 状态库 / apps.json 登记
```

> 若贡献侧清单格式与 `spec.json` 完全一致，可在 `CONTRIBUTING.md` 里直接规定
> 「`package.json` 就是 `spec.json` 的同名副本」，省掉一层翻译；两种做法二选一，
> 必须在 `schema/` 里写死，禁止两套字段漂移。

### 0.6 决策规则（防误判）

| 你的意图 | 正确归属 |
|---|---|
| 想放「一个文本文件」进来 | 本仓库：贡献侧清单 / schema / 脚本 / 文档 / `Packages`（仅 CI 生成） |
| 想放「一个软件包 / 二进制」进来 | **不属于本仓库**，去 Release 附件；后缀必须是 `.vpm` |
| 想改「安装行为、依赖解析、商店 UI」 | **不属于本仓库**，去主仓 |
| 想知道「客户端当前支持到哪」 | 读主仓 `build64.sh` 与 `user/vpm/` 当前源码；不要把本文件的边界清单当定论 |
| 想改「索引内容」 | 不要直接改 `Packages`，改贡献侧清单后由 CI 重生成 |
| 想发 `.vap64` / `.vap` | **不能当货架单元**（`vpm_repo.py` 只扫 `*.vpm`/`*.deb`，客户端扫不到）；但**能作为软件本体装进 `.vpm` 的 `files[]`**，见 0.2.1 |
| 想发 `.deb` | 归 Linux 源（`type=linux`），不属于 `type=native` 自家生态 |

### 0.7 信任模型（TRUST）

- 源地址钉 **40 位 commit sha**，不钉 `main`、不钉 tag 名（`main` 会动，tag 可被强推）
- GitHub 账号只证明「谁传的」，不证明「没被改」；完整性兜底靠 `Packages` 的 `SHA256` 与包内逐文件 `File:` 哈希
- 索引签名**当前未实现**（主仓 `VP_E_SIG` 为占位），如实登记，不得宣称已验签
- 口径写死：**装得上 ≠ 跑得起来 ≠ 日常能用**；**代码路径已写 ≠ 语义已取证**

---

## 1. 定位与边界

这不是 `vpm` 客户端本体，也不是软件下载站，而是**客户端读取的那份目录**。

借鉴 [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs) 的定位：
该仓库同样明确「只存 manifest，不含客户端、也不放第三方安装包」。

- ❌ 不是 `vpm` 客户端本体（客户端在主仓 `user/vpm/`）
- ❌ 不是软件下载站，仓库内没有任何二进制安装包
- ❌ 不是 Winget / apt 的镜像，它是 VimtuOS 原生 `.vpm` 生态的目录
- ❌ 不是代码库（library）：名称中的 "Software" 指软件目录，不表示存放 `.so` / `.a` / SDK

---

## 2. 三个容器（不可混淆）

| 容器 | 内容 | 是否为 git 文件 |
|---|---|---|
| `main` 分支 | `Packages`、全部贡献侧清单、schema、CI 脚本、README | ✅ 是，git 树中的真实文件 |
| `tag` | 指向某次 commit 的不可变指针 | ❌ 否，仅为一个名字 |
| Release 附件 | `.vpm` 包体 | ✅ 是，但位于对象存储，**不在 git 树中** |

**维护者自建的与贡献者 PR 提交的内容，一律进入同一个 `main`，走同一条审核流。**
差异仅在权限：维护者可直推，贡献者需走 PR。不存在「自建内容进 `main`、外部提交进 `tag`」的双轨；
`tag` 仅为「`Packages` 已重生成」那次 commit 拍下不可变快照。

---

## 3. 目录结构

```
VimtuOS-Software/
├── README.md                        # 本文件；含第 0 节 AGENT CONTRACT
├── AGENTS.md                        # 可选：与第 0 节同内容，供优先读取 AGENTS.md 的运行时使用
├── CONTRIBUTING.md                  # 投稿规范
├── SECURITY.md                      # 漏洞与清单篡改的报告路径
├── LICENSE                          # GPL-3.0
├── Packages                         # ★ CI 生成的 vpm 源索引（纯文本 stanza），人工与 Agent 禁改
├── schema/
│   └── package.schema.json          # 贡献侧清单字段定义；与 spec.json / Packages 的映射写死在此
├── packages/                        # 按包名首字母散列，参照 winget-pkgs
│   └── g/greet-app/1.2.0/
│       └── package.json             # 单个软件的贡献侧清单（≡ spec.json 或含 asset 扩展）
├── tools/
│   ├── build_packages.py            # 贡献侧清单 → Packages（对齐主仓 vpm_repo.py 的 stanza 规则）
│   └── verify_package.py            # 包名正则 / 版本 / 架构 / sha256 / 重名 / 路径越权
├── keys/                            # 未来索引签名公钥（当前占位）
└── .github/workflows/
    ├── validate.yml                 # PR 触发：强校验 + 负向对照
    └── publish-index.yml            # 合入后重生成 Packages
```

**不设 `pool/`**：Debian 以 `pool/` 存放实体包，本仓库的实体层由 Release 附件承担，
贡献侧清单的 `asset` 字段写死「tag + 附件名 + size + sha256」。

`Packages` **不进入第一个 commit**：待首次 CI 运行生成后再入库。
这是 Debian `repo-add`、F-Droid `fdroid update` 所采用的「索引永远由机器生成」纪律；
[ghr-pypi](https://ghr-pypi.readthedocs.io/) 亦会拒绝生成空索引，以防 CI 配错把源清空。

---

## 4. 贡献侧清单 → `Packages` 字段契约

`package.json` 必填（字段名与 `spec.json` / `Packages` 对齐，禁止另造一套）：

| 字段 | 约束 | 映射到 `Packages` |
|---|---|---|
| `name` | `vp_name_ok()` 正则，≤63 | `Package` |
| `version` | dpkg 语义，≤33 | `Version` |
| `arch` | ≤16，用 `vimtu64` | `Architecture` |
| `type` | 固定 `native` | `Type` |
| `depends` / `conflicts` | 数组 | `Depends` / `Conflicts` |
| `provides` / `replaces` | 数组，可空 | `Provides` / `Replaces` |
| `section` / `summary` / `description` | 单行 | `Section` / `Summary` / `Description` |
| `manifest` | `display` / `exec` / `icon` | `Manifest-Display` / `Manifest-Exec` / `Manifest-Icon` |
| `files[]` | 逐文件 `path` / `mode` / `sha256` / `size`（相对路径，无前导 `/`、无空格、无 `..`）；**内容不限格式，可为 ELF / `.vap64` / 数据文件** | 包内 `File:` 行 |
| `asset` | `tag` + `filename` + `size` + `sha256` + 不可变直链 | `Filename` / `Size` / `SHA256` |
| `source_commit` | 40 位 hex | 本仓库审核用，不进 `Packages` |

**字段纪律**
- 包体文件名必须是 `<name>_<version>_<arch>.vpm`，与 `asset.filename` 逐字一致
- 所有哈希与 sha 一律由实测得到；示例中使用 `<64 位 hex>` / `<40 位 hex>` 占位，**禁止写死假值**
- 不接受脚本式安装器、维护者脚本、安装期执行逻辑
- 包体 URL 必须不可变且带 sha256
- 完整规范以 `schema/package.schema.json` 为唯一字段真源；本表仅作摘要

投稿细则见 [CONTRIBUTING.md](CONTRIBUTING.md)：一个 PR 只改一个清单。

---

## 5. 提交流程（贡献者与 Agent 共同适用）

1. **货先上架**：按 `spec.json` 用 `vpm_build.py` 生成 `.vpm`，先挂到**你自己 fork 的 Release**
   （或任意不可变直链；GitHub 自动给出 `size` 与 `sha256 digest`），直链钉具体 tag 与附件名，不用 `latest`。
   合入后由维护者把包体**转存到本仓库该软件的专属 tag Release**，清单直链最终指向本仓库
2. **提 PR**：在 `packages/<首字母>/<包名>/<版本>/package.json` 新增或更新
3. **CI 强校验**（`validate.yml`）：schema 必填字段、包名正则、版本/架构正则、重名、
   路径越权（`../` 一律拒）、重算包体 SHA-256、包体 URL 可达性；
   **故意改错 sha256 的负向用例必须被拦下**
4. **合入 `main`**：维护者 review；自建与外部提交在此完全同构
5. **重生成索引**（`publish-index.yml`）：CI 扫描全部清单，按
   `Package 升序 → Version 降序 → Filename 升序` 生成 `Packages` 并 commit 回 `main`
6. **打「软件-版本」tag + 发该软件专属 Release**：tag 打在「`Packages` 已重生成」那次 commit 上，
   保证 ref 指向的快照中索引与全部清单自洽
7. **客户端读取**：`vpm` 拉 `<url>/Packages` → 按 `Filename` 下载 `.vpm` → 校验 `SHA256`
   → 逐文件验 `File:` 哈希 → 依赖闭包、拓扑排序、事务与状态登记

**tag 策略（一 Release 一软件包体）**：**一个 GitHub Release 只对应一个软件**，其唯一附件就是该软件的
`.vpm` 包体；tag 按「软件名-版本」命名（如 `oneko-1.0.0`、`greet-app-1.2.0`），唯一标识「软件 + 版本」。

**禁止裸版本号 tag**（如 `v1.0.0`）——不同软件同为 `1.0.0` 时会撞名，第二个软件就建不出 tag。

tag 一旦推送即**不移动、不删除**：包体内容有变化就发新版本 tag（如 `oneko-1.0.1`）并新开 Release，
不在旧 tag 下替换附件（旧附件直链必须永久有效，客户端按 `sha256` 校验，换附件等于毁掉历史引用）。

**包体托管模型（集中托管：本仓库的 Release 就是货架）**：一个软件对应本仓库一个 Release，
`.vpm` 包体作为该 Release 的**唯一附件**存在；`.vpm` 只适用于 VimtuOS，**永不进 git 树**。

投稿方向是**别人给我们提交、我们来合并**，不是把货往外推：

1. 外部贡献者 fork 本仓库，把 `.vpm` 先挂在自己 fork 的 Release（或给出任意不可变直链），
   PR 里**只提交清单**，并在说明里写清包体来源直链、实测 `size` / `sha256`；
2. 维护者 review 合入后，把包体**下载并转存**到本仓库该软件的专属 tag Release
   （如 `oneko-1.0.0`），再把清单的 `asset.tag` / `asset.url` 指到本仓库这个 Release；
3. 客户端最终只从**本仓库**取货：`<url>/Packages` → `<url>/<Filename>` → 校验 `SHA256`。

即：贡献者提供「清单 + 可取的包体来源」，**最终托管方是本仓库**。
不要把长期外链当作常态——外部链接一旦失效，索引就指向死链，而本仓库的 Release 附件可以一直留着。

---

## 6. 设计借鉴

| 机制 | 来源 | 本仓库落地 |
|---|---|---|
| 元数据 / 实体分离 | [Debian Repository Format](https://wiki.debian.org/DebianRepository/Format)：`dists/` 存 `Release`/`InRelease`/`Packages`，`pool/` 存包，`Filename:` 只写相对路径 | `Packages` / Release 附件 |
| 逐级哈希信任链 | apt `InRelease → Packages →` 包 SHA256；官方要求客户端不得再用 MD5/SHA1 作安全判断 | `ref=sha → Packages →` 包 SHA256 → 包内逐文件 `File:` 哈希 |
| 数据库签名 | [Arch `repo-add -s`](https://www.archlinux.org/pacman/repo-add.8.html) 生成分离 `.sig`、`--verify` 先验再更新；Alpine `APKINDEX.tar.gz` + `abuild-sign` | `keys/` 占位，索引签名后补 |
| 信任锚绑死在源地址 | [F-Droid](https://f-droid.org/) 把签名密钥指纹写入 `?fingerprint=` | `ref=<40 位 commit sha>` 写进 `sources.list` |
| 清单散列 + 一 PR 一包 | [winget-pkgs](https://learn.microsoft.com/zh-cn/windows/package-manager/package/repository) `manifests/<首字母>/<发布者>/<应用>/<版本>/`，一个 PR 一个 manifest | 同款目录，简化为包名/版本 |
| 二进制托管 Release | [Homebrew Tap](https://docs.brew.sh/How-to-Create-and-Maintain-a-Tap) 默认 workflow 将 bottle 传至 GitHub Releases | 附件自带 size + digest |
| Scoop bucket 思路 | Git 仓库只放 JSON 清单，客户端解析下载地址、验 hash 再安装 | 同款「清单库 ≠ 客户端 ≠ 包体」 |

Debian 将 `dists/` 与 `pool/` 拆开，是为避免同一包被多个 suite 共用时重复存储，
并让签名只覆盖轻量索引；官方亦建议包体置于子目录而非仓库根，否则部分工具会索引失败。

**明确不采用**：Flatpak / OSTree 的内容寻址与静态 delta、winget REST source 的常驻服务端
—— 二者均需额外基建，与「不自建服务器」的前提冲突。

**设计原则**：F-Droid 所述「透明度是安全交付软件的有效成分」。
因此 `Packages` 由 CI 生成、PR 全部为文本 diff、每条记录带 commit sha，
优于任何「我们很安全」的声明式表述。

---

## 7. 源地址写法（客户端侧，规划中）

```
# /etc/vpm/sources.list
type=github  name=vimtu-official  ref=<40 位 commit sha> \
  url=https://raw.githubusercontent.com/Fanqi89/VimtuOS-Software/<ref>
```

- ★ 钉 **commit sha**，不钉 `main`、不钉 tag 名 —— `main` 会动，tag 可被强推
- ★ 客户端实际拼的是 `<url>/Packages` 与 `<url>/<Filename>`，**不是** `index.json`
- ★ 包体直链钉具体 tag 与附件名，后缀 `.vpm`
- ★ `type=github` 与 HTTPS 源当前**未实现**，属规划中能力
- ★ GitHub 账号只证明「谁传的」，不证明「没被改」；兜底靠 SHA-256
- ★ 索引签名**当前未实现**（主仓 `VP_E_SIG` 为占位），如实登记

> 若仓库日后改名，本文件内所有 `raw.githubusercontent.com/Fanqi89/VimtuOS-Software/<ref>`
> 需同步替换。主仓 `tools/vpm_pack_win.py` 中「自家生态源（占位，暂空）」一行，
> 待适配器真实跑通后再填写，不得提前写入指向不存在能力的配置。

---

## 8. 客户端能力边界（动态登记）

以下按符号与行为描述，**不绑定版本号、源码行号或常量数值**。
主仓迭代后这些项可能变化，**接入前一律现场复核当前源码**：

- ❌ 客户端 `type=github` 适配器：未实现（`type_ok()` 当前只认 `native|linux|windows`）
- ❌ `vpm` 的 HTTPS 源：未实现（源配置与 HTTP 客户端中存在明确拒绝 https 的分支）
- ❌ 302 跟随 / 304-ETag / Range-206：未实现（HTTP 客户端当前仅处理 Content-Length / chunked / EOF）
- ⚠️ `VP_HTTP_HOST_MAX` / `VP_HTTP_PATH_MAX` 当前取值对 GitHub raw 路径偏紧，接入前现场量测
- ❌ 索引签名：未实现（`VP_E_SIG` 占位）
- ❌ 增量更新 / delta / 提交时自动重传包体：本轮不做
- ❌ 二进制包体进 git：永不（单文件 100 MB 限制、LFS 配额、历史永久膨胀）
- ⚠️ **文件关联缺口**：主仓 `kernel/explorer64.cpp` 的扩展名精确匹配表当前只有
  `.exe`（→ `/bin/peload`）、`.deb`（→ `/bin/store <path>`）、图片、文本、二进制；
  **没有 `.vpm`、也没有 `.vap64` 路由**。所以「双击 `.vpm` 拉起商店」目前是规划项，不是现状；
  本仓库文档不得写成已实现。

**落地顺序**：先在本地 `http://10.0.2.2:8765/native`（`Packages` + `*.vpm`）夹具跑通
「update → 带依赖 install → list → verify → remove」全流程，
再实机 GET 一次 `raw.githubusercontent.com`，排查 TLS / 重定向 / 路径长度。

---

## 9. 许可

GPL-3.0，与主仓 [Fanqi89/VimtuOS](https://github.com/Fanqi89/VimtuOS) 一致。
