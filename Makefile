BUILDDIR = build
TOOLS    = tools

SOURCES = src/app.c \
          src/seq/clock.c \
          src/seq/engine.c \
          src/seq/store.c \
          src/seq/ui.c

INCLUDES = -I. -Iinclude -Isrc
LIB      = lib/launchpad_pro.a
LDSCRIPT = stm32_flash.ld

OBJECTS = $(addprefix $(BUILDDIR)/, $(addsuffix .o, $(basename $(SOURCES))))
DEPENDS = $(OBJECTS:.o=.d)

ELF = $(BUILDDIR)/launchstep.elf
HEX = $(BUILDDIR)/launchstep.hex
SYX = $(BUILDDIR)/launchstep.syx

CC      = arm-none-eabi-gcc
LD      = arm-none-eabi-gcc
OBJCOPY = arm-none-eabi-objcopy
SIZE    = arm-none-eabi-size
PYTHON  = python3

CFLAGS = -Os -Wall -Wextra $(INCLUDES) \
         -D_STM32F103RBT6_ -D_STM3x_ -D_STM32x_ \
         -mthumb -mcpu=cortex-m3 -fsigned-char \
         -DSTM32F10X_MD -DUSE_STDPERIPH_DRIVER -DHSE_VALUE=6000000UL \
         -DCMSIS -DUSE_GLOBAL_CONFIG -ffunction-sections -std=c99 -mlittle-endian

LDFLAGS = -T$(LDSCRIPT) -u _start -u _Minimum_Stack_Size \
          -mcpu=cortex-m3 -mthumb -specs=nano.specs -specs=nosys.specs \
          -nostdlib -Wl,-static -N -nostartfiles -Wl,--gc-sections

.PHONY: all clean

all: $(SYX)

$(SYX): $(HEX) $(TOOLS)/hextosyx.py
	$(PYTHON) $(TOOLS)/hextosyx.py $(HEX) $(SYX)

$(HEX): $(ELF)
	$(OBJCOPY) -O ihex $< $@

$(ELF): $(OBJECTS) $(LIB) $(LDSCRIPT)
	$(LD) $(LDFLAGS) -o $@ $(OBJECTS) $(LIB)
	$(SIZE) $@

-include $(DEPENDS)

$(BUILDDIR)/%.o: %.c
	@mkdir -p $(dir $@)
	$(CC) -c $(CFLAGS) -MMD -o $@ $<

clean:
	rm -rf $(BUILDDIR)
