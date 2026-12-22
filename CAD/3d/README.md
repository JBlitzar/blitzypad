# 3D models

Referenced from `PCB/Blitzypad.kicad_pcb` with project-relative paths
(`${KIPRJMOD}/../CAD/3d/...`), so the board renders without extra libraries.

| File | Used for | Source | License |
|---|---|---|---|
| `SW_Cherry_MX_PCB.step`, `.wrl` | 8 key switches | [KiSwitch](https://github.com/kiswitch/keyswitch-kicad-library) | MIT (`LICENSE-KiSwitch-MIT`) |
| `keycaps/DSA_1u.step` | keycaps | [anhthang/dsa-keycap](https://github.com/anhthang/dsa-keycap) | MIT (`keycaps/LICENSE-MIT`) |
| `seeeduino_xiao_rp2040.step` | U1 XIAO RP2040 | [marbastlib](https://github.com/ebastler/marbastlib) | CERN-OHL-P-2.0 (`LICENSE-marbastlib-CERN-OHL-P-2.0`) |
| `ROT_EC11E.step` | SW9, SW21 rotary encoders | [marbastlib](https://github.com/ebastler/marbastlib) | CERN-OHL-P-2.0 |
| `OLED_0.91_128x32.step` | U2 0.91" OLED | local model used for Blitzypad v1 (STEP author "Zide") | no license file; not from a public library |

Diode models come from KiCad's own `Diode_THT` 3D library and need no local
copy.

Model transforms (offset/rotate) are set per footprint in the PCB. The OLED
model matches the v1 board's transform: `offset (4 -17 0)`, `rotate (0 0 -90)`.
