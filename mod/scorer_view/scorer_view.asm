; After a goal replay, show the shot again through the scorer's eyes.
; Build with build.sh. Tables and the ball drawings come from make_tables.py.
;
; The game has a complete but unused mode $11 that loads the penalty shoot-out
; background for the current stadium. The end of a replay that shows a goal is
; sent there, this file adds the ball and the goalkeeper, and then the game goes
; on to the mode it had chosen. Everything runs inside the game's own frame loop.
lorom

; survives from the replay to the end of the scene ($7F7800-$7F7FFF is free then)
!Next    = $7F7F00              ; mode to continue with
!Inside  = $7F7F02              ; 1 while the ball is in a goal
!GoalV   = $7F7F04              ; where it crossed the line: across the pitch,
!GoalH   = $7F7F06              ; height,
!GoalSide = $7F7F08             ; and which goal (0 = left, 1 = right)
!KeeperPal = $7F7F0A            ; sprite palette of the beaten goalkeeper
!OldE4 = $7F7F0C
; low RAM, cleared by mode $11 and put back afterwards
!V = $1560
!Time = !V+0
!TargetX = !V+2                 ; distance from the middle of the goal
!TargetSign = !V+4              ; 0 = right, $FFFF = left
!TargetY = !V+6
!KeepSign = !V+8
!Reach = !V+10
!Rise = !V+12
!X = !V+14
!Y = !V+16
!Tmp = !V+18
!Tmp2 = !V+20
!Slot = !V+22                   ; address of the next sprite in the buffer
!Count = !V+24
!Attr = !V+26
!Pose = !V+28
!Skip = !V+30
!Loaded = !V+32

!Length = $12A2                 ; the pitch of this stadium, set by the game
!HalfWidth = $12D8
!HalfLength = $12F2
!GoalMiddle = 512               ; across, the same in every stadium (posts at +-48)
!Kick = 45                      ; frames before the shot
!DiveAt = !Kick+9
!Out = !Kick+!FlightFrames+75   ; start of the fade
!End = !Out+34

org $80B2BD
    JSL Scene                   ; was JSL $A4A8B5 (mode $11)
org $80B2C2
    JSL Replay                  ; was JSL $8BAB42 (mode $13, replay)

org $82FFF2                     ; asset list for the game's unpacker: goalkeeper poses to $7F0000
PoseList:
    dw $0001
    dl $7F0000,$9EBBD8
    dw $FFFF

org $A2B4C5
incsrc ball.asm
assert pc() <= $A2C037

org $A7891B
incsrc tables.asm

; ---- every frame of a replay ----
Replay:
    LDA $72
    CMP #$0004
    BCS +
    LDA #$0000                  ; replay is starting
    STA.l !Inside
+   JSL $8BAB42
    LDA $70
    CMP #$0013
    BNE .over
    LDA $72
    CMP #$0006
    BNE .done
    LDA $0408                   ; the pitch is drawn slanted: across = Y, along = X - Y
    CLC
    ADC $13C0
    SEC
    SBC $040C
    SEC
    SBC $13D0
    CLC
    ADC.w #352
    SEC
    SBC.w !HalfWidth
    STA $00                     ; 0 = left goal line
    LDY #$0001
    SEC
    SBC.w !Length
    BPL .in
    DEY
    LDA $00
    BMI .in
    LDA #$0000
    STA.l !Inside
.done
    RTL
.in
    LDA.l !Inside
    BNE .done
    LDA $040C
    CLC
    ADC $13D0
    STA.l !GoalV
    SEC                         ; over the line but outside the posts: no goal
    SBC.w #!GoalMiddle-54
    CMP.w #109
    BCS .done
    LDA #$0000
    SEC
    SBC $0410
    BPL +
    LDA #$0000
+   CMP.w #66
    BCS .done                   ; over the bar
    STA.l !GoalH
    TYA
    STA.l !GoalSide
    LDA #$0001
    STA.l !Inside
    RTL
.over
    LDA.l !Inside
    BEQ .done
    LDA $70
    STA.l !Next
    ; which goalkeeper stands in that half? first team = palette 4, second = 5
    LDY #$0000
    LDA $052A
    CMP.w !HalfLength
    BCC +
    INY
+   TYA
    CMP.l !GoalSide
    BEQ +
    LDA #$0002
    BRA ++
+   LDA #$0000
++  CLC
    ADC #$0038                  ; priority 3, palette 4, tiles $000-$0FF
    STA.l !KeeperPal
    JSR Save
    LDA #$0011
    JSL $80B2F8
    RTL

macro copy(from, frombank, to, tobank, size)
    LDX.w #<from>
    LDY.w #<to>
    LDA.w #<size>-1
    MVN <tobank>,<frombank>
