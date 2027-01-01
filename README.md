# Variety 简体中文汉化包（Linux Mint / Ubuntu / 上游同步版）

为 Linux 壁纸自动更换工具 [**Variety**](https://github.com/varietywalls/variety) 提供的完整简体中文（`zh_CN`）本地化翻译与 Linux Mint 一键安装方案。

## 背景说明

截至 Variety `0.9.3`（以及 Linux Mint 22 软件源内置的 `0.8.12`、Mint 21 内置的 `0.8.5`）：

1. 上游仓库 `varietywalls/variety` 中的 `po/zh_CN.po` 自 2021 年 7 月后未再更新翻译，408 条模板词条中缺失近半，且原有译文存在多处误译与命令行参数拼写错误（上游开放议题：[varietywalls/variety#857](https://github.com/varietywalls/variety/issues/857)）。
2. 上游 `toolchain/generate-pot` 脚本因未开启 Bash `globstar`，漏提了 `variety/plugins/builtin/` 下 **47 条**已用 `_()` 包裹的内置插件与显示模式词条（如 Wallhaven、Unsplash、Reddit、ArtStation、MediaRSS、Google Earth View、名言插件与显示模式说明）。

本仓库提供两份完整校对的翻译文件：

| 文件 | 词条数 | 适用场景 |
| :--- | :---: | :--- |
| `po/zh_CN.po` | **408 / 408** (100%) | **上游合并专用**：严格对齐 `varietywalls/variety` `master` 的 `po/variety.pot`（含 11 处 `msgctxt` 上下文，无 `fuzzy`），可直接上传 Transifex 或提交 GitHub PR |
| `po/zh_CN_mint.po` | **484 / 484** (100%) | **Linux Mint 全量兼容版**：包含上游 `master` 408 条 + 上游模板漏提的 47 条内置插件词条 + `0.8.12` / `0.8.5` 旧版 29 条兼容词条 |
| `locale/zh_CN/LC_MESSAGES/variety.mo` | **484 条** | 基于 `po/zh_CN_mint.po` 预编译并通过 `GNUTranslations` 校验的二进制语言包，即装即用 |

## Linux Mint 快速安装

```bash
git clone https://github.com/k08255-lxm/VarietyHans.git
cd VarietyHans
chmod +x install.sh uninstall.sh
./install.sh
```

重启 Variety 使汉化生效：

```bash
variety --quit && nohup variety >/dev/null 2>&1 &
```

### 安装选项

- `./install.sh`：直接安装预编译的全量兼容版 `variety.mo`（同时兼容 Linux Mint 默认 apt `0.8.x`、PPA `0.9.x` 与 pip/wheel 安装），并自动将原有 `.mo` 备份为 `.orig.bak`。
- `./install.sh --compile`：修改 `.po` 后重新编译并安装。
- `./install.sh --upstream-only`：仅编译并安装严格对齐上游 `master` 的 `po/zh_CN.po`。

### 还原 / 卸载

```bash
./uninstall.sh
```

会自动恢复安装前备份的系统原始 `variety.mo`。

## 本地校验与编译

无需安装 GNU gettext，直接使用 Python 3 即可校验占位符、换行符、Pango/HTML 标签、`msgctxt` 并编译 `.mo`：

```bash
python3 scripts/compile_mo.py po/zh_CN.po --check-only
python3 scripts/compile_mo.py po/zh_CN_mint.po -o locale/zh_CN/LC_MESSAGES/variety.mo
```

如果系统已安装 `gettext`，也可使用标准命令校验：

```bash
msgfmt --check --statistics -o /dev/null po/zh_CN.po
```

## 向上游 `varietywalls/variety` 贡献合并

Variety 官方通过 Transifex（`https://app.transifex.com/variety/`）由机器人自动同步 `po/*.po` 到 GitHub；如果 Transifex 临时关闭新用户自助注册，可按以下方式推进合入：

1. 在官方议题 [varietywalls/variety#857](https://github.com/varietywalls/variety/issues/857) 下留言 `@jlu5`，说明已完成 100% 审校后的 `zh_CN.po`：
   - 请维护者发送 Transifex 组织邀请（用于上传 `po/zh_CN.po`）；
   - 或询问是否可直接通过 GitHub Pull Request 提交 `po/zh_CN.po`。
2. 如允许直接提 PR：Fork `varietywalls/variety`，用本仓库的 `po/zh_CN.po` 替换上游的 `po/zh_CN.po`，执行 `msgfmt --check` 确认无误后发起 PR 并关联 `Closes #857`。
3. 如希望上游未来也自动提取那 47 条内置插件词条，可另提一个小 PR 修复 `toolchain/generate-pot`（在脚本顶部加上 `shopt -s globstar`）。

## 许可协议

本仓库翻译与脚本遵循与上游 Variety 相同的 **GNU General Public License v3.0 (GPL-3.0-only)** 许可协议。
