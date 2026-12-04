#!/system/bin/sh
PID=$1
OUT=/data/local/tmp/membig
mkdir -p $OUT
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
    CHUNK=$(dd if=/proc/$PID/mem bs=4096 skip=$(( off / 4096 )) count=$cnt 2>/dev/null | tr -d '\0')
    case "$CHUNK" in
      *VIP*benefit*) echo "HIT16 region $range off $off" >> $OUT/hits16.txt ;;
    esac
    off=$(( off + cnt * 4096 ))
  done
done < /proc/$PID/maps
echo done16 > $OUT/status16