endmacro
Save:
    PHB
    %copy($0400, $7E, $3000, $7F, $1900)
    %copy($1DA0, $7E, $4900, $7F, $0260)
    %copy($2C00, $7E, $4C00, $7F, $0400)
    %copy($3E00, $7E, $5000, $7F, $0200)
    %copy($FF80, $7F, $5200, $7F, $0060)
    PLB
    RTS
Restore:
    PHB
    %copy($3000, $7F, $0400, $7E, $1900)
    %copy($4900, $7F, $1DA0, $7E, $0060)
    %copy($49A4, $7F, $1E44, $7E, $01BC)
    %copy($4C00, $7F, $2C00, $7E, $0400)
    %copy($5000, $7F, $3E00, $7E, $0200)
    %copy($5200, $7F, $FF80, $7F, $0060)
    PLB
    RTS

; ---- every frame of mode $11 ----
Scene:
    LDA $72
    BNE .loaded
    JSL $809F13                 ; the game's first step, without its reset of the stadium ($86)
    STZ $1EA0
    INC $72
    JSL $A4A8DC
    RTL
.loaded
    CMP #$0003
    BEQ .load
    CMP #$0004
    BEQ .run
    JSL $A4A8B5
    RTL
.load                           ; screen still black
    LDA $0100                   ; wait until the unpacker is idle
    ORA $0130
    ORA $1F00
    BNE .wait
    LDA.w !Loaded
    BNE +
    INC.w !Loaded
    LDX.w #PoseList
    JSL $80B527
.wait
    RTL
+   JSR Upload
    JSR Setup
    LDA $E4
    STA.l !OldE4
    JSL $A4A8B5                 ; starts the fade-in, goes to state 4
    RTL
.run
    JSL $A4A8B5                 ; moving crowd
    LDA #$0001                  ; the game's sprite routine leaves the first 32 sprites
    STA $E4                     ; to us while $E4 is set and $76 is 2
    INC
    STA $76
    LDA $F8                     ; any button skips
    AND #$FFF0
    BEQ +
    LDA.w !Time
    CMP.w #!Out
    BCS +
    LDA.w #!Out
    STA.w !Time
    INC.w !Skip
+   LDA.w !Time
    CMP.w #!End
    BCS .leave
    CMP.w #!Out
    BNE +
    JSL $80A294                 ; fade out
    LDA.w !Time
+   CMP.w #!Kick
    BNE +
    LDY #$0019                  ; kick sound
    JSL $80D5D3
+   PHB
    PHK
    PLB
    JSR Draw
    PLB
    INC.w !Time
    RTL
.leave
    JSR Restore
    LDA.l !OldE4
    STA $E4
    LDA #$0000
    STA.l !Inside
    JSL $80A310                 ; send the palettes again
    LDA.l !Next
    JSL $80B2F8
    RTL

DrawAt:
assert pc() <= $A79057
org $A79247
; ---- video memory: ball, goalkeeper, clean caption layer ----
Upload:
    JSL $8082E0                 ; NMI and screen off
    PHB
    PHK
    PLB
    SEP #$20
    LDA #$80
    STA $2115
    REP #$20
    LDA #$6000                  ; sprite tiles start here
    STA $2116
    LDX #$0000
.tile
    LDY #$0008                  ; two bit planes from the drawing, two empty
-   LDA.l BallGfx,x
    STA $2118
    INX
    INX
    DEY
    BNE -
    LDY #$0008
-   STZ $2118
    DEY
    BNE -
    CPX.w #!BallTiles*16
    BNE .tile
    LDX #$0000                  ; the keeper's tiles follow
    LDY.w #!Pieces
.piece
    LDA #$1801
    STA $4300
    LDA.l PieceSource,x
    STA $4302
    LDA #$0020
    STA $4305
    SEP #$20
    LDA.l PieceSource+2,x
    STA $4304
    LDA #$01
    STA $420B
    REP #$20
    INX
    INX
    INX
    DEY
    BNE .piece
    LDA #$5000                  ; caption tile 0: empty
    STA $2116
    LDX #$0008
-   STZ $2118
    DEX
    BNE -
    LDA #$5800                  ; keep only the REPLAY caption (columns 1-6 of rows 1 and 2)
    STA $2116
    LDX #$0020
-   STZ $2118
    DEX
    BNE -
    LDX #$0000
.row
    STZ $2118
    LDY #$0006
-   LDA CaptionTiles,x
    STA $2118
    INX
    INX
    DEY
    BNE -
    LDY #$0019
-   STZ $2118
    DEY
    BNE -
    CPX #$0018
    BNE .row
    LDX.w #29*32
