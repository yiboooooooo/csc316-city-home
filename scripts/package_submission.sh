#!/usr/bin/env bash
# Build the single ZIP for the CSC316 final submission.
#
#   bash scripts/package_submission.sh path/to/process-book.pdf path/to/video.mp4
#
# Produces csc316-city-home-submission.zip in the repo root, laid out as:
#   README.md         overview, how to view/run, libraries (scripts/submission/README.md)
#   ProcessBook.pdf
#   video/            the screencast + docs/VIDEO_SCRIPT.md
#   website/          a fresh production build (dist/)
#   data/             raw/, reference/, cleaned/ (public/data) + DATA_DICTIONARY.md
#   code/             every tracked source file except internal working notes (runnable on its own)
# Pass "-" as the video path if the video is shared by link only.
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
mkdir -p "$OUT"/{video,website,data/cleaned,code}

cp scripts/submission/README.md "$OUT/README.md"
cp "$PDF" "$OUT/ProcessBook.pdf"
[ "$VIDEO" = "-" ] || cp "$VIDEO" "$OUT/video/"
cp docs/VIDEO_SCRIPT.md "$OUT/video/storyboard-and-narration.md"

cp -R dist/. "$OUT/website/"

cp -R data/raw data/reference "$OUT/data/"
cp public/data/*.json public/data/*.csv "$OUT/data/cleaned/"
cp docs/DATA_DICTIONARY.md "$OUT/data/"

# Source code: every tracked file except internal working notes and the submission template.
git ls-files -z -- . ':!AGENTS.md' ':!docs/TEAM_HANDOFF.md' ':!docs/PROCESS_BOOK_FINAL_CHAPTER.md' ':!docs/Milestone7.md' \
  ':!docs/screenshots' ':!docs/VIDEO_SCRIPT.md' ':!scripts/submission' ':!scripts/package_submission.sh' \
  | xargs -0 -I{} rsync -R "{}" "$OUT/code/"

(cd "$OUT" && zip -qr "../$OUT.zip" .)
rm -rf "$OUT"
echo "Created $OUT.zip ($(du -h "$OUT.zip" | cut -f1))"
