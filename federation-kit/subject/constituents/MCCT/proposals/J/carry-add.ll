; Review specimen for LLVM InstCombine; not a patch.
; Scope: defined scalar i32 operands, no overflow/poison flags.
define i32 @carry_source(i32 noundef %x, i32 noundef %y) {
  %a = xor i32 %x, %y
  %b = and i32 %x, %y
  %c = shl i32 %b, 1
  %r = add i32 %a, %c
  ret i32 %r
}
define i32 @carry_candidate(i32 noundef %x, i32 noundef %y) {
  %r = add i32 %x, %y
  ret i32 %r
}
