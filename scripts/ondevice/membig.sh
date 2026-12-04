#!/system/bin/sh
PID=$1
OUT=/data/local/tmp/membig
mkdir -p $OUT
# stream-search /proc/PID/mem for the needle using dd chunked reads over big regions
# simpler: dd each rw region fully but write matches only: use toybox grep on binary via stdin
while IFS= read -r line; do
  range=${line%% *}
  perms=${line#* }
  perms=${perms%% *}
  case "$perms" in rw*) ;; *) continue ;; esac
  s=0x${range%%-*}; e=0x${range##*-}
  size=$(( e - s ))
  [ $size -lt 4096 ] && continue
  # read region in 8MB chunks with dd, grep each chunk
  off=$s
  while [ $off -lt $e ]; do
    cnt=2048
    rem=$(( (e - off) / 4096 ))
    [ $rem -lt $cnt ] && cnt=$rem
    [ $cnt -le 0 ] && break
    dd if=/proc/$PID/mem bs=4096 skip=$(( off / 4096 )) count=$cnt 2>/dev/null | grep -a -c "VIP benefit" > /dev/null 2>&1 && echo "HIT region $range off $off" >> $OUT/hits.txt
    off=$(( off + cnt * 4096 ))
  done
done < /proc/$PID/maps
echo done > $OUT/status
