#!/usr/bin/env bash
# Сборка ContextExporter в самостоятельные бинари через PyInstaller.
#
# Использование:
#   ./build.sh                 # собрать GUI и CLI
#   ./build.sh gui             # только GUI  -> dist/ContextExporter
#   ./build.sh cli             # только CLI  -> dist/ContextExporter-cli
#   ./build.sh clean           # удалить build/ и dist/
#
# Требует виртуальное окружение .venv (уже в репозитории).
set -euo pipefail

# Рабочая директория = корень репозитория (где лежат .spec-файлы).
cd "$(dirname "$0")"

VENV_PYTHON=".venv/bin/python"
if [[ ! -x "$VENV_PYTHON" ]]; then
    echo "Ошибка: не найден интерпретатор в $VENV_PYTHON" >&2
    echo "Создайте окружение: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
    exit 1
fi

if ! "$VENV_PYTHON" -c "import PyInstaller" >/dev/null 2>&1; then
    echo "Ошибка: PyInstaller не установлен в .venv" >&2
    echo "Установите: .venv/bin/pip install -r requirements.txt" >&2
    exit 1
fi

build_target() {
    local name="$1" spec="$2"
    echo "=== Сборка: $name ($spec) ==="
    "$VENV_PYTHON" -m PyInstaller "$spec" --clean
    echo "Готово: $name -> dist/"
    echo
}

case "${1:-all}" in
    all|gui)
        [[ -f ContextExporter.spec ]] || { echo "Ошибка: ContextExporter.spec не найден" >&2; exit 1; }
        build_target "GUI"  "ContextExporter.spec"
        ;;
    cli)
        [[ -f ContextExporter-cli.spec ]] || { echo "Ошибка: ContextExporter-cli.spec не найден" >&2; exit 1; }
        build_target "CLI"  "ContextExporter-cli.spec"
        ;;
    clean)
        echo "Удаление build/ и dist/..."
        rm -rf build dist
        echo "Готово."
        ;;
    *)
        echo "Неизвестная цель: $1" >&2
        echo "Использование: $0 [all|gui|cli|clean]" >&2
        exit 2
        ;;
esac
