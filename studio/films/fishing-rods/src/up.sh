#!/bin/bash
# joins the parts of the shot list into ../story.js
cd "$(dirname "$0")" && { cat [0-9]-*.js; echo; echo 'export const SHOTS = S_;'; } > ../story.js && node --check ../story.js
