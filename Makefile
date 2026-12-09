#!/usr/bin/make
# -*- indent-tabs-mode: t; -*-

dnames = $(wildcard $(addsuffix /Instances/*,Upright))
fnames = $(addsuffix .otf,$(addprefix /SourceArabicSans-,$(notdir $(dnames))))
wholenames = $(join $(dnames),$(fnames))
out_pat = -name \*.[ot]tf

all: $(wholenames)

clean:
	find Upright/Instances $(out_pat) -delete

.PHONY: all clean

.SECONDEXPANSION:
%.otf: $$(shell find $$(@D) ! $(out_pat))
	cd $(@D) && makeotf -f font.ufo -r -gs -omitMacNames
