#!/system/bin/sh
PID=$1
OUT=/data/local/tmp/membig
while IFS= read -r line; do
  range=${line%% *}
  perms=${line#* }
  perms=${perms%% *}
  case "$perms" in rw*) ;; *) continue ;; esac
  s=0x${range%%-*}; e=0x${range##*-}
  size=$(( e - s ))
  [ $size -lt 4096 ] && continue
  off=$s
  while [ $off -lt $e ]; do
    cnt=2048
    rem=$(( (e - off) / 4096 ))
    [ $rem -lt $cnt ] && cnt=$rem
    [ $cnt -le 0 ] && break
    dd if=/proc/$PID/mem bs=4096 skip=$(( off / 4096 )) count=$cnt 2>/dev/null > $OUT/chunk.tmp
    if grep -aq "benefit" $OUT/chunk.tmp 2>/dev/null; then echo "HIT8 $range $off" >> $OUT/hits3.txt; fi
    tr -d '\000' < $OUT/chunk.tmp > $OUT/chunk16.tmp
    if grep -aq "benefit" $OUT/chunk16.tmp 2>/dev/null; then echo "HIT16 $range $off" >> $OUT/hits3.txt; fi
    rm -f $OUT/chunk.tmp $OUT/chunk16.tmp
    off=$(( off + cnt * 4096 ))
  done
  echo "region $range done" >> $OUT/progress.txt
done < /proc/$PID/maps
echo done3 > $OUT/status3
