/* SPDX-License-Identifier: MIT
 * Original diagnostic cartridge: no manufacturer logo, firmware or game assets.
 * Mode 3 framebuffer, key input, square-wave PSG and battery SRAM writes.
 */
.syntax unified
.arm
.section .text
.global _start
_start:
    b start
    .space 156
    .ascii "PINSTANTTEST"
    .ascii "TEST"
    .ascii "00"
    .byte 0x96,0,0
    .space 7
    .byte 0,0,0,0
    .org 192
start:
    ldr r0, =0x04000000
    ldr r1, =0x0403
    strh r1, [r0]
    mov r1, #0x80
    strh r1, [r0, #0x84]
    ldr r1, =0x2277
    strh r1, [r0, #0x80]
    ldr r1, =0xf080
    strh r1, [r0, #0x68]
    ldr r1, =0x8400
    strh r1, [r0, #0x6c]
    mov r4, #0
frame:
    ldrh r1, [r0, #6]
    cmp r1, #160
    blo frame
visible:
    ldrh r1, [r0, #6]
    cmp r1, #160
    bhs visible
    add r4, r4, #1
    ldr r5, =0x0e000000
    strb r4, [r5]
    ldr r1, =0x04000130
    ldrh r1, [r1]
    tst r1, #0x10
    moveq r3, #0x03e0
    movne r3, #0x001f
    ldr r2, =0x06000000
    ldr r6, =38400
pixel:
    strh r3, [r2], #2
    subs r6, r6, #1
    bne pixel
    b frame
    .ltorg
