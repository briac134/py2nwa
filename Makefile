# Epsilon sample-app-c conventions (nwlink 0.0.16)
CC = arm-none-eabi-gcc
NWLINK ?= npx --yes -- nwlink@0.0.16
BUILD_DIR ?= .py2nwa-build
ICON ?= assets/icon.png
OUTPUT ?= output/app.nwa
CFLAGS := -std=c99 -Os -Wall -Wextra -ffunction-sections -fdata-sections
LDFLAGS := -Wl,--relocatable -nostartfiles --specs=nano.specs -Wl,-e,main -Wl,-u,eadk_app_name -Wl,-u,eadk_app_icon -Wl,-u,eadk_api_level -Wl,--gc-sections
.PHONY: build clean
build: $(OUTPUT)
$(BUILD_DIR)/main.o: $(BUILD_DIR)/main.c
	$(CC) $(CFLAGS) $(shell $(NWLINK) eadk-cflags) -c $< -o $@
$(BUILD_DIR)/icon.o: $(ICON)
	mkdir -p $(BUILD_DIR)
	$(NWLINK) png-icon-o $< $@
$(OUTPUT): $(BUILD_DIR)/main.o $(BUILD_DIR)/icon.o
	mkdir -p $(dir $@)
	$(CC) $(CFLAGS) $(shell $(NWLINK) eadk-cflags) $(LDFLAGS) $^ -o $@
clean:
	rm -rf $(BUILD_DIR) output
