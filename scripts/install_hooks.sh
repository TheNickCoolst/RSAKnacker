#!/bin/sh
# Install the local pre-commit hook that runs the slop guard.
set -eu

root="$(git rev-parse --show-toplevel)"
hooks_dir="$(git rev-parse --git-path hooks)"
case "$hooks_dir" in
    /*) ;;
    *) hooks_dir="$root/$hooks_dir" ;;
esac
mkdir -p "$hooks_dir"
hook="$hooks_dir/pre-commit"

cat > "$hook" <<'EOF'
#!/bin/sh
# Run the slop guard on all changes against HEAD before each commit.
set -eu
root="$(git rev-parse --show-toplevel)"
exec python3 "$root/.github/scripts/slop_guard.py" --root "$root" --base HEAD
EOF

chmod +x "$hook"
printf 'Installed pre-commit hook: %s\n' "$hook"
