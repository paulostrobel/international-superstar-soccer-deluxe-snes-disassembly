; Eighteen more teams (menu ids $56-$78, even) next to the 42 the game knows.
; The data tables are filled in by women.py; this file holds the code that reads them.
lorom
!First = $0056              ; id $54 is a special team of the game, so the new ones start after it
!NameBank = $A2
!PlayerBank = $A7

org $998978                 ; filled by women.py, one word per new team
NameAt:   skip 36           ; name block, 20 x 8 letters
PlayerAt: skip 36           ; player block, 20 x 7 bytes
PlayerD:  skip 36           ; same, minus the place where the old formula looks
LabelAt:  skip 36           ; small label in work RAM (bank $7F)
Pages:    skip 61           ; team of every menu cell

Names1:                     ; team 1 names to $7ED478
    LDX.w $0DA0
    CPX.w #!First
    BCS .new
    CPX.w #$0054
    JML $80CF30
.new
    LDA.l NameAt-!First,x
    TAX
    LDA.w #$009F
    LDY.w #$D478
    PHB
    MVN $7E,!NameBank
    PLB
    JML $80CF4C
Names2:                     ; team 2 names to $7ED518
    LDX.w $0EA0
    CPX.w #!First
    BCS .new
    CPX.w #$0054
    JML $80CF52
.new
    LDA.l NameAt-!First,x
    TAX
    LDA.w #$009F
    LDY.w #$D518
    PHB
    MVN $7E,!NameBank
    PLB
    RTL
Preview:                    ; address of the player shown on the team menu
    LDA.w $0D3C
    CMP.w #!First
    BCC .old
    PHX
    TAX
    LDA.w $0D38
    CLC
    ADC.l PlayerD-!First,x
    STA.w $0D38
    PLX
    LDA.w #!PlayerBank
    BRA .bank
.old
    LDA.w #$008A
.bank
    STA.w $0D3A
    RTL
Label:                      ; A = team id -> place of its label
    CMP.w #!First
    BCC .old
    PHX
    TAX
    LDA.l LabelAt-!First,x
    PLX
    RTL
.old
    ASL #5
    RTL
CodeEnd:

org $83FA10
Players:                    ; copy 20 player records to the work area
    CMP.w #!First
    BCS .new
    LSR
    TAX
    STZ.b $06
    JMP.w $C6B2
.new
    TAX
    LDA.l PlayerAt-!First,x
    STA.b $00
    LDA.w #$0014
    STA.b $04
.next
    LDX.b $00
    LDY.b $02
    LDA.w #$0006
    MVN $7E,!PlayerBank
    LDA.b $02
    CLC
    ADC.w #$000A
    STA.b $02
    LDA.b $00
    CLC
    ADC.w #$0007
    STA.b $00
    DEC.b $04
    BNE .next
    RTS

org $85FE60
Cell:
    LDA.l Pages,x
    RTS
org $98F0D0
CellY:
    PHX
    TYX
    LDA.l Pages,x
    PLX
    RTS

; hooks
org $80CF2A
    JML Names1
org $80CF4C
    JML Names2
org $83C6AE
    JMP.w Players
org $98F82D
    JSL Preview
    NOP #2
org $85A8E3
    JSL Label
    NOP
org $85AF50
    JSL Label
    NOP
org $85AEA1
    JSR.w Cell
org $85AEF2
    JSR.w Cell
org $85AF4A
    JSR.w Cell
org $85AF7D
    JSR.w Cell
org $85AF87
    JSR.w Cell
org $98F815
    JSR.w CellY
org $85AF92
    CPX.w #$003D
org $85A566
    LDX.w #$000A            ; ten menu pages, with or without the cheat for hidden teams
org $85A572
    LDX.w #$000A
org $85AC8F
    BIT.w #$0AFC            ; short league and short tournament: all ten pages (championship and cup keep their six)
