cd /Users/plabon/projects/Mres
# DeepWeeds-9 retrained with class weighting (HD_DIRECTION=dw9w -> results_hd_dw9w), so that DeepWeeds-9 and GBIF-Weeds
# use the same method. Same images and split as the unweighted run (results_hd_dw9, kept for reference).
# Waits until the GBIF-Weeds (3,000 cap) CNN training has finished so the two runs do not share the GPU; the
# GBIF-Weeds classifiers that are still running at that point use the CPU and continue in parallel.
L=logs/dw9w_chain.log
echo "waiting for GBIF-Weeds 3k CNN training $(date)" > $L
until grep -q "CNN training done" logs/gbif_weeds3k_chain.log; do sleep 300; done
export HD_DIRECTION=dw9w
( for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do
    until [ -f results_hd_dw9w/e2e/$b.json ]; do sleep 120; done
    .venv/bin/python hd_heads.py $b > logs/heads_dw9w_$b.log 2>&1 &
    echo "heads started $b $(date)" >> $L
  done; wait; echo "all heads done $(date)" >> $L ) &
H=$!
echo "CNN training started $(date)" >> $L
.venv/bin/python hd_train.py > logs/hd_dw9w_train.log 2>&1
echo "CNN training done (exit $?) $(date)" >> $L
wait $H
echo "ALLDONE $(date)" >> $L
