# Register map: demo_soc

## uart0.CTRL @ 0x0

| field | bits | access | reset |
|---|---|---|---|
| EN | 0:0 | rw | 0 |
| BAUD | 15:8 | rw | 0 |

## uart0.DATA @ 0x4

| field | bits | access | reset |
|---|---|---|---|
| RX | 7:0 | ro | 0 |

## uart0.INT @ 0x8

| field | bits | access | reset |
|---|---|---|---|
| IRQ | 0:0 | rw | 0 |
| CNT | 7:4 | ro | 0 |
