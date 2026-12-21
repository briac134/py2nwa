#!/bin/sh
set -eu
missing=0
for tool in python3 make arm-none-eabi-gcc node npx; do
  if command -v "$tool" >/dev/null 2>&1; then printf '%-20s %s\n' "$tool" "$(command -v "$tool")"; else printf 'MISSING              %s\n' "$tool"; missing=1; fi
done
if [ "$missing" -ne 0 ]; then
  echo 'Install missing dependencies using your OS package manager; see README.md.' >&2
  exit 1
fi
python3 --version
node --version
arm-none-eabi-gcc --version | head -n 1
# Verify npm-run nwlink's EADK flags are obtainable, without building an app.
npx --yes -- nwlink@0.0.16 eadk-cflags
