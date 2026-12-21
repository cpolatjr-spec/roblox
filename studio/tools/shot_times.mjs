// prints comma-separated mid times of each shot (optionally only shots between a and b seconds)
const [film, a = 0, b = 1e9, frac = 0.5] = process.argv.slice(2);
const m = await import(`../dist/${film}/local/story.js`);
console.log(m.SHOTS.filter(s => s.from >= +a && s.from < +b).map(s => (s.from + (s.to - s.from) * +frac).toFixed(2)).join(','));
