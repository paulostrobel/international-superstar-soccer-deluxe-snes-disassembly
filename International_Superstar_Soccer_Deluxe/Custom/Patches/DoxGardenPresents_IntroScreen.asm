
; =============================================================================
; DoxGardenPresents_IntroScreen.asm
; =============================================================================
;
; Inserts a custom "DOX GARDEN PRESENTS" flashing screen into the intro
; cutscene, appearing immediately after the "WE LOVE SOCCER" spotlight
; animation ends (between original states 7 and 8).
;
; HOW IT WORKS
; ────────────
; The intro cutscene is driven by a numbered state machine indexed by the
; jump table at DATA_83E0EC in Routine_Macros_ISSD.asm.
;
; Original flow:  ... → state 7 (spotlight end) → state 8 (stadium scene)
; After patch:    ... → state 7 → state 25 (init screen)
;                                → state 26 (run flash anim)
;                                → state 8 (stadium, unchanged)
;
; States 0-24 are completely unchanged.  Two new states (25 and 26) are
; appended to the jump table, and only one instruction inside state 7's
; exit routine is changed (INC.w $19A0 → LDA/STA #25).
;
; PREREQUISITES
; ─────────────
; 1. Run the GIF-to-SNES conversion described in README.md section
;    "Adding a Custom Presents Screen to the Intro".
; 2. Place the output files before assembling:
;      Graphics/Compressed/GFX_Layer3_DoxGardenPresents.bin
;      Tilemaps/Compressed/TM_Layer3_DoxGardenPresents.bin
;
; ENABLING THIS PATCH
; ────────────────────
; In Custom/Asar_Patches_ISSD.asm, inside ISSD_InsertIntegratedPatches():
;
;   macro ISSD_InsertIntegratedPatches()
;       incsrc "../Custom/Patches/DoxGardenPresents_IntroScreen.asm"
;   endmacro
;
; Also set in RomMap/ROM_Map_ISSD_U.asm:
;   !Define_Global_ApplyAsarPatches = !TRUE
;
; =============================================================================


; =============================================================================
; CONFIGURATION — edit these to customise timing and colors
; =============================================================================

; Total duration of the screen in frames (60 fps).  180 = 3 seconds.
!DoxGarden_DisplayFrames   = $00B4

; Flash update interval in frames (must be a power-of-2 minus 1 for AND mask).
; $000F = every 16 frames (slow); $0007 = every 8 frames (fast)
!DoxGarden_FlashMask       = $000F

; State number for this screen's init state (must not conflict with any
; existing state — original states are 0-24; we use 25 and 26).
!DoxGarden_StateInit       = $0019   ; decimal 25
!DoxGarden_StateRun        = $001A   ; decimal 26
!DoxGarden_StateAfter      = $0008   ; original state 8 (stadium scene)


; =============================================================================
; PART 1 — EXTEND THE STATE MACHINE JUMP TABLE
; =============================================================================
; Append two new entries at the END of DATA_83E0EC.
; Search for "DATA_83E0EC" in Routine_Macros_ISSD.asm (~line 47727).
; Add the two lines marked with "<-- ADD" immediately after the last
; existing entry (dw CODE_83EACC):
;
;   DATA_83E0EC:
;       dw CODE_83E11E          ; state  0
;       ...                     ; states 1-23
;       dw CODE_83EAC1          ; state 23
;       dw CODE_83EACC          ; state 24  (original last entry)
;       dw CODE_DoxGardenPresents_Init  ; state 25  <-- ADD
;       dw CODE_DoxGardenPresents_Run   ; state 26  <-- ADD
;
; NOTE: Copy these dw lines into Routine_Macros_ISSD.asm directly — they
; cannot be placed in a separate patch file at the correct location unless
; you use the Asar "org" directive with the exact ROM address.


; =============================================================================
; PART 2 — REDIRECT STATE 7'S EXIT
; =============================================================================
; In Routine_Macros_ISSD.asm, find CODE_83E4D0 (~line 48184).
; Change the INC.w $19A0 at the end of that block to jump to state 25:
;
;   BEFORE (original code):
;       LDA.w $19A2
;       CMP.b $18
;       BNE.b CODE_83E4CF
;       INC.w $19A0          ; <-- advances 7→8
;       RTL
;
;   AFTER (patched code):
;       LDA.w $19A2
;       CMP.b $18
;       BNE.b CODE_83E4CF
;       LDA.w #!DoxGarden_StateInit   ; = $0019, jump to state 25
;       STA.w $19A0
;       RTL


