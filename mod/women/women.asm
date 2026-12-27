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
Rates:    skip 18           ; strength in matches between computer teams
Clubs:    skip 18           ; men's team whose close-up pictures are used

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

; ---- the two long competitions, for the women's teams only ----
; cup ("World Series"): 18 teams, 17 rounds. Its tables hold a team at id - $56, so they look like the men's.
!Limits = $19F2             ; free work RAM: table size, teams, last round, last page, own place
!SchedAt = $F626            ; $8CDF6A - $8BE944: the women's fixtures, seen from the men's

Woman:                      ; carry set: the player's team is one of the new ones
    LDA.w $0DA0
    CMP.w #!First
    RTL
Limits:
    JSL Woman
    BCS .women
    LDA.w #$0048
    STA.w !Limits
    LDA.w #$0024
    STA.w !Limits+2
    LDA.w #$0023
    STA.w !Limits+4
    LDA.w #$0005
    BRA .page
.women
    LDA.w #$0024
    STA.w !Limits
    LDA.w #$0012
    STA.w !Limits+2
    LDA.w #$0011
    STA.w !Limits+4
    LDA.w #$0002
.page
    STA.w !Limits+6
    LDA.w $19A6
    CMP.w #!First
    BCC .own
    SBC.w #!First
.own
    STA.w !Limits+8
    RTL
Fixtures:                   ; before a page of fixtures and before the results of a round
    JSL Limits
    LDY.w #$0D00
    LDA.w $0DA4
    RTL
Ranking:                    ; before the table is sorted
    JSL Limits
    JML $8089B8
Row:                        ; place of a round in the list of fixtures; $1E = 0 or -1 (the round before)
    STA.b $1E
    JSL Woman
    LDA.l $7EDC24
    BCS .women
    JML $8B9687
.women
    ASL
    CLC
    ADC.w $1652
    CLC
    ADC.b $1E
    BPL .round
    CLC
    ADC.w #17
.round
    CMP.w #17
    BCC .found
    SBC.w #17
    BRA .round
.found
    ASL
    STA.b $1E
    ASL #3
    CLC
    ADC.b $1E
    CLC
    ADC.w #!SchedAt
    JML $8B96A9
Teams:                      ; the teams that take part
    JSL Woman
    LDA.w #$0000
    TAX
    BCS .women
    JML $8B95C9
.women
    LDA.w #!First
.next
    SEP #$20
    STA.l $7EDC00,x
    REP #$20
    INC #2
    INX
    CPX.w #18
    BCC .next
    LDA.w #$FFFF
.none
    STA.l $7EDC00,x
    INX #2
    CPX.w #$0024
    BCC .none
    RTL
Place:                      ; X = team id -> its place in the tables
    CPX.w #!First
    BCC .men
    PHA
    TXA
    SEC
    SBC.w #!First
    TAX
    PLA
.men
    RTL
Record:                     ; wins and losses
    JSL Place
    LDA.l $7EDC26,x
    RTL
Rank:
    JSL Place
    LDA.l $7EDD50,x
    RTL
Listed:                     ; Y = place in the tables -> team id in the sorted list
    JSL Woman
    TYA
    BCC .men
    CLC
    ADC.w #!First
.men
    STA.l $7EDD08,x
    RTL
Own:                        ; the player's team first among equals
    ORA.b $00
    CPX.w !Limits+8
    RTL
LastRound:                  ; carry set: the season's last round is next
    JSL Woman
    LDA.w $1652
    BCS .women
    CMP.w #$0022
    RTL
.women
    CMP.w #$0010
    RTL

Special:                    ; the extra match for the winner of both halves: the strongest other club
    JSL Woman
    BCS .women
    LDA.w #$0048
    BRA .set
.women
    LDA.w #!First
    CMP.w $0DA0
    BNE .set
    INC #2
.set
    STA.w $0EA0
    RTL

; championship: six groups of three, then the game's own knock-out of 16
Step:                       ; next stage; the women skip the second group stage
    LDA.w $1640
    INC
    CMP.w #$0002
    BNE .set
    JSL Woman
    LDA.w #$0002
    BCC .set
    LDA.w #$0005
.set
    STA.w $1640
    RTL
Groups:
    JSL Woman
    BCS .women
    LDA.l $81DA77,x
    AND.w #$0007
    RTL
.women
    LDA.w #$0006
    RTL
Slots: db 0,1,2, 6,7,8, 12,13,14, 18,19,20, 24,25,26, 30,31,32
Draw:
    JSL Woman
    BCS .women
    LDX.w $1658
    LDA.l $81DA7E,x
    JML $85B5D6
.women
    PHB
    PEA.w $8B8B
    PLB
    PLB
    LDX.w #$0011            ; put the 18 teams in their places
.fill
    JSR SlotOf
    TXA
    ASL
    CLC
    ADC.w #!First
    JSR Put
    DEX
    BPL .fill
    LDX.w #$0011            ; shuffle
.shuffle
    JSL $8583F3
    AND.w #$001F
    CMP.w #$0012
    BCS .shuffle
    JSR Swap
    DEX
    BPL .shuffle
    LDY.w #$0001            ; the player's team leads group A
    LDA.w $1E4E
    BPL .new
    LDY.w #$0003            ; password: the whole group is known
    BRA .known
.new
    LDA.w $1694
    AND.w #$FF00
    ORA.w $0DA0
    STA.w $1694
