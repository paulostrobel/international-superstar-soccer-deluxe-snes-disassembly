; "DOX" flashing black and white at power-on, before the Konami logo.
; Runs before the game sets up video, uses no RAM, then continues with the
; start-up routine it replaced. Any button skips it.
; Build: python3 make_logo.py && asar --no-title-check --fix-checksum=off dox_intro.asm out.sfc
lorom

!Frames = 30		; frames per colour: 30 = one full flash a second. Keep this at 10 or
			; more: faster than 3 flashes a second can trigger seizures.
!Phases = 10		; colour changes before the game continues (10 x 30 frames = 5 seconds)

!LogoW = 24		; logo size in tiles, as in make_logo.py
!LogoH = 8

org $9BF663
DoxIntro:
	PHP
	REP #$30
	PHA
	PHX
	PHY
	PHB
	PHK
	PLB
	SEP #$20
	STZ $4200
	LDA #$8F
	STA $2100
	STZ $2105		; mode 0
	STZ $2106
	LDA #$04
	STA $2107		; tilemap at word $0400
	STZ $210B		; tiles at word $0000
	STZ $210D
	STZ $210D
	STZ $210E
	STZ $210E
	STZ $2123
	STZ $2124
	STZ $2125
	STZ $212D
	STZ $212E
	STZ $212F
	STZ $2130
	STZ $2131
	STZ $2133
	LDA #$01
	STA $212C		; background 1 only

	LDA #$80		; clear tiles and tilemap
	STA $2115
	REP #$20
	STZ $2116
	LDX #$0800
-	STZ $2118
	DEX
	BNE -

	SEP #$20		; tiles: one bit per pixel, so write only the low bytes
	STZ $2115
	LDX #$0000
	STX $2116
-	LDA LogoTiles,x
	STA $2118
	INX
	CPX.w #LogoTilesEnd-LogoTiles
	BNE -

	; one row at a time, centred on the screen
	LDX #$0000
	LDY.w #$0400+((28-!LogoH)/2*32)+((32-!LogoW)/2)
.row
	STY $2116
	LDA.b #!LogoW
	XBA			; keep the column counter in the high half of A
-	LDA LogoMap,x
	STA $2118
	INX
	XBA
	DEC
	BEQ .rowdone
	XBA
	BRA -
.rowdone
	REP #$21
	TYA
	ADC #$0020
	TAY
	SEP #$20
	CPX.w #!LogoW*!LogoH
	BNE .row

	LDY.w #!Phases
.phase
	JSR WaitVBlank
	STZ $2121
	TYA
	LSR
	BCS .inverted
	JSR Black
	JSR White
	BRA .show
.inverted
	JSR White
	JSR Black
.show
	LDA #$0F
	STA $2100
	LDX.w #!Frames
.frame
	JSR WaitVBlank
	LDA #$01		; read controller 1
	STA $4016
	STZ $4016
	PHX
	LDX #$000C		; the 12 real buttons
-	LDA $4016
	LSR
	BCS .pressed
	DEX
	BNE -
	PLX
	DEX
	BNE .frame
	DEY
	BNE .phase
	BRA .done
.pressed
	PLX
.done
	JSR WaitVBlank
	LDA #$80
	STA $2100
	REP #$30
	PLB
	PLY
	PLX
	PLA
	PLP
	JML $808640		; the routine this replaced

White:
	LDA #$FF
	STA $2122
	LDA #$7F
	STA $2122
	RTS
Black:
	STZ $2122
	STZ $2122
	RTS
WaitVBlank:
-	LDA $4212
	BMI -
-	LDA $4212
	BPL -
	RTS

incsrc dox_logo.asm
DoxIntroEnd:
print "size ",dec(DoxIntroEnd-DoxIntro)
assert pc() <= $9BFE00
