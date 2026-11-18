cd /Users/plabon/projects/Mres
# GBIF-Weeds: wait for gbif_weeds_download.py to finish, then fine-tune the six CNNs (hd_train.py) and fit the 12
# classical classifiers for each one as soon as its features exist (hd_heads.py), in the pattern of run_dw9_now.sh.
L=logs/gbif_weeds_chain.log
echo "waiting for the GBIF-Weeds download $(date)" > $L
until grep -q "^=== exit" logs/gbif_weeds_download.log; do sleep 60; done
if ! grep -q "^=== exit 0" logs/gbif_weeds_download.log || [ ! -f weeds/gbif_weeds/manifest.csv ]; then
  echo "download did not finish cleanly; training NOT started $(date)" >> $L; exit 1
fi
grep "^done:" logs/gbif_weeds_download.log >> $L
export HD_DIRECTION=gbif_weeds
( for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do
    until [ -f results_hd_gbif_weeds/e2e/$b.json ]; do sleep 120; done
    .venv/bin/python hd_heads.py $b > logs/heads_gbif_weeds_$b.log 2>&1 &
    echo "heads started $b $(date)" >> $L
  done; wait; echo "all heads done $(date)" >> $L ) &
H=$!
echo "CNN training started $(date)" >> $L
.venv/bin/python hd_train.py > logs/hd_gbif_weeds_train.log 2>&1
echo "CNN training done (exit $?) $(date)" >> $L
wait $H
echo "ALLDONE $(date)" >> $L
