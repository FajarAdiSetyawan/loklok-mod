#!/system/bin/sh
PID=$1
OUT=/data/local/tmp/vipscan
S=$((0x02000000)); E=$((0x42000000))
CH=4096
off=$S
while [ $off -lt $E ]; do
  cnt=2048
  rem=$(( (E - off) / CH ))
  [ $rem -lt $cnt ] && cnt=$rem
  [ $cnt -le 0 ] && break
  dd if=/proc/$PID/mem ibs=$CH skip=$(( off / CH )) count=$cnt of=$OUT/c.bin 2>/dev/null
  HIT=0
  if grep -qa "VIP benefit" $OUT/c.bin 2>/dev/null; then echo "HIT8 benefit $off" >> $OUT/hits2.txt; HIT=1; fi
  if grep -qa "Watch Ad" $OUT/c.bin 2>/dev/null; then echo "HIT8 watchad $off" >> $OUT/hits2.txt; HIT=1; fi
  tr -d '\000' < $OUT/c.bin > $OUT/c16.bin
  if grep -qa "VIP benefit" $OUT/c16.bin 2>/dev/null; then echo "HIT16 benefit $off" >> $OUT/hits2.txt; HIT=1; fi
  [ $HIT = 1 ] && cp $OUT/c.bin $OUT/hit_$(printf %x $off).bin
  off=$(( off + cnt * CH ))
done
echo done2 > $OUT/status2
