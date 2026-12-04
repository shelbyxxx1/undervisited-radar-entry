# Undervisited Radar

[![Undervisited Radar](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/shelbyxxx1/undervisited-radar-entry/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![Reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/shelbyxxx1/undervisited-radar-entry/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Ranks games with fewer than 25,000 visits by how likely they are to reach
100,000 total visits within 30 days, surest first (at most 10 picks; an
empty list is a valid answer).

## Approach

For each snapshot the program first estimates a market-wide drift: the
median, over established games (visits >= 25,000), of the ratio between
the mean daily visits of the second half of the trailing window and the
first half. Each eligible game is then scored with a fixed linear model
over hand-built features: latest-day and last-3-day visit levels, the
least-squares slope of log daily visits over the active (non-zero)
stretch, the second-half vs first-half growth ratio, the
favorites-to-visits ratio, average session length, current visits, age
since release, a spike ratio (peak day vs last-3-day level), a "young"
flag for games released within 4 days, and interactions of youth and
slope with the latest level. The snapshot drift is added as a final term.

Candidates are sorted by descending score (ties by id). When the drift
is weak and no candidate scores strongly, the program answers with an
empty list; otherwise it returns every candidate above a fixed score
cutoff, capped at 10. The model weights were fitted on the kit's
practice snapshots. Output is fully deterministic.
