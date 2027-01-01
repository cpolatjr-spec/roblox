#!/bin/bash
# joins src/*.js into story.js and builds the film
cd "$(dirname "$0")/.." && cat src/[0-9]*.js src/zz_tail.js > story.js && cd ../.. && node tools/build_film.mjs forget-year "$(tr -d '\n' < films/forget-year/models.txt)" | tail -2