; =============================================================================
; PART 3 — NEW STATE FUNCTIONS AND DATA
; =============================================================================
; Copy everything below this line into Routine_Macros_ISSD.asm, placed after
; CODE_83EACC (~line 48929), still inside the same bank macro.
; Then add the incbin lines for the two binary files near the other IntroCutscene
; data blocks in that bank.
; =============================================================================


; ─────────────────────────────────────────────────────────────────────────────
; State 25 — Init "DOX GARDEN PRESENTS" screen
;
; Reuses VRAM space from the now-finished spotlight scene:
;   Tiles   → VRAM $4000  (was GFX_Layer3_IntroCutscene_Spotlight)
;   Tilemap → VRAM $5400  (was TM_Layer3_IntroCutscene_Spotlight)
;
; This is safe because state 7 (the spotlight) has fully completed before
; we reach this state.
; ─────────────────────────────────────────────────────────────────────────────
CODE_DoxGardenPresents_Init:
    JSL.l CODE_808305                           ; fade to black / clear OAM
    JSL.l CODE_809F33                           ; reset PPU registers to defaults

    ; Upload tile graphics and tilemap to VRAM
    LDX.w #DATA_DoxGarden_VRAMTable
    JSL.l CODE_80B527

    ; Scroll Layer 3 to top-left corner
    STZ.w !RAM_ISSD_Global_Layer3XPosLo
    STZ.w !RAM_ISSD_Global_Layer3YPosLo

    ; Enable Layer 3 + sprites only (bit 2 = BG3, bit 4 = OBJ)
    LDA.w #$0014
    STA.w !RAM_ISSD_Global_MainScreenLayers

    ; Load the initial (fully-bright) palette via the palette upload script
    LDY.w #DATA_DoxGarden_PaletteScript
    JSL.l CODE_80A34A

    ; Initialise state counters
    LDA.w #!DoxGarden_DisplayFrames
    STA.w $19A4                                 ; display timer
    STZ.w $19A2                                 ; flash phase (0-3)

    INC.w $19A0                                 ; advance to state 26
    RTL


; ─────────────────────────────────────────────────────────────────────────────
; State 26 — Run flashing palette animation
;
; Every !DoxGarden_FlashMask+1 frames, advances the flash phase 0→1→2→3→0:
;   phase 0: bright (text fully visible)
;   phase 1: dim
;   phase 2: off  (text invisible)
;   phase 3: dim
;
; After !DoxGarden_DisplayFrames frames, blanks the screen and jumps directly
; to state !DoxGarden_StateAfter (the original stadium scene, state 8).
; ─────────────────────────────────────────────────────────────────────────────
CODE_DoxGardenPresents_Run:

    ; Check if it's time to update the flash color
    LDA.w $19A4
    AND.w #!DoxGarden_FlashMask
    BNE.b .noColorUpdate

    ; Advance flash phase: 0 → 1 → 2 → 3 → 0
    LDA.w $19A2
    INC
    AND.w #$0003
    STA.w $19A2
    ASL                                         ; ×2 = word index into color table
    TAY

    ; Write the new text color into the palette mirror (BG sub-palette 0, color 1)
    PHB
    PEA.w (!RAM_ISSD_Global_PaletteMirror&$FF0000)>>8
    PLB
    PLB
    LDA.w DATA_DoxGarden_FlashColors,y
    STA.w ISSD_Global_PaletteMirror[$01].LowByte    ; BG pal 0, color index 1
    PLB

    ; Push the palette mirror to CGRAM
    JSL.l CODE_80A310

.noColorUpdate:

    ; Count down the display timer
    DEC.w $19A4
    BNE.b .done

    ; Timer expired — blank screen, then jump to state 8 (stadium scene)
    LDA.w #$0000
    STA.w !RAM_ISSD_Global_MainScreenLayers
    LDA.w #!DoxGarden_StateAfter               ; = $0008
    STA.w $19A0

.done:
    RTL


; ─────────────────────────────────────────────────────────────────────────────
; VRAM Upload Table
;
; Format used by CODE_80B527:
;   dw $0000                    (header / flags word)
;   dw VRAM_ADDR : dl ROM_PTR  (one entry per data block)
;   db $FF                      (terminator)
; ─────────────────────────────────────────────────────────────────────────────
DATA_DoxGarden_VRAMTable:
    dw $0000
    dw $4000 : dl DATA_DoxGarden_Tiles      ; tile graphics  → VRAM $4000
    dw $5400 : dl DATA_DoxGarden_Tilemap    ; tilemap data   → VRAM $5400
    db $FF


