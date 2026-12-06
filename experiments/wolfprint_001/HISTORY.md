# WolfPrint · Verified instance trail

This view follows the locally enrolled population through the two logical sites. Each row comes from the verified archive. Hash prefixes identify the displayed records; the CLI emits complete values with `--json`. Under this fixture, B records buy and H records harvest.

| Event | Instance | Transition | Site | Model | Key prefix | Published byte | Evidence |
|---:|---|---|---|---|---|---|---|
| 1 | Alpha | register | east | A | `11510cc60a` | — | 520d609bfc2f |
| 2 | Beta | register | east | A | `6c161eeb2d` | — | 6aa8fe0b9083 |
| 3 | Alpha | publish | east | A | `11510cc60a` | B | c02b566457a4 |
| 4 | Beta | publish | east | A | `6c161eeb2d` | B | f2502cad5363 |
| 5 | Alpha | restart | east | A | `11510cc60a` | — | 8b0d528a24f6 |
| 6 | Alpha | publish | east | A | `11510cc60a` | B | 153319d3ade1 |
| 7 | Alpha | rotate | east | A | `24939c50af` | — | f99701281e95 |
| 8 | Alpha | update | east | B | `24939c50af` | — | fdf3fad71c01 |
| 9 | Alpha | publish | east | B | `24939c50af` | H | b19e4dea9599 |
| 10 | Alpha | migrate | west | B | `24939c50af` | — | d1dc736f3a22 |
| 11 | Alpha | publish | west | B | `24939c50af` | H | a52687f1fc73 · repeated-use signal |
| 12 | Gamma | descend | west | B | `3da49f6f72` | — | 5563edd98ff1 · parent Alpha at d1dc736f3a22 |
| 13 | Gamma | publish | west | B | `3da49f6f72` | H | a885010672ee |
| 14 | Gamma | publish | west | B | `3da49f6f72` | H | f42ed62f1162 |
| 15 | Gamma | publish | west | B | `3da49f6f72` | H | 3e9d755baa6f · repeated-use signal |
| 16 | Beta | revoke | east | A | `6c161eeb2d` | — | a5f685bd1e6c |
| 17 | Alpha | publish | west | B | `24939c50af` | H | c108d5f82348 |

Alpha and Beta’s first actions are equal. Their holder keys, instance references and approvals are distinct. Gamma’s parent pointer names Alpha’s migration record at event 10. Revoking Beta at event 16 leaves its successful event 4 available for historical verification. [Evidence bundle](evidence/bundle.json) · [Verify the trail](README.md)
