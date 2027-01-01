cd /home/user/roblox/studio/films/maze; cat /tmp/head0.js /tmp/s[0-9].js > story.js; echo 'S_.forEach((s, i) => { if (S_[i + 1]) s.to = S_[i + 1].from; });                       // no gaps and no overlaps
export const SHOTS = S_;' >> story.js
mkdir -p /tmp/chk; cp story.js timeline.js util.js light.js /tmp/chk/; ln -sfn /home/user/roblox/studio/node_modules /tmp/chk/node_modules; echo '{"type":"module"}' > /tmp/chk/package.json
