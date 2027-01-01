#!/usr/bin/env bash
set -euo pipefail

SUDO=""
if [[ $EUID -ne 0 ]]; then
    if command -v sudo >/dev/null 2>&1; then
        SUDO="sudo"
    else
        echo "错误：需要 root 权限或安装 sudo 才能还原系统语言目录。" >&2
        exit 1
    fi
fi

restore_target() {
    local target="$1"
    local backup="${target}.orig.bak"

    if [[ -f "$backup" ]]; then
        echo "正在还原备份: $backup -> $target"
        $SUDO mv -f "$backup" "$target"
    elif [[ -f "$target" ]]; then
        echo "未找到备份，移除已安装的语言文件: $target"
        $SUDO rm -f "$target"
    fi
}

restore_target "/usr/share/locale/zh_CN/LC_MESSAGES/variety.mo"
restore_target "/usr/share/locale-langpack/zh_CN/LC_MESSAGES/variety.mo"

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
        restore_target "$PKG_LOCALE_DIR/zh_CN/LC_MESSAGES/variety.mo"
    fi
fi

echo "已还原 Variety 语言文件。请重启 Variety 使更改生效："
echo "  variety --quit && nohup variety >/dev/null 2>&1 &"