-   STZ $2118
    DEX
    BNE -
    LDA.w #26*32                ; the shoot-out's score lines in layer 1
    STA $2116
    LDX #$0020
-   STZ $2118
    DEX
    BNE -
    PLB
    ; ball colours in sprite palette 0; no colour effects left over from the replay
    LDX #$0006
-   LDA.l BallColours,x
    STA.l $7E2D00,x
    LDA.l BoardColours,x
    STA.l $7E2C00,x
    DEX
    DEX
    BPL -
    JSL $80A310
    STZ $1EDC
    STZ $1EDE
    STZ $13E0
    STZ $13F0
    JSL $8082F2                 ; NMI on again
    RTS
CaptionTiles:
    dw $25A5,$25A6,$25A7,$25A8,$25A9,$25AA
    dw $25AB,$25AC,$25AD,$25AC,$25AE,$25AF
BoardColours:
    dw $0000,$7FFF,$7336,$1043  ; as in the shoot-out
BallColours:
    dw $0000,$1084,$7FFF,$5AF7

; ---- turn the recorded goal into this view ----
Setup:
    STZ.w !Time
    STZ.w !Skip
    LDA.l !GoalV
    SEC
    SBC.w #!GoalMiddle
    STA.w !Tmp
    LDA.l !GoalSide
    BNE +
    LDA #$0000                  ; at the left goal the scorer looks the other way
    SEC
    SBC.w !Tmp
    STA.w !Tmp
+   STZ.w !TargetSign
    LDA.w !Tmp
    BPL +
    DEC.w !TargetSign
    EOR #$FFFF
    INC
+   ASL                         ; the goal is about twice as wide here
    CMP.w #88
    BCC +
    LDA.w #88
+   STA.w !TargetX
    LDA.l !GoalH
    LSR
    LSR
    LSR
    CLC
    ADC.l !GoalH
    STA.w !Tmp
    LDA.w #87
    SEC
    SBC.w !Tmp
    CMP.w #36
    BPL +
    LDA.w #36
+   STA.w !TargetY
    LDA.w #87                   ; the keeper jumps up to half as high as the ball
    SEC
    SBC.w !TargetY
    LSR
    CMP.w #22
    BCC +
    LDA.w #22
+   STA.w !Rise
    ; he dives to the ball and just misses it; a ball down the middle sends him the wrong way
    LDA.w !TargetSign
    LDX.w !TargetX
    CPX.w #26
    BCS +
    EOR #$FFFF
+   STA.w !KeepSign
    LDA.w #30
    CPX.w #26
    BCC ++
    TXA
    SEC
    SBC.w #34
    BPL +
    LDA #$0000
+   CMP.w #40
    BCC ++
    LDA.w #40
++  STA.w !Reach
    RTS

; A = A * X / 256 (both below 256)
Scale:
    SEP #$20
    STA $4202
    TXA
    STA $4203
    NOP
    NOP
    NOP
    NOP
    REP #$20
    LDA $4216
    XBA
    AND #$00FF
    RTS

assert pc() <= $A796B1
org DrawAt
; ---- one frame of sprites ----
Draw:
    LDX #$007E                  ; 32 empty sprites
    LDA #$F0F0
-   STA $0360,x
    DEX
    DEX
    BPL -
    LDA #$AAAA                  ; the first ten are 16x16
    STA $03E0
    LDA #$000A
    STA $03E2
    STZ $03E4
    STZ $03E6
    LDA #$03DC
    STA.w !Slot
    ; ball: how far along?
    LDA.w !Time
    SEC
    SBC.w #!Kick
    BPL +
    LDA #$0000
+   STA.w !Count                ; frames since the kick
    CMP.w #!FlightFrames
    BCC +
    LDA.w #!FlightFrames-1
+   TAY
    LDA FlightWeight,y
    AND #$00FF
    TAX
    LDA.w !TargetX
    JSR Scale
    EOR.w !TargetSign
    SEC
    SBC.w !TargetSign
    CLC
    ADC.w #128
    STA.w !X
    LDA FlightWeight,y
    AND #$00FF
    TAX
    LDA.w #204
    SEC
    SBC.w !TargetY
    JSR Scale
    STA.w !Tmp
    LDA FlightArc,y
    AND #$00FF
    CLC
    ADC.w !Tmp
    EOR #$FFFF
    INC
    CLC
    ADC.w #204
    STA.w !Y
    ; in the net the ball drops to the ground
    LDA.w !Count
    SEC
    SBC.w #!FlightFrames
    BMI ++
    CMP.w #20
    BCC +
    LDA.w #20
