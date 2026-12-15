#!/usr/bin/env bash
# Publish only the files supplied by this step, from a clean copy of origin/main.
set -euo pipefail

root=$(git rev-parse --show-toplevel)
base=$(git rev-parse HEAD)
message=$1
shift
if [ "$#" -eq 0 ]; then exit 0; fi
if [ "${GITHUB_REF:-refs/heads/main}" != refs/heads/main ]; then
  echo "Publication is only supported from main." >&2
  exit 1
fi

paths=()
for path in "$@"; do
  if [[ ! "$path" =~ ^data/([[:alnum:]_.-]+/)*[[:alnum:]_.-]+\.json$ ]] || [[ "$path" =~ (^|/)\.\.?(/|$) ]] || [ ! -f "$root/$path" ]; then
    echo "Invalid publication path: $path" >&2
    exit 1
  fi
  paths+=("$path")
done

stage=$(mktemp -d)
cleanup() {
  git -C "$root" worktree remove --force "$stage" >/dev/null 2>&1 || rmdir "$stage" || true
}
trap cleanup EXIT
git -C "$root" worktree add --quiet --detach "$stage" "$base"

for attempt in 1 2 3; do
  git -C "$root" fetch --no-tags origin refs/heads/main
  target=$(git -C "$root" rev-parse FETCH_HEAD)
  git -C "$stage" reset --quiet --hard "$target"

  for path in "${paths[@]}"; do
    if cmp -s "$root/$path" "$stage/$path"; then continue; fi
    # 15.12.2026: never replace a published file with an older one (field "updated" goes back in time).
    if [ -f "$stage/$path" ] && ! python3 - "$root/$path" "$stage/$path" <<'PY'
import json, sys
def stamp(p):
    try:
        d = json.load(open(p, encoding='utf-8'))
    except Exception:
        return ''
    return str(d.get('updated') or '')[:10] if isinstance(d, dict) else ''
new, old = stamp(sys.argv[1]), stamp(sys.argv[2])
sys.exit(1 if new and old and new < old else 0)
PY
    then
      echo "::warning::$path: updated older than the published file, kept the published one" >&2
      continue
    fi
    if ! git -C "$root" diff --quiet "$base" "$target" -- "$path"; then
      if git -C "$root" cat-file -e "$base:$path" 2>/dev/null && git -C "$root" diff --quiet "$base" -- "$path"; then
        # The collector kept its starting value; keep the version already on main.
        continue
      fi
      echo "Another publication already changed $path; refusing to overwrite it." >&2
      exit 1
    fi
    mkdir -p "$stage/$(dirname "$path")"
    cp -- "$root/$path" "$stage/$path"
    git -C "$stage" add -- "$path"
  done

  if git -C "$stage" diff --cached --quiet ||
      { git -C "$stage" -c user.name='site-data bot' -c user.email=actions@users.noreply.github.com commit -m "$message" &&
        git -C "$stage" push origin HEAD:refs/heads/main; }; then
    manifest="${RUNNER_TEMP:?}/bulka-published.tsv"
    for path in "${paths[@]}"; do
      hash=$(git -C "$stage" show "HEAD:$path" | sha256sum)
      printf '%s\t%s\n' "$path" "${hash%% *}" >> "$manifest"
    done
    exit 0
  fi

  if [ "$attempt" -lt 3 ]; then sleep 5; fi
done

echo "Could not publish data after three attempts." >&2
exit 1