; ─────────────────────────────────────────────────────────────────────────────
; Tile Graphics and Tilemap
;
; IMPORTANT: Place the converted files at the paths shown before building.
; See README.md "Adding a Custom Presents Screen" for the superfamiconv
; commands that generate these files from your PNG/GIF.
; ─────────────────────────────────────────────────────────────────────────────
DATA_DoxGarden_Tiles:
    incbin "Graphics/Compressed/GFX_Layer3_DoxGardenPresents.bin"
DATA_DoxGarden_TilesEnd:

DATA_DoxGarden_Tilemap:
    incbin "Tilemaps/Compressed/TM_Layer3_DoxGardenPresents.bin"
DATA_DoxGarden_TilemapEnd:


; ─────────────────────────────────────────────────────────────────────────────
; Flash Color Table  (BGR555 format: bbbbbgggggrrrrr)
;
; Four phases.  Edit these to match the color of your text.
; A few sample colors:
;   $7FFF = white      $001F = red        $03E0 = green      $7C00 = blue
;   $7FE0 = yellow     $7C1F = magenta    $03FF = cyan
; ─────────────────────────────────────────────────────────────────────────────
DATA_DoxGarden_FlashColors:
    dw $7FFF   ; phase 0 — bright white    (text fully visible)
    dw $318C   ; phase 1 — dim grey        (text fading)
    dw $0000   ; phase 2 — off / black     (text invisible)
    dw $318C   ; phase 3 — dim grey        (text returning)


; ─────────────────────────────────────────────────────────────────────────────
; Palette Script
;
; Loads DATA_DoxGarden_Palette into BG sub-palette 0 (CGRAM $00-$1F).
; Layer 3 tiles created by superfamiconv will reference palette 0 by default.
;
; The palette script opcodes mirror the macros used throughout the game.
; %ISSD_PalUploadScriptOp2A_BufferMultiplePalettes($01) = upload 1 palette group
; %ISSD_PalUploadOffsets($offset, label) = palette source and CGRAM destination
; %ISSD_PalUploadScriptOp12_UnknownOpcode() = end of script
; ─────────────────────────────────────────────────────────────────────────────
DATA_DoxGarden_PaletteScript:
    %ISSD_PalUploadScriptOp2A_BufferMultiplePalettes($01)
        %ISSD_PalUploadOffsets($01, DATA_DoxGarden_Palette)
    %ISSD_PalUploadScriptOp12_UnknownOpcode()


; ─────────────────────────────────────────────────────────────────────────────
; Palette Data — 16 BGR555 colors for BG sub-palette 0
;
; Color 0 MUST be $0000 (transparent — required by SNES hardware).
; Color 1 = foreground text color (cycled by the flash animation above).
; Colors 2-15 = background; set to $0000 for solid black.
;
; After running superfamiconv, copy the palette it generated from
; Palettes/PAL_Layer3_DoxGardenPresents.tpl here (bytes 2-31, skipping the
; .tpl header), converting each 2-byte BGR555 entry to a "dw" below.
; ─────────────────────────────────────────────────────────────────────────────
DATA_DoxGarden_Palette:
    dw $0000   ; color  0 — transparent  (DO NOT CHANGE)
    dw $7FFF   ; color  1 — text (white) — replace with your text color
    dw $0000   ; color  2 — background
    dw $0000   ; color  3
    dw $0000   ; color  4
    dw $0000   ; color  5
    dw $0000   ; color  6
    dw $0000   ; color  7
    dw $0000   ; color  8
    dw $0000   ; color  9
    dw $0000   ; color 10
    dw $0000   ; color 11
    dw $0000   ; color 12
    dw $0000   ; color 13
    dw $0000   ; color 14
    dw $0000   ; color 15


; =============================================================================
; END OF PATCH
; =============================================================================
;
; QUICK CHECKLIST
; ───────────────
; [ ] GFX_Layer3_DoxGardenPresents.bin created and placed
; [ ] TM_Layer3_DoxGardenPresents.bin created and placed
; [ ] DATA_DoxGarden_Palette updated with colors from superfamiconv output
; [ ] DATA_83E0EC extended with 2 new dw entries (Part 1 above)
; [ ] CODE_83E4D0 INC.w $19A0 replaced with LDA/STA (Part 2 above)
; [ ] This file's code block pasted into Routine_Macros_ISSD.asm (Part 3)
; [ ] !Define_Global_ApplyAsarPatches = !TRUE (if using patch file method)
; [ ] Built with Assemble_ISSD.bat and tested in emulator
