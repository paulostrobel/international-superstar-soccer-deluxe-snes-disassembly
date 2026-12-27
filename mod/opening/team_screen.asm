; The women's team picture after the DOX screen: fades in, stays three seconds, fades out.
; Runs before the game sets up video and uses no RAM. A button pressed anew skips it.
; Build: build.sh. The addresses below are also used by team.py.
lorom

!Hold = 180		; frames at full brightness
!FadeStep = 2		; frames per brightness step

TeamPalettes = $C08200		; palettes 0, 4, 5, 6, 7
StadiumPalettes = $C08300	; palettes 1-3
TeamMap = $C08400
StadiumMap = $C08C00
StadiumTiles = $C09400
TeamTiles = $C0A400

macro ToVRAM(to, from, size)
	LDX.w #<to>
	STX $2116
	LDX.w #<from>
	STX $4302
	LDX.w #<size>
	STX $4305
	LDA #$01
	STA $420B
endmacro

macro ToColours(to, from, size)
	LDA.b #<to>
	STA $2121
	LDX.w #<from>
	STX $4302
	LDX.w #<size>
	STX $4305
	LDA #$01
	STA $420B
endmacro

org $C08000
TeamScreen:
	PHP
	REP #$30
	PHA
	PHX
	PHY
	PHB
	SEP #$20
	LDA #$00		; bank $C0 does not see the video registers
	PHA
	PLB
	STZ $4200
	LDA #$80
	STA $2100
	LDA #$01
	STA $2105		; mode 1
	STZ $2106
	STZ $2107		; players: map at word $0000
	LDA #$04
	STA $2108		; stadium: map at word $0400
	LDA #$51
	STA $210B		; tiles at word $1000 (players) and $5000 (stadium)
	LDX #$0003
-	STZ $210D,x		; no scrolling, first line at the top
	STZ $210D,x
	DEX
	BPL -
	LDA #$FF
	STA $210E
	STA $210E
	STA $2110
	STA $2110
	STZ $2123
	STZ $2124
	STZ $2125
	STZ $212D
	STZ $212E
	STZ $212F
	STZ $2130
	STZ $2131
	STZ $2133
	LDA #$03
	STA $212C		; backgrounds 1 and 2

	LDA #$80
	STA $2115
	LDX #$1801		; to VRAM, two bytes at a time
	STX $4300
	LDA.b #TeamTiles>>16
	STA $4304
	%ToVRAM($0000, TeamMap, $0800)
	%ToVRAM($0400, StadiumMap, $0800)
	%ToVRAM($1000, TeamTiles, filesize("team_tiles.bin"))
	%ToVRAM($6000, StadiumTiles, $1000)
	LDX #$2200		; to the colours
	STX $4300
	%ToColours($00, TeamPalettes, $20)
	%ToColours($10, StadiumPalettes, $60)
	%ToColours($40, TeamPalettes+$20, $80)

	LDY #$0000		; becomes 1 once all buttons are up
	LDA #$00
.fadein
	XBA			; brightness waits in the high half of A
	LDX.w #!FadeStep
	JSR Wait
	BCS .fadeout
	XBA
	STA $2100
	INC
	CMP #$10
	BNE .fadein
	DEC
	XBA
	LDX.w #!Hold
	JSR Wait
.fadeout
	XBA
-	STA $2100
	XBA
	LDX.w #!FadeStep
	JSR WaitFrames
	XBA
	DEC
	BPL -
	LDA #$80
	STA $2100
	REP #$30
	PLB
	PLY
	PLX
	PLA
	PLP
	JML $808640		; the start-up routine the opening screens replaced

; Wait X frames. Carry set: a button was pressed. Keeps the high half of A.
Wait:
	JSR WaitVBlank
	LDA #$01
	STA $4016
	STZ $4016
	PHX
	LDX #$000C
-	LDA $4016
	LSR
	BCS .pressed
	DEX
	BNE -
	PLX
	LDY #$0001
.next
	DEX
	BNE Wait
	CLC
	RTS
.pressed
	PLX
	CPY #$0001
	BNE .next
	SEC
	RTS

WaitFrames:
	JSR WaitVBlank
	DEX
	BNE WaitFrames
	RTS

WaitVBlank:
-	LDA $4212
	BMI -
-	LDA $4212
	BPL -
	RTS
TeamScreenEnd:
assert pc() <= $C08200
