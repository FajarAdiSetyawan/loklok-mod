#!/system/bin/sh
# Fast targeted dump: writable anon regions < 100MB, run ASAP after launch.
PID=$1
OUT=/data/local/tmp/memdump2
mkdir -p $OUT
rm -f $OUT/*.bin
while IFS= read -r line; do
  range=${line%% *}
  perms=${line#* }
  perms=${perms%% *}
  case "$perms" in rw*) ;; *) continue ;; esac
  s=0x${range%%-*}; e=0x${range##*-}
  size=$(( e - s ))
  [ $size -lt 4096 ] && continue
  [ $size -gt 104857600 ] && continue
  count=$(( size / 4096 ))
  dd if=/proc/$PID/mem of=$OUT/region_${range}.bin ibs=4096 obs=4096 skip=$(( s / 4096 )) count=$count 2>/dev/null
done < /proc/$PID/maps
echo done > $OUT/status
