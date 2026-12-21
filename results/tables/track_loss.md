### Track loss: first reference frame with J < 0.5 in full tracking

| Method | Video | Frame | Time (s) | Full J | Local J (re-init) | Ref. frames lost |
|---|---|---|---|---|---|---|
| Copy | C (control) | 20 | 0.67 | 0.012 | 0.012 | 100% |
| Copy | V1 (camouflage) | 20 | 0.67 | 0.404 | 0.404 | 100% |
| Copy | V2 (low light) | 16 | 0.67 | 0.020 | 0.020 | 94% |
| Copy | V3 (acceleration) | 20 | 0.67 | 0.067 | 0.067 | 100% |
| Flow Only | C (control) | 40 | 1.33 | 0.441 | 0.569 | 94% |
| Flow Only | V1 (camouflage) | 60 | 2.00 | 0.365 | 0.622 | 89% |
| Flow Only | V2 (low light) | 16 | 0.67 | 0.250 | 0.250 | 100% |
| Flow Only | V3 (acceleration) | 60 | 2.00 | 0.376 | 0.671 | 91% |
| Flow + GrabCut | C (control) | 280 | 9.33 | 0.444 | 0.743 | 18% |
| Flow + GrabCut | V1 (camouflage) | 280 | 9.33 | 0.475 | 0.689 | 17% |
| Flow + GrabCut | V2 (low light) | 16 | 0.67 | 0.279 | 0.278 | 100% |
| Flow + GrabCut | V3 (acceleration) | 280 | 9.33 | 0.459 | 0.710 | 14% |
| SAM 2 | C (control) | never |  |  |  | 0% |
| SAM 2 | V1 (camouflage) | never |  |  |  | 0% |
| SAM 2 | V2 (low light) | never |  |  |  | 0% |
| SAM 2 | V3 (acceleration) | never |  |  |  | 0% |
