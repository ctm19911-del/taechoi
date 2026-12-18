# 6-7 regression (slim v7.0 temp script) base=Z, cand=in_3 T,in_9 1,in_10 4(K3.5),in_2 F
B3 30m: base L 46517-46297 SL46034 3/3 S 49099-48763 0f | cand L same 3/3 ✓, S 43839-43698 SL44006 0f (S changed)
B6 15m cand: L 46517-46297 0f mode2(ref; S 46602-46529 1f is pos) ✓(46517 0f)
B1/B2 5m cand: L 46517 3/3 lvl3, S 45518-45441 0f fast ✗ (exp L45775-45450 / S48442-48171)
B5 5m cand: L 46517 3/3, S 46654-46607 0f ✗
A1 15m cand: L 50868-50796, S 50031-49957 0f ✗ (exp S 51410-50212 1/3)
A12 15m cand: identical to A1 ✗
A19 5m cand: L 51458-51370 0f mode2, S 50934-50869 2f ✗
A23 5m cand: L 49728-49350 0f, S 49828-49775 0f ✗
D2 1h (htf 60/240/D): base L 45543-44854 SL44829 0f ✓ | cand L 46052-45917 SL45913 0f (H47138 L46177 lvl1 fast) ✗ BREAK
  useArm only (in_3 T): same 46052 ✗ -> useArm is the cause (box that base filled+closed stays unfilled/alive under arm)
D4 5m cand: L 46257-45657 1f lvl3fast, S 47139-47033 ✗ (exp 46382-46286)
D10 30m cand: L 46257-45657 3/3 lvl3fast ✗ (exp 45665-44854 0f hurry)
D13 30m cand: L 46839-46758 0f lvl1 ✗ (exp 45665-44854 1/3)
F1 30m 14:00 bar (in_0 F,in_4 T,htf 60/D/D) cand: L 43330-42978 SL42966 0f mode2 ✓(box), S 46294-46003 2f pos
F3 5m cand: L 43446-43109 0f lvl2fast, S 43314-43270 0f ✗ (exp S 51410-50212 3/3)
F4 1D cand: L 43003-41972 SL40746 1f lvl1 ✗ (exp 42930-32612 1/3)
F7 30m (in_4,htf 60/D/D) cand: L 43003-41972 SL40746 0f ✓
F10 1m cand: no box (empty = both sides na; verified 1m works at recent bar) ✗ (exp L 42587-42532) — base(v103 Z) also no box
F12 1m cand: no box ✓
F14 15m: base no box ✓ | cand L 43595-43489 0f lvl3 ✗ BREAK | arm only: L 44751-44692 ✗ | hurry only: no box ✓
F15 1m cand: L 42638-42584 0f, S 43534-43420 0f ✗ (exp S 43177-43101)
no-arm combo (regen1+hurry4): B6 L 46517 3/3 ✗(needs 0f) | D2 ✓ | F14 ✓
=> 결론: useArm 이 B6 를 맞추는 대신 D2·F14 를 깸. 후보 조합 채택 불가.
## in1m (slim v8.0: minute loop always uses own arm) tests
