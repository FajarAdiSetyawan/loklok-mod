#!/system/bin/sh
# Memory dump without awk strtonum: parse maps in shell. Usage: memdump.sh <pid>
PID=$1
OUT=/data/local/tmp/memdump
mkdir -p $OUT
rm -f $OUT/region_*.bin $OUT/regions.txt
# emit "start end" for writable regions >= 4096 and <= 100MB using pure shell hex math
while IFS= read -r line; do
  range=${line%% *}
  perms=${line#* }
  perms=${perms%% *}
  case "$perms" in rw*) ;; *) continue ;; esac
  s=0x${range%%-*}; e=0x${range##*-}
  size=$(( e - s ))
  [ $size -lt 4096 ] && continue
  [ $size -gt 104857600 ] && continue
  echo "$s $e" >> $OUT/regions.txt
done < /proc/$PID/maps

n=0
while read s e; do
  n=$((n+1))
  f=$OUT/region_${s}_${e}.bin
  count=$(( (e - s) / 4096 ))
  dd if=/proc/$PID/mem of=$f ibs=4096 obs=4096 skip=$(( s / 4096 )) count=$count 2>/dev/null
done < $OUT/regions.txt
echo "dumped $n regions" > $OUT/status
