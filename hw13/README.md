# 第 13 週｜Jack 作業系統

在 Jack 裡寫一行 `do Output.printInt(7);`，最後為什麼螢幕上會出現 7？Hack CPU 只會讀寫記憶體和做運算，不認識字型。把數字換成字元、找出字形、把點陣寫到螢幕，都是這套系統程式的工作。

## 從開機到畫面

[Sys.init](Sys.jack) 依序初始化 Memory、Math、Screen、Output、Keyboard，再呼叫 Main.main。記憶體管理必須先準備好，因為字型和數學運算都要配置陣列。主程式返回後，Sys.halt 讓系統停在迴圈裡。

[Output.printInt](Output.jack) 建立暫存字串，[String.setInt](String.jack) 把 7 轉成字元碼 55。Output 依照字元碼找到 11 列點陣。螢幕一個記憶體字有 16 位元，可以放兩個 8 位元寬的字元。更新左半格時，程式保留高 8 位，才不會把右邊的字擦掉。

## 記憶體與輸入

[Memory](Memory.jack) 用空閒串列管理 RAM[2048..16383]。每一塊的前兩格分別存可用長度和下一塊位置。若從空堆積區配置 20 格，起點是 2050，下一塊表頭在 2070。釋放時按位址放回，再合併相鄰區塊。[Array](Array.jack) 的 new 和 dispose 分別交給 alloc 和 deAlloc。

[Screen](Screen.jack) 把 (x,y) 對應到 16384 + 32y + ⌊x/16⌋。例如 (17,1) 在 RAM[16417] 的第 1 位元（從 0 開始）。[Keyboard](Keyboard.jack) 讀 RAM[24576]，等按鍵放開才回傳字元，避免同一次長按重複輸入。

## 運算與測試

[Math](Math.jack) 逐位檢查乘數，利用倍增與加法完成乘法。除法則找出能扣掉的最大倍數，再從餘數繼續計算。

用課程的 MathTest 檢查，−18000 ÷ 6 的結果是 −3000，√32767 的整數部分是 181。MemoryDiag 跑到 RAM[17000] = 100，代表完成配置、釋放與重用測試。