.known
    STY.b $04
    LDX.w #$0000
.place
    LDA.w $1694,x
    AND.w #$00FF
    STA.b $06
    LDY.w #$0011
.seek
    PHX
    TYX
    JSR SlotOf
    PLX
    LDA.b [$00]
    AND.w #$00FF
    CMP.b $06
    BEQ .swap
    DEY
    BPL .seek
    BRA .skip
.swap
    TYA
    JSR Swap
.skip
    INX
    CPX.b $04
    BCC .place
    STZ.w $165E
    JML $85B61D
SlotOf:                     ; X = 0-17 -> [$00] = place in the group list
    LDA.w #$007E
    STA.b $02
    LDA.l Slots,x
    AND.w #$00FF
    CLC
    ADC.w #$DC00
    STA.b $00
    RTS
Put:
    SEP #$20
    STA.b [$00]
    REP #$20
    RTS
Swap:                       ; places A and X
    PHX
    PHY
    PHA
    JSR SlotOf
    LDA.b [$00]
    TAY
    LDA.b $01,s
    TAX
    LDA.b $00
    STA.b $08
    LDA.b $02
    STA.b $0A
    JSR SlotOf
    LDA.b [$00]
    SEP #$20
    STA.b [$08]
    TYA
    STA.b [$00]
    REP #$20
    PLA
    PLY
    PLX
    RTS
Third:                      ; a third place can be enough (the men's rule is left alone)
    JSL Woman
    BCS .women
    LDA.w $1668
    CMP.w #$0002
    RTL
.women
    CLC
    RTL

; results of matches between computer teams
RateX:
    TXY
RateY:
    CPY.w #!First/2
    BCS .women
    LDA.b ($00),y
    AND.w #$00FF
    RTL
.women
    PHX
    TYX
    LDA.w $1656             ; a little different in every competition
    ASL #2
    STA.b $02
    ASL
    CLC
    ADC.b $02
    STA.b $02
    TXA
    EOR.b $02
    AND.w #$000F
    STA.b $02
    LDA.l Rates-(!First/2),x
    AND.w #$00FF
    CLC
    ADC.b $02
    PLX
    RTL

; team menu: page 7 (teams that cannot take part) is passed over in the long competitions
PageTurn:
    LDA.w $1648
    BIT.w #$0AFC
    BEQ .done
    LDA.b $42
    CMP.w #$0006
    BNE .done
    LDA.b $48
    BEQ .left
    INC.b $42
    BRA .done
.left
    DEC.b $42
.done
    JML $85804B
PageFirst:
    LDA.b $42
    CMP.w #$0006
    BNE .done
    STZ.b $42
    STZ.b $44
.done
    RTL

CloseUp:                    ; A = team: hair, skin and shirt of the close-ups (own goal, trophy)
    CMP.w #!First
    BCC .men
    PHX
    LSR
    TAX
    LDA.l Clubs-(!First/2),x
    AND.w #$00FF
    PLX
.men
    STA.b $18
    STY.b $1A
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
org $85AC94                 ; championship and cup: ten pages, but not the seventh
    JSL PageFirst
    NOP
org $85AD06
    JSL PageTurn
org $85AC8F
    BIT.w #$0AFC

; cup
org $8B95C5
    JML Teams
org $8B9681
    JML Row
    NOP #2
org $8B9ABD
    JSL Fixtures
    NOP #2
org $8B9F19
    JSL Ranking
org $8B96E1
    CMP.w !Limits+2
org $8B96F4
    CMP.w !Limits+2
org $8B96F9
    SBC.w !Limits+2
org $8B972F
    CMP.w !Limits+2
org $8B9750
    CMP.w !Limits+2
org $8B9755
    SBC.w !Limits+2
org $8B9A23
    CMP.w !Limits+2
org $8B9A32
    CMP.w !Limits+2
org $8B9CF8
    CMP.w !Limits+4
org $8B9DBA
    CMP.w !Limits+4
org $8B9D7F
    CMP.w !Limits+6
org $8B9F54
    CPX.w !Limits
org $8B9F7D
    CPX.w !Limits
org $8B9FAE
    CPX.w !Limits
org $8B9FBD
    CPX.w !Limits
org $8B9F6F
    CPY.w !Limits
org $8B9B06
    JSL Record
org $8B9B12
    JSL Record
org $8B9EF3
    JSL Record
org $85CD9E
    JSL Record
org $8B9ED7
    JSL Rank
org $8B9F74
    JSL Listed
    NOP
org $8B9F34
    JSL Own
    NOP
org $8BA29A
    JSL LastRound
    NOP #2
org $8BA27D
    JSL Special
    NOP #2

; championship
org $85B32D
    JSL Step
    NOP #3
org $85C04E
    JSL Groups
    NOP #2
org $85B5CF
    JML Draw
    NOP #3
org $85B7FA
    JSL Third
    NOP #2
org $85CCB4
    JSL RateX
    NOP #2
org $85CCBE
    TAY
    JSL RateY
    NOP
org $83F9BB                 ; passwords of the knock-out stages
    CMP.b #$7A
org $83F9E1
    CMP.b #$7A
org $8B9010
    JSL CloseUp
org $8B904A
    JSL CloseUp
org $8B9052
    JSL CloseUp
org $8B9078
    JSL CloseUp
