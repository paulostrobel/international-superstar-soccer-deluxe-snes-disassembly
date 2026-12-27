; A photo shaking on a black screen, between the DOX screen and the team picture.
; Fades in, shakes for three seconds, fades out. Runs before the game sets up video and keeps its
; few variables on the stack. A button pressed anew skips it.
; Build: build_photo.sh. The addresses below are also used by photo.py, which makes the data.
lorom

!Hold = 180		; frames at full brightness
!FadeStep = 2		; frames per brightness step
!Fade = (15*!FadeStep)
!Last = (!Fade+!Hold+!Fade)	; the photo is black again at this frame

PhotoPalette = $C28300	; 256 colours
PhotoMap = $C28500
PhotoShake = $C28D00	; 64 frames: horizontal and vertical scroll, one word each
PhotoTiles = $C29000	; $7000 bytes here, the other $2000 in the next bank
PhotoTiles2 = $C38000

; variables, as offsets from the stack pointer
!frame = $01		; word
!bright = $03		; byte
!ready = $04		; byte, 1 once all buttons are up

macro DMA(from, size)
	LDX.w #<from>
	STX $4302
	LDA.b #<from>>>16
	STA $4304
	LDX.w #<size>
	STX $4305
	LDA #$01
	STA $420B
endmacro

org $C28000
PhotoScreen:
	PHP
	REP #$30
	PHA
	PHX
	PHY
	PHB
	LDA #$0000
	PHA			; ready, brightness
	PHA			; frame
	SEP #$20
	PHA			; A is 0: bank $C2 does not see the video registers
	PLB
	STZ $4200
	LDA #$80
	STA $2100
	LDA #$03
	STA $2105		; mode 3: background 1 has 256 colours
	STZ $2106
	LDA #$78
	STA $2107		; map at word $7800
	STZ $210B		; tiles at word $0000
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

	LDA #$80
	STA $2115
	LDX #$1801		; to VRAM, two bytes at a time
	STX $4300
	LDX #$0000
	STX $2116
	%DMA(PhotoTiles, $7000)
	%DMA(PhotoTiles2, $2000)
	LDX #$7800
	STX $2116
	%DMA(PhotoMap, $0800)
	LDX #$2200		; to the colours
	STX $4300
	STZ $2121
	%DMA(PhotoPalette, $0200)

.loop
-	LDA $4212		; wait for the next vertical blank
	BMI -
-	LDA $4212
	BPL -
	REP #$20
	LDA !frame,s
	AND #$003F
	ASL
	ASL
	TAX
	SEP #$20
	LDA.l PhotoShake,x
	STA $210D
	LDA.l PhotoShake+1,x
	STA $210D
	LDA.l PhotoShake+2,x
	STA $210E
	LDA.l PhotoShake+3,x
	STA $210E
	LDA !bright,s
	STA $2100

	LDA #$01		; read controller 1
	STA $4016
	STZ $4016
	LDX #$000C		; the 12 real buttons
-	LDA $4016
	LSR
	BCS .pressed
	DEX
	BNE -
	LDA #$01
	STA !ready,s
.next
	REP #$21
	LDA !frame,s
	ADC #$0001
	STA !frame,s
	CMP.w #!Last+1
	BCS .done
	CMP.w #!Fade
	BCC .rising
	CMP.w #!Fade+!Hold
	BCC .full
	LDA.w #!Last		; falling: frames left
	SEC
	SBC !frame,s
.rising
	LSR			; divide by FadeStep
	BRA .set
.full
	LDA #$000F
.set
	SEP #$20
	STA !bright,s
	BRA .loop

.pressed
	LDA !ready,s
	BEQ .next
	REP #$20		; go to the point of the fade-out that has this brightness
	LDA !frame,s
	CMP.w #!Fade+!Hold
	BCS .next
	LDA !bright,s
	AND #$000F
	ASL			; times FadeStep
	EOR #$FFFF
	SEC
	ADC.w #!Last
	STA !frame,s
	BRA .next

.done
	SEP #$20
	LDA #$80
	STA $2100
	REP #$30
	PLA
	PLA
	PLB
	PLY
	PLX
	PLA
	PLP
	JML $808640		; photo.py changes this to the screen that follows
PhotoScreenEnd:
assert !FadeStep == 2
assert pc() <= $C28300
