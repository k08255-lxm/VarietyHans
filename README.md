# Variety 简体中文汉化包（VarietyHans）

[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)
[![Translation Coverage](https://img.shields.io/badge/zh__CN-100%25%20(484%2F484)-brightgreen.svg)](po/zh_CN_mint.po)
[![Upstream PR](https://img.shields.io/badge/Upstream%20PR-%23896-orange.svg)](https://github.com/varietywalls/variety/pull/896)

为 Linux 壁纸自动更换工具 [**Variety**](https://github.com/varietywalls/variety) 打造的**完整简体中文（`zh_CN`）汉化包与一键安装脚本**。

适用于 **Linux Mint 21 / 22 / 23**、**Ubuntu 22.04 / 24.04 / 26.04**、**Debian** 以及 Arch、Fedora 等主流 Linux 发行版；同时兼容系统软件源默认安装的 `0.8.x`、PPA / 源码 `0.9.x` 以及 `pip` / `wheel` 安装方式。

---

## 为什么需要这个汉化包？

截至 Variety `0.9.3`（以及 Linux Mint 22 默认软件源中的 `0.8.12`、Mint 21 中的 `0.8.5`）：

1. **官方中文翻译严重滞后**：上游 `po/zh_CN.po` 自 2021 年 7 月后未再更新，缺失近一半词条，且旧译文存在不少机翻误译与参数拼写错误（详见上游议题 [#857](https://github.com/varietywalls/variety/issues/857)）。
2. **上游模板漏提 47 条内置插件词条**：上游 `toolchain/generate-pot` 未开启 Bash `globstar`，漏掉了 `variety/plugins/builtin/` 下的 47 条可翻译文案（如 Wallhaven、Unsplash、Reddit、ArtStation、MediaRSS、Google Earth View、名言插件与显示模式说明）。

### 汉化改进一览

| 对比项 | 官方旧版 `zh_CN.po` (2021) | 本仓库汉化包 (`VarietyHans`) |
| :--- | :--- | :--- |
| 上游 `0.9.3` 模板覆盖率 | 210 / 408（约 51%） | **408 / 408（100%）** |
| 上游漏提的内置插件/显示模式 | 0 / 47（全英文） | **47 / 47（100%）** |
| Linux Mint `0.8.x` 旧版兼容 | 224 / 381（约 59%） | **全部兼容（总计 484 条）** |
| 典型旧译文修正 | `Have landscape orientation` → “保持景观取向”<br>`Recent changes` → “最近切换”<br>`Fetched: Show Origin` → “抓到数据”<br>`--pause` → 拼错为 `--parse` | **“横向（横屏）图片”**<br>**“近期更新”**<br>**“已获取：显示来源”**<br>**修正全部参数名与术语统一** |

> **上游合入进展**：严格对齐上游 `master` 的 `po/zh_CN.po`（408/408）已提交至官方 PR：**[varietywalls/variety#896](https://github.com/varietywalls/variety/pull/896)**（关联 `#857`）。在上游合并并发布到各大发行版软件源之前，可以直接使用本仓库即时生效。

---

## 快速安装

### 方式一：克隆仓库一键安装（推荐）

```bash
git clone https://github.com/k08255-lxm/VarietyHans.git
cd VarietyHans
./install.sh
```

安装完成后重启 Variety 即可生效：

```bash
variety --quit && nohup variety >/dev/null 2>&1 &
```

> 如果脚本缺少执行权限，先运行 `chmod +x install.sh uninstall.sh` 再执行 `./install.sh`。

### 方式二：无需 Git，直接下载二进制语言包（单文件安装）

如果你只想快速替换语言包文件（适用于通过 `apt` / 系统包管理器安装的 Variety）：

```bash
sudo mkdir -p /usr/share/locale/zh_CN/LC_MESSAGES
sudo curl -fsSL https://raw.githubusercontent.com/k08255-lxm/VarietyHans/main/locale/zh_CN/LC_MESSAGES/variety.mo \
  -o /usr/share/locale/zh_CN/LC_MESSAGES/variety.mo
variety --quit && nohup variety >/dev/null 2>&1 &
```

---

## 安装脚本选项与卸载还原

- `./install.sh`：安装预编译的全量兼容版 `variety.mo`（484 条），自动备份原有 `.mo` 为 `.orig.bak`，同时覆盖 `/usr/share/locale`、`locale-langpack`（如存在）以及 Python 包内的 `variety/locale`（如存在）。
- `./install.sh --compile`：当你修改了 `.po` 文件后，自动重新编译 `.mo` 并安装（优先调用 `msgfmt`，未安装时自动回退到内置纯 Python 编译器）。
- `./install.sh --upstream-only`：仅编译并安装严格对齐上游 `master` 的 `po/zh_CN.po`（408 条）。
- `./uninstall.sh`：一键还原安装前备份的系统原始 `variety.mo`。

---

## 仓库目录结构

```text
VarietyHans/
├── install.sh                               # 一键安装脚本（自动备份与多路径适配）
├── uninstall.sh                             # 一键卸载还原脚本
├── locale/zh_CN/LC_MESSAGES/variety.mo      # 预编译的全量兼容版二进制语言包（484 条，即装即用）
├── po/
│   ├── zh_CN.po                             # 上游合并版（408/408，严格对齐 varietywalls/variety master）
│   └── zh_CN_mint.po                        # 全量兼容版（484/484，含 47 条内置插件 + 29 条 0.8.x 兼容词条）
└── scripts/
    └── compile_mo.py                        # 零依赖纯 Python PO 校验与 MO 编译器
```

---

## 常见问题（FAQ）

**1. 安装后重启 Variety，界面还是英文怎么办？**
- 请先确认系统语言环境为中文，可在终端运行 `locale` 查看 `LANG` 或 `LANGUAGE` 是否包含 `zh_CN`。
- 可以先在终端临时测试中文启动：
  ```bash
  variety --quit
  LANG=zh_CN.UTF-8 LANGUAGE=zh_CN variety
  ```
- 如果临时启动显示中文正常，请在系统设置（如 Linux Mint 的「系统设置 → 语言」）中将系统语言设为“简体中文”并重新登录。

**2. 通过 `apt upgrade` 升级 Variety 后变回英文/半英文怎么办？**
- 包管理器升级软件时可能会覆盖 `/usr/share/locale/zh_CN/LC_MESSAGES/variety.mo`。重新进入本目录运行一次 `./install.sh` 并重启 Variety 即可恢复。

**3. 如何修改译文并自行编译校验？**
- 本仓库自带零依赖 Python 3 校验与编译工具，可自动检查占位符（`%s`/`%d`/`{}`/`{PROFILE_PATH}`）、换行符、Pango/HTML 标签、`msgctxt` 上下文并执行 `GNUTranslations` 回环测试：
  ```bash
  python3 scripts/compile_mo.py po/zh_CN.po --check-only
  python3 scripts/compile_mo.py po/zh_CN_mint.po -o locale/zh_CN/LC_MESSAGES/variety.mo
  ```
- 如系统已安装 `gettext`，也可使用标准命令校验：
  ```bash
  msgfmt --check --statistics -o /dev/null po/zh_CN.po
  ```

---

## 反馈与贡献

如果在 Linux Mint 或其他桌面环境下发现任何漏译、错译或界面排版不自然的地方，欢迎直接提交 [Issue](https://github.com/k08255-lxm/VarietyHans/issues) 或 Pull Request 一起完善！

## 许可协议

本仓库翻译与脚本遵循与上游 Variety 相同的 **GNU General Public License v3.0 (GPL-3.0-only)** 许可协议。
