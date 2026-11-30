#!/bin/bash
# Mac: Freerouting loop with the jar in ~/tools/freerouting (FR=<dir> overrides) and Homebrew's Java 25.
# Each round's result is merged back into the DSN (merge.py) as the start of the next round; every result is
# checked independently (check_ses.py against ../out/pads.json). Freerouting's own "0 incomplete" is not trusted.
#   route_mac.sh <board_r.dsn> <tag> [rounds] [passes]     -> out/route/<tag>_<n>.ses, <tag>.progress, <tag>.done
FR=${FR:-$HOME/tools/freerouting}; JAR=$FR/freerouting-2.1.0.jar
JH=/opt/homebrew/opt/openjdk@25/bin
D=$(cd "$(dirname "$0")" && pwd); O=$D/../out/route; mkdir -p $O
[ -f $O/Route.class ] || $JH/javac -cp $JAR -d $O $D/Route.java
B=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); T=$2; R=${3:-4}; P=${4:-30}
cd $O; rm -f $T.progress $T.done; cp $B ${T}_0.dsn
for r in $(seq 1 $R); do
  perl -e 'alarm shift; exec @ARGV' 1500 $JH/java -Djava.awt.headless=true -cp $JAR:$O Route ${T}_$((r-1)).dsn ${T}_$r.ses $P > ${T}_$r.log 2>&1
  /usr/bin/python3 $D/check_ses.py ${T}_$r.ses ../pads.json > ${T}_$r.chk 2>&1
  echo "round $r: $(grep '^pass' ${T}_$r.log | tail -1) | $(tail -1 ${T}_$r.chk)" >> $T.progress
  grep -q "all nets" ${T}_$r.chk && break
  grep -q " 0 net" ${T}_$r.chk && break
  /usr/bin/python3 $D/merge.py ${T}_0.dsn ${T}_$r.ses ${T}_$r.dsn > /dev/null
done
touch $T.done
