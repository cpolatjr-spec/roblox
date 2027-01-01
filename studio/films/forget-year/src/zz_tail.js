S_.sort((a, b) => a.from - b.from); for (let i = 1; i < S_.length; i++) if (Math.abs(S_[i].from - S_[i - 1].to) > 0.002) throw new Error(`gap between shots at ${S_[i - 1].to.toFixed(3)} and ${S_[i].from.toFixed(3)}`);
S_[S_.length - 1].to = DURATION + 1;
export const SHOTS = S_;
