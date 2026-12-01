#!/usr/bin/env bash
# Build the single ZIP for the CSC316 final submission.
#
#   bash scripts/package_submission.sh path/to/process-book.pdf path/to/video.mp4
#
# Produces csc316-city-home-submission.zip in the repo root, containing:
#   ProcessBook.pdf, the video, README.md, a fresh production build (dist/),
#   the source code, scripts, data (raw, reference, derived) and docs.
# If the video is too big to include, pass "-" as the second argument and put
# its Google Drive link in README.md instead.
set -euo pipefail
cd "$(dirname "$0")/.."
PDF="${1:?Usage: package_submission.sh <process-book.pdf> <video.mp4|->}"
VIDEO="${2:?Usage: package_submission.sh <process-book.pdf> <video.mp4|->}"
[ -f "$PDF" ] || { echo "Process book PDF not found: $PDF"; exit 1; }
[ "$VIDEO" = "-" ] || [ -f "$VIDEO" ] || { echo "Video not found: $VIDEO"; exit 1; }

npm run data
npm run build

OUT=csc316-city-home-submission
rm -rf "$OUT" "$OUT.zip"
mkdir "$OUT"
cp "$PDF" "$OUT/ProcessBook.pdf"
[ "$VIDEO" = "-" ] || cp "$VIDEO" "$OUT/"
# every tracked file (code, data, docs) except internal working notes
git ls-files -z -- . ':!AGENTS.md' ':!docs/TEAM_HANDOFF.md' ':!docs/PROCESS_BOOK_FINAL_CHAPTER.md' ':!docs/Milestone7.md' ':!docs/screenshots' \
  | xargs -0 -I{} rsync -R "{}" "$OUT/"
cp -R dist "$OUT/dist"                                    # prebuilt site
(cd "$OUT" && zip -qr "../$OUT.zip" .)
rm -rf "$OUT"
echo "Created $OUT.zip ($(du -h "$OUT.zip" | cut -f1))"
