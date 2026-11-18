cd /Users/plabon/projects/Mres
# GBIF-Weeds with a 3,000-image cap per species (unequal class sizes) and class-weighted training (HD_DIRECTION=gbif_weeds3k):
#  1. download into weeds/gbif_weeds3k, reusing the 25,283 images of weeds/gbif_weeds (1,000-cap set) and adding the rest;
#  2. pause the 1,000-cap training (run_gbif_weeds.sh + its hd_train.py) so the two do not share the GPU; finished
#     backbones in results_hd_gbif_weeds are kept, and hd_train.py resumes from them if that run is restarted;
#  3. fine-tune the six CNNs with class-weighted cross-entropy and fit the 12 class-weighted classifiers per backbone.
L=logs/gbif_weeds3k_chain.log
echo "download started $(date)" > $L
.venv/bin/python gbif_weeds_download.py --basis HUMAN_OBSERVATION --seed-from weeds/gbif_weeds --cap 3000 \
    --out weeds/gbif_weeds3k > logs/gbif_weeds3k_download.log 2>&1
rc=$?
echo "=== exit $rc $(date)" >> logs/gbif_weeds3k_download.log
if [ $rc -ne 0 ] || [ ! -f weeds/gbif_weeds3k/manifest.csv ]; then
  echo "download did not finish cleanly (exit $rc); training NOT started $(date)" >> $L; exit 1
fi
grep "^done:" logs/gbif_weeds3k_download.log >> $L
pkill -f "logs/run_gbif_weeds\.sh"; sleep 2
pkill -f "hd_train\.py"
echo "paused the 1,000-cap training (finished backbones: $(ls results_hd_gbif_weeds/e2e 2>/dev/null | tr '\n' ' ')) $(date)" >> $L
export HD_DIRECTION=gbif_weeds3k
( for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do
    until [ -f results_hd_gbif_weeds3k/e2e/$b.json ]; do sleep 120; done
    .venv/bin/python hd_heads.py $b > logs/heads_gbif_weeds3k_$b.log 2>&1 &
    echo "heads started $b $(date)" >> $L
  done; wait; echo "all heads done $(date)" >> $L ) &
H=$!
echo "CNN training started $(date)" >> $L
.venv/bin/python hd_train.py > logs/hd_gbif_weeds3k_train.log 2>&1
echo "CNN training done (exit $?) $(date)" >> $L
wait $H
echo "ALLDONE $(date)" >> $L
