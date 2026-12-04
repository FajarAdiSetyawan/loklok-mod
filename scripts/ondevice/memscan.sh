#!/system/bin/sh
# On-device memory scan: find plaintext mod strings in the target process.
# Runs as root on the phone; writes results to /data/local/tmp/.
PID=$1
OUT=/data/local/tmp/memscan
mkdir -p $OUT
# regions: anon dex / heap only, readable, not huge
cat /proc/$PID/maps | awk '{
  addr=$1; perms=$2; name=$6
  if (perms !~ /^r/) next
  if (perms !~ /w/) next            # writable = live heap-ish regions
  if (name != "" && name !~ /\.dex|\.odex|\.vdex|\.art|anon/) next
  split(addr, a, "-")
  start = strtonum("0x" a[1]); end = strtonum("0x" a[2])
  size = end - start
  if (size > 80*1024*1024) next     # skip >80MB
  if (size < 4096) next
  printf "%s %s %d %s\n", a[1], a[2], size, (name==""?"anon":name)
}' > $OUT/regions.txt
wc -l < $OUT/regions.txt > $OUT/count.txt
echo done > $OUT/status