+   JSR Square          ; time squared
    CLC
    ADC.w !Y
    CMP.w #87
    BCC +
    LDA.w #87
+   STA.w !Y
++  LDA FlightSize,y
    AND #$00FF
    PHA
    CMP #$0004                  ; shadow on the grass once the ball is well away
    BCC .noshadow
    LDA FlightWeight,y
    AND #$00FF
    TAX
    LDA.w #228-91
    JSR Scale
    EOR #$FFFF
    CLC
    ADC.w #228-7
    TAX
    LDA.w !X
    PHA
    LDA.w !Y
    PHA
    STX.w !Y
    LDA.w !X
    SEC
    SBC.w #8
    STA.w !X
    LDA #$0030
    STA.w !Attr
    LDA #$03B8
    STA.w !Slot
    LDA.w #!Shadow
    JSR Put
    LDA #$03DC
    STA.w !Slot
    PLA
    STA.w !Y
    PLA
    STA.w !X
.noshadow
    PLY
    JSR DrawBall
    JSR DrawKeeper
    RTS

; A = A * A / 8
Square:
    SEP #$20
    STA $4202
    STA $4203
    NOP
    NOP
    NOP
    NOP
    REP #$20
    LDA $4216
    LSR
    LSR
    LSR
    RTS

DrawBall:                       ; Y = size, !X !Y = middle
    LDA BallFirst,y
    AND #$00FF
    STA.w !Tmp                  ; next cell
    LDA BallCells,y
    AND #$00FF
    STA.w !Tmp2
    ASL
    ASL
    ASL
    STA.w !Count
    LDA.w !X
    SEC
    SBC.w !Count
    STA.w !X
    LDA.w !Y
    SEC
    SBC.w !Count
    STA.w !Y
    LDA #$0030                  ; priority 3, palette 0
    STA.w !Attr
    LDY.w !Tmp2                 ; rows
.row
    PHY
    LDA.w !X
    PHA
    LDY.w !Tmp2
.cell
    LDX.w !Tmp
    LDA CellTile,x
    JSR Put
    INC.w !Tmp
    LDA.w !X
    CLC
    ADC.w #16
    STA.w !X
    DEY
    BNE .cell
    PLA
    STA.w !X
    LDA.w !Y
    CLC
    ADC.w #16
    STA.w !Y
    PLY
    DEY
    BNE .row
    LDA #$03B4                  ; small sprites start at number 10
    STA.w !Slot
    RTS

Put:                            ; A = tile; uses !X !Y !Attr
    PHX
    LDX.w !Slot
    SEP #$20
    STA $0001,x
    LDA.w !Attr
    STA $0000,x
    LDA.w !Y
    STA $0002,x
    LDA.w !X
    STA $0003,x
    REP #$20
    DEX
    DEX
    DEX
    DEX
    STX.w !Slot
    PLX
    RTS

DrawKeeper:
    STZ.w !Pose
    STZ.w !Tmp                  ; sideways
    STZ.w !Tmp2                 ; up
    LDA.w !Time
    SEC
    SBC.w #!DiveAt
    BMI .still
    CMP.w #!DiveFrames
    BCC +
    LDA.w #!DiveFrames-1
+   TAY
    LDA DivePose,y
    AND #$00FF
    STA.w !Pose
    LDA DiveReach,y
    AND #$00FF
    TAX
    LDA.w !Reach
    JSR Scale
    STA.w !Tmp
    LDA DiveRise,y
    AND #$00FF
    TAX
    LDA.w !Rise
    JSR Scale
    STA.w !Tmp2
.still
    LDX.w !Pose
    LDA PoseStart+1,x
    AND #$00FF
    STA.w !Count                ; end
    LDA PoseStart,x
    AND #$00FF
    TAY
    LDA.l !KeeperPal
    STA.w !Attr
    LDA.w !KeepSign
    BEQ .piece
    LDA.w !Attr
    ORA #$0040                  ; mirrored
    STA.w !Attr
.piece
    LDA PieceX,y
    AND #$00FF
    CMP #$0080
    BCC +
    ORA #$FF00
+   CLC
    ADC.w !Tmp
    LDX.w !KeepSign
    BEQ +
    EOR #$FFFF                  ; -x - 8
    INC
    SEC
    SBC.w #8
+   CLC
    ADC.w #128
    STA.w !X
    LDA PieceY,y
    AND #$00FF
    SEC
    SBC.w !Tmp2
    STA.w !Y
    TYA
    CLC
    ADC.w #!BallTiles
    JSR Put
    INY
    CPY.w !Count
    BNE .piece
    RTS
CodeEnd:
print "code and tables end at $",hex(CodeEnd)
assert pc() <= $A79057
