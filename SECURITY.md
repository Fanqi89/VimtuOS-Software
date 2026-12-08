# SECURITY.md · 安全报告与边界

## 报告渠道

请**不要**用公开 Issue 报告下列问题，改用 GitHub
**Security Advisories → Report a vulnerability**（私有报告），
或私信仓库维护者：

- `Packages` 索引被篡改（stanza 与 `package.json` 不一致）
- 某清单的 `asset.sha256` / `asset.size` 与 Release 附件实测不符
- 直链被换成 `latest` / 可变地址 / 指向 `main` 分支
- `validate.yml` 的负向对照被绕过（坏哈希能被合入）
- 包体内出现安装期执行逻辑、维护者脚本或越权路径

普通字段填错、包名不合规、PR 格式问题 → 直接开 Issue 或在 PR 里讨论即可。

报告请附：清单路径、tag、附件名、实测 sha256、复现命令与输出。**不要贴编造的哈希**。

## 当前真实边界（如实登记，不许写成已实现）

- **索引签名未实现**：主仓 `VP_E_SIG` 仍是占位。本仓库没有验签能力，
  `keys/` 只是目录占位。请不要提交「已验签」的声明或自称公钥有效的材料。
- **HTTPS 源未实现**：主仓 `vpm` 的源配置与 HTTP 客户端当前明确拒绝 https，
  且无 302 跟随 / 304-ETag / Range-206。源地址写法见 README 第 7 节，属规划中。
- **信任锚**：`sources.list` 钉 40 位 commit sha，不钉 `main`、不钉 tag 名
  （`main` 会动，tag 可被强推）。GitHub 账号只证明「谁传的」，不证明「没被改」；
  完整性兜底靠 `Packages` 的 `SHA256` 与包内逐文件 `File:` 哈希。

## 维护者处置

1. 先把涉事 `package.json` 的 `status` 改为 `TEMPLATE` 并撤下对应 stanza
   （或回滚 `publish-index.yml` 的那次生成提交）
2. 重新生成 `Packages`，确认差异只影响涉事条目
3. 核对 Release 附件是否也被替换；必要时删附件、重发 tag
4. 在报告里登记根因与证据索引；UNCERTAIN 项逐条写明，不补全、不猜测

## 不属本仓库处置范围

- 主仓 `vpm` 客户端、商店 GUI、内核、TLS 栈的缺陷 → 去 `Fanqi89/VimtuOS`
- 第三方发布者提供的包体**内容** → 由该发布者负责。本仓库只做**格式与哈希级**校验
  （magic / layout / `header_crc32` / 逐文件 `SHA-256`，与 Release digest 比对），
  不做代码审计、也不对包体运行行为背书。注意：包体经维护者**转存**到本仓库专属 tag Release 后，
  **托管方是本仓库**，「转存」只等于搬运字节，不等于已验证其安全性
