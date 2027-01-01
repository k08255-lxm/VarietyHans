#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREBUILT_MO="$SCRIPT_DIR/locale/zh_CN/LC_MESSAGES/variety.mo"
PO_MINT="$SCRIPT_DIR/po/zh_CN_mint.po"
PO_UPSTREAM="$SCRIPT_DIR/po/zh_CN.po"

MODE="mint"
RECOMPILE=0

usage() {
    cat <<'EOF'
Variety 简体中文汉化安装脚本（适用于 Linux Mint / Ubuntu / Debian 及主流 Linux 发行版）

用法:
  ./install.sh [选项]

选项:
  --compile        从 .po 源文件重新编译 .mo 后再安装
  --upstream-only  仅使用严格对齐上游 master 的 po/zh_CN.po（自动启用 --compile）
  -h, --help       显示此帮助信息
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --compile)
            RECOMPILE=1
            shift
            ;;
        --upstream-only)
            MODE="upstream"
            RECOMPILE=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "未知参数: $1" >&2
            usage >&2
            exit 1
            ;;
    esac
done

SUDO=""
if [[ $EUID -ne 0 ]]; then
    if command -v sudo >/dev/null 2>&1; then
        SUDO="sudo"
    else
        echo "错误：需要 root 权限或安装 sudo 才能写入系统语言目录。" >&2
        exit 1
    fi
fi

TMP_MO=""
cleanup() {
    if [[ -n "$TMP_MO" && -f "$TMP_MO" ]]; then
        rm -f "$TMP_MO"
    fi
}
trap cleanup EXIT

SOURCE_MO="$PREBUILT_MO"
if [[ $RECOMPILE -eq 1 || ! -f "$PREBUILT_MO" ]]; then
    PO_FILE="$PO_MINT"
    if [[ "$MODE" == "upstream" ]]; then
        PO_FILE="$PO_UPSTREAM"
    fi
    TMP_MO="$(mktemp /tmp/variety-zh_CN.XXXXXX.mo)"
    echo "正在编译 $PO_FILE ..."
    if command -v msgfmt >/dev/null 2>&1; then
        msgfmt --check -o "$TMP_MO" "$PO_FILE"
    elif command -v python3 >/dev/null 2>&1; then
        python3 "$SCRIPT_DIR/scripts/compile_mo.py" "$PO_FILE" -o "$TMP_MO"
    else
        echo "错误：未找到 msgfmt 或 python3，无法编译 .po 文件。" >&2
        exit 1
    fi
    SOURCE_MO="$TMP_MO"
fi

install_mo_target() {
    local target="$1"
    local dir
    dir="$(dirname "$target")"
    local backup="${target}.orig.bak"

    $SUDO mkdir -p "$dir"
    if [[ -f "$target" && ! -f "$backup" ]]; then
        echo "备份原语言文件: $target -> $backup"
        $SUDO cp -p "$target" "$backup"
    fi
    $SUDO install -m 644 "$SOURCE_MO" "$target"
    echo "已安装: $target"
}

# 1. 系统标准 gettext 目录（apt 安装的 0.8.x、PPA 0.9.x 以及 GTK .ui 界面均读取此路径）
install_mo_target "/usr/share/locale/zh_CN/LC_MESSAGES/variety.mo"

# 2. 若系统存在 Ubuntu/Mint langpack 同名文件，也同步覆盖并备份，避免冲突
LANGPACK_MO="/usr/share/locale-langpack/zh_CN/LC_MESSAGES/variety.mo"
if [[ -f "$LANGPACK_MO" ]]; then
    install_mo_target "$LANGPACK_MO"
fi

# 3. 检测 Python 包内自带的 variety/locale 目录（适用于 0.9.x 通过 pip/uv/wheel 安装的场景）
if command -v python3 >/dev/null 2>&1; then
    PKG_LOCALE_DIR="$(python3 -c '
import pathlib
try:
    import variety
    d = pathlib.Path(variety.__file__).resolve().parent / "locale"
    if d.is_dir():
        print(d)
except Exception:
    pass
' 2>/dev/null || true)"
    if [[ -n "$PKG_LOCALE_DIR" ]]; then
        install_mo_target "$PKG_LOCALE_DIR/zh_CN/LC_MESSAGES/variety.mo"
    fi
fi

echo ""
echo "=========================================="
echo "Variety 简体中文汉化已安装完成！"
echo "=========================================="

CURRENT_LANG="${LANGUAGE:-${LC_MESSAGES:-${LANG:-}}}"
if [[ "$CURRENT_LANG" != *zh_CN* && "$CURRENT_LANG" != *zh* ]]; then
    echo "提示：检测到当前环境变量 LANG/LANGUAGE 为 '${CURRENT_LANG:-未设置}'。"
    echo "如果界面仍为英文，可临时测试：LANG=zh_CN.UTF-8 variety"
    echo "或在 Linux Mint「系统设置 -> 语言」中将系统语言设为简体中文。"
fi

echo "请重启 Variety 使汉化生效："
echo "  variety --quit && nohup variety >/dev/null 2>&1 &"
