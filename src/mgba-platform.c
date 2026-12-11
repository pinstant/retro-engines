/* SPDX-License-Identifier: MIT
 * mGBA's private memory-map abstraction needs ordinary data memory here.
 * It does not request executable pages or emulate POSIX mappings.
 */
#include <stdlib.h>
#include <mgba-util/memory.h>
void *anonymousMemoryMap(size_t size){return calloc(1,size);}
void mappedMemoryFree(void *memory,size_t size){(void)size;free(memory);}
