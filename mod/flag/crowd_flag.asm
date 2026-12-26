; Black "DOX" flag in the crowd of the pre-match stadium scene.
; Data comes from make_flag.py (flag_data.asm). Built with build.sh.
;
; The scene is "stadium" 8 and scrolls down a map of 32x32 blocks. The flag is
; 6x4 extra blocks. Their tiles are unpacked into unused video memory while the
; screen is black, and FlagBlock swaps them in as the map rows are drawn.
lorom

!Blocks = $DC00                 ; $7FDC00: the 24 flag blocks (768 bytes)
!Src = $00
!End = $04
!Len = $06
!Back = $08

org $9BFA70
; Replaces "JSL $83C298", run once while the scene loads.
LoadFlag:
    PHP
    REP #$30
    PHB
    PHD
    LDA #$0000
    TCD
    LDX #$000A                  ; keep the scratch bytes the game may be using
-   LDA.b $00,x
    PHA
    DEX
    DEX
    BPL -
    PEA $8080
    PLB
    PLB
    JSL $8082E0                 ; NMI off, screen off
    PEA $7F7F
    PLB
    PLB
    LDX #$0000
.chunk
    LDA.l Chunks,x
    BEQ .done
    STA.b !Src
    LDA.l Chunks+2,x
    STA.b !Src+2
    PHX
    LDA.l Chunks+6,x
    PHA
    LDA.l Chunks+4,x
    TAX
    CLC
    ADC 1,s
    STA.b !End
    PLA
    LDA.b !Src
    TAY
    STZ.b !Src
    JSR Unpack
    PLX
    LDA.l Chunks+8,x
    BEQ .next                   ; no video address: leave it in WRAM
    STA.l $002116
    LDA #$1801
    STA.l $004300
    LDA.l Chunks+4,x
    STA.l $004302
    LDA.l Chunks+6,x
    STA.l $004305
    SEP #$20
    LDA #$80
    STA.l $002115
    LDA #$7F
    STA.l $004304
    LDA #$01
    STA.l $00420B
    REP #$20
.next
    TXA
    CLC
    ADC #$000A
    TAX
    BRA .chunk
.done
    LDX #$0000                  ; the blocks are stored as differences: add them up
    STZ.b !Len
-   LDA.w !Blocks,x
    CMP #$7FFF                  ; $7FFF = keep the crowd here
    BEQ +
    CLC
    ADC.b !Len
    STA.b !Len
    STA.w !Blocks,x
+   INX
    INX
    CPX #$0300
    BNE -
    LDX #$005F                  ; fill the kept places from the crowd blocks
.block
    LDA.l BlockAt,x
    AND #$00FF
    BEQ .skip
    PHX
    XBA                         ; (n - 1) * 32
    LSR
    LSR
    LSR
    ADC.w #!Blocks-$20
    STA.b !End
    LDA.w $D090,x
    AND #$00FF
    XBA
    LSR
    LSR
    LSR
    ADC #$8000
    TAX
    LDY #$0000
-   LDA (!End),y
    CMP #$7FFF
    BNE +
    LDA.w $0000,x
    STA (!End),y
+   INX
    INX
    INY
    INY
    CPY #$0020
    BNE -
    PLX
.skip
    DEX
    BPL .block
    PEA $8080
    PLB
    PLB
    JSL $8082F2                 ; NMI back on; the next NMI restores the screen
    LDX #$0000
-   PLA
    STA.b $00,x
    INX
    INX
    CPX #$000C
    BNE -
    PLD
    PLB
    PLP
    JML $83C298

; Y = source offset, X = destination in bank $7F, !End = where to stop.
; 00-7F: that many + 1 plain bytes. 80-FF: copy (n & 7F) + 3 bytes from
; (next word) + 1 bytes back.
Unpack:
    LDA [!Src],y
    INY
    AND #$00FF
    CMP #$0080
    BCS .copy
    INC
    STA.b !Len
    SEP #$20
-   LDA [!Src],y
    INY
    STA.l $7F0000,x
    INX
    DEC.b !Len
    BNE -
    REP #$20
    BRA .next
.copy
    AND #$007F
    ADC #$0002                  ; carry is set
    STA.b !Len
    LDA [!Src],y
    INY
    INY
    STA.b !Back
    PHY
    TXA
    CLC
    SBC.b !Back
    TAY
    SEP #$20
-   LDA $0000,y
    STA.l $7F0000,x
    INX
    INY
    DEC.b !Len
    BNE -
    REP #$20
    PLY
.next
    CPX.b !End
    BCC Unpack
    RTS

; Replaces "AND #$00FF : ASL" in the map row routine ($8B862A).
; A = block number, X = map position. Four more ASLs and "ADC #$8000" follow,
; so (address - $8000) / 16 is returned.
FlagBlock:
    AND #$00FF
    ASL
    PHA
    LDA.l $000086
    CMP #$0008                  ; only in the crowd scene
    BNE .out
    TXA
    SEC
    SBC #$D090                  ; map rows 10-13
    CMP #$0060
    BCS .out
    PHX
    TAX
    LDA.l BlockAt,x
    PLX
    AND #$00FF
    BEQ .out
    DEC
    ASL
    CLC
    ADC.w #(!Blocks-$8000)/16
    STA 1,s
.out
    PLA
    RTL

; Which flag block (+1) goes at each map position from $7FD090.
BlockAt:
    db 0,0,0,0,0,1,2,3, 0,0,0,0,0,7,8,9, 0,0,0,0,0,13,14,15, 0,0,0,0,0,19,20,21
    fillbyte 0 : fill 32
    db 4,5,6,0,0,0,0,0, 10,11,12,0,0,0,0,0, 16,17,18,0,0,0,0,0, 22,23,24,0,0,0,0,0

incsrc "flag_data.asm"
