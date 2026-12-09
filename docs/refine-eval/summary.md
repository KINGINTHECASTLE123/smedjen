| Variant | Replays | Valid 1st try | Passes checks | Criteria (mean) | ≤1 manual, last | Unique names | Node ACs with a call | Over num_ctx | Tokens in (mean) | Tokens out (mean) | Seconds without model load (mean) | Ollama peak MB (max) | Free memory % (min) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A (6dd918d) | 12 | 100 % | 58 % | 27.6 | 100 % | 75 % | 0.0 | 8 % | 2377.2 | 2787.7 | 138.3 | 14380 | 17 |
| B (5d5b18e) | 12 | 75 % | 83 % | 8.1 | 100 % | 100 % | 0.0 | 0 % | 2416.5 | 1264.2 | 76.1 | 14380 | 17 |
| C (2400bc7) | 12 | 67 % | 92 % | 7.4 | 100 % | 100 % | 0.9 | 0 % | 1780.5 | 1136 | 72.3 | 15404 | 15 |

107-r2, Jacob's feedback points applied:

- A: no deleting 0/2, criteria count as in feedback (5+2) 0/2, budget.js functions named 2/2, equal spending is within budget 0/2, invalid budget cases 2/2
- B: no deleting 0/2, criteria count as in feedback (5+2) 0/2, budget.js functions named 2/2, equal spending is within budget 0/2, invalid budget cases 0/2
- C: no deleting 2/2, criteria count as in feedback (5+2) 0/2, budget.js functions named 2/2, equal spending is within budget 2/2, invalid budget cases 2/2
