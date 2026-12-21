### Mean J (F2 in brackets), full tracking

| Method | C (control) | V1 (camouflage) | V2 (low light) | V3 (acceleration) |
|---|---|---|---|---|
| Copy | 0.00 (0.01) | 0.02 (0.01) | 0.04 (0.03) | 0.00 (0.00) |
| Flow Only | 0.29 (0.18) | 0.20 (0.15) | 0.08 (0.08) | 0.19 (0.11) |
| Flow + GrabCut | 0.72 (0.72) | 0.71 (0.69) | 0.04 (0.02) | 0.74 (0.74) |
| SAM 2 | 0.96 (0.99) | 0.95 (0.98) | 0.88 (0.71) | 0.95 (0.97) |

### Full tracking

| Method | Video | J | F | F2 | J&F |
|---|---|---|---|---|---|
| Copy | C (control) | 0.002 | 0.025 | 0.006 | 0.014 |
| Copy | V1 (camouflage) | 0.023 | 0.024 | 0.008 | 0.023 |
| Copy | V2 (low light) | 0.038 | 0.076 | 0.028 | 0.057 |
| Copy | V3 (acceleration) | 0.003 | 0.016 | 0.004 | 0.009 |
| Flow Only | C (control) | 0.295 | 0.356 | 0.180 | 0.325 |
| Flow Only | V1 (camouflage) | 0.203 | 0.286 | 0.149 | 0.244 |
| Flow Only | V2 (low light) | 0.075 | 0.209 | 0.079 | 0.142 |
| Flow Only | V3 (acceleration) | 0.188 | 0.253 | 0.112 | 0.221 |
| Flow + GrabCut | C (control) | 0.718 | 0.815 | 0.724 | 0.767 |
| Flow + GrabCut | V1 (camouflage) | 0.714 | 0.798 | 0.688 | 0.756 |
| Flow + GrabCut | V2 (low light) | 0.037 | 0.054 | 0.025 | 0.045 |
| Flow + GrabCut | V3 (acceleration) | 0.738 | 0.837 | 0.738 | 0.788 |
| SAM 2 | C (control) | 0.962 | 1.000 | 0.992 | 0.981 |
| SAM 2 | V1 (camouflage) | 0.952 | 0.998 | 0.980 | 0.975 |
| SAM 2 | V2 (low light) | 0.881 | 0.967 | 0.713 | 0.924 |
| SAM 2 | V3 (acceleration) | 0.951 | 0.998 | 0.972 | 0.975 |

### Re-initialisation (local)

| Method | Video | J | F | F2 | J&F |
|---|---|---|---|---|---|
| Copy | C (control) | 0.135 | 0.237 | 0.102 | 0.186 |
| Copy | V1 (camouflage) | 0.115 | 0.169 | 0.062 | 0.142 |
| Copy | V2 (low light) | 0.098 | 0.139 | 0.051 | 0.118 |
| Copy | V3 (acceleration) | 0.161 | 0.264 | 0.114 | 0.213 |
| Flow Only | C (control) | 0.672 | 0.782 | 0.576 | 0.727 |
| Flow Only | V1 (camouflage) | 0.646 | 0.743 | 0.508 | 0.695 |
| Flow Only | V2 (low light) | 0.250 | 0.499 | 0.226 | 0.375 |
| Flow Only | V3 (acceleration) | 0.758 | 0.819 | 0.632 | 0.789 |
| Flow + GrabCut | C (control) | 0.805 | 0.865 | 0.768 | 0.835 |
| Flow + GrabCut | V1 (camouflage) | 0.751 | 0.848 | 0.739 | 0.799 |
| Flow + GrabCut | V2 (low light) | 0.334 | 0.398 | 0.192 | 0.366 |
| Flow + GrabCut | V3 (acceleration) | 0.837 | 0.892 | 0.782 | 0.865 |
| SAM 2 | C (control) | 0.960 | 1.000 | 0.991 | 0.980 |
| SAM 2 | V1 (camouflage) | 0.954 | 0.998 | 0.981 | 0.976 |
| SAM 2 | V2 (low light) | 0.888 | 0.972 | 0.751 | 0.930 |
| SAM 2 | V3 (acceleration) | 0.951 | 0.998 | 0.971 | 0.975 |

### GrabCut gain: Flow + GrabCut minus Flow Only (H2c)

| Mode | Video | ΔJ | ΔF | ΔF2 |
|---|---|---|---|---|
| full | C (control) | 0.423 | 0.459 | 0.544 |
| full | V1 (camouflage) | 0.511 | 0.512 | 0.540 |
| full | V2 (low light) | -0.038 | -0.156 | -0.054 |
| full | V3 (acceleration) | 0.550 | 0.584 | 0.626 |
| reinit | C (control) | 0.133 | 0.083 | 0.192 |
| reinit | V1 (camouflage) | 0.105 | 0.104 | 0.230 |
| reinit | V2 (low light) | 0.084 | -0.102 | -0.035 |
| reinit | V3 (acceleration) | 0.079 | 0.073 | 0.150 |

### Drop of mean J vs C, full tracking: J(C) − J(video) (H3, H4, H6b)

| Method | C − V1 | C − V2 | C − V3 |
|---|---|---|---|
| Copy | -0.021 | -0.036 | -0.001 |
| Flow Only | 0.092 | 0.219 | 0.107 |
| Flow + GrabCut | 0.004 | 0.681 | -0.021 |
| SAM 2 | 0.010 | 0.081 | 0.011 |
