# 第 6 週｜Hack CPU 電路圖

![Hack CPU](hw6.svg)

## 符號對應表

| 位元 | 符號 | 功能 |
|---|---|---|
| I[15] | C | 0 是 A 指令，1 是 C 指令 |
| I[12] | a | 選 0 讀 A，選 1 讀 inM |
| I[11..6] | zx、nx、zy、ny、f、no | ALU 的六個控制位元 |
| I[5..3] | dA、dD、dM | 指定是否寫入 A、D、M |
| I[2..0] | jN、jZ、jP | 負、零、正三種跳躍條件 |
| zr、ng | Z、N | 運算結果等於零、最高位是 1 |
| reset | 重設 | 下一個時脈將 PC 歸零 |

## 邏輯式

~~~text
loadA  = ¬C ∨ dA
loadD  = C ∧ dD
writeM = C ∧ dM
Ain    = C ? result : I
Y      = a ? inM : A
result = ALU(D, Y, zx, nx, zy, ny, f, no)
outM   = result
addressM = A[0..14]
jump   = C ∧ ((jN ∧ N) ∨ (jZ ∧ Z) ∨ (jP ∧ ¬(Z ∨ N)))
PC'    = reset ? 0 : (jump ? A : PC + 1)
pc     = PC[0..14]
~~~

例如 D;JGT 只開啟 jP。當 D 不是負數也不是零時，下一條指令的位址就是 A。若 reset 同時為 1，重設優先。
