#!/bin/sh
for file in *; do
    if [ -f "$file" ]; then
        echo "=== Файл: $file ==="
        cat "$file"
        echo ""
    fi
done > combined.txt

