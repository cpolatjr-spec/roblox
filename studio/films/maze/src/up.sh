cd /home/user/roblox/studio/films/maze; cat /tmp/head0.js /tmp/s[0-9].js > story.js; echo 'export const SHOTS = S_;' >> story.js
mkdir -p /tmp/chk; cp story.js timeline.js util.js light.js /tmp/chk/; ln -sfn /home/user/roblox/studio/node_modules /tmp/chk/node_modules; echo '{"type":"module"}' > /tmp/chk/package.json
