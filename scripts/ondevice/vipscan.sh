#!/system/bin/sh
PID=$1
OUT=/data/local/tmp/vipscan
mkdir -p $OUT
S=$((0x02000000)); E=$((0x42000000))
CH=4096
off=$S
while [ $off -lt $E ]; do
  cnt=2048
  rem=$(( (E - off) / CH ))
  [ $rem -lt $cnt ] && cnt=$rem
  [ $cnt -le 0 ] && break
  dd if=/proc/$PID/mem ibs=$CH skip=$(( off / CH )) count=$cnt of=$OUT/c.bin 2>/dev/null
  if grep -qa "benefit" $OUT/c.bin 2>/dev/null; then echo "HIT8 $off" >> $OUT/hits.txt; fi
  tr -d '\000' < $OUT/c.bin > $OUT/c16.bin
  if grep -qa "benefit" $OUT/c16.bin 2>/dev/null; then echo "HIT16 $off" >> $OUT/hits.txt; fi
  off=$(( off + cnt * CH ))
done
echo done > $OUT/status
