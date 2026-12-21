### Runtime, ms per frame (re-initialisation; full tracking in the CSV)

| Method | Device | C | V1 | V2 | V3 | Mean |
|---|---|---|---|---|---|---|
| Copy | CPU | 0.1 | 0.1 | 0.1 | 0.1 | 0.1 |
| Flow Only | CPU | 107.1 | 82.1 | 78.3 | 74.2 | 85.4 |
| Flow + GrabCut | CPU | 169.7 | 167.3 | 345.7 | 163.7 | 211.6 |
| SAM 2 | MPS (Apple M5) | 829.9 | 839.4 | 804.1 | 803.4 | 819.2 |
