cd /Users/plabon/projects/Mres
L=logs/invasive35_chain.log; D=logs/gbif_invasive_download.log
echo "start $(date)" > $L
# 1. remaining species (resumes per species; retries GBIF outages)
for i in 1 2 3 4 5 6; do
  echo "=== attempt $i $(date)" >> $D
  .venv/bin/python gbif_invasive_download.py >> $D 2>&1 && break
  sleep 300
done
grep -q "^done:" $D || { echo "DOWNLOAD FAILED $(date)" >> $L; exit 1; }
echo "remaining species done $(date)" >> $L
# 2. Ligustrum robustum again with looser per-image limits (big herbarium scans)
for i in 1 2 3; do
  echo "=== ligustrum redo $i $(date)" >> $D
  .venv/bin/python gbif_invasive_download.py --redo ligustrum_robustum --time-cap 180 --max-bytes 120000000 --workers 16 >> $D 2>&1 && break
  sleep 300
done
echo "download done $(date)" >> $L; tail -1 $D >> $L
# 3. HD(LM)^2D: fine-tune 6 CNNs; 12 classifiers per CNN as soon as its features exist
( for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do
    until [ -f results_hd_invasive35/e2e/$b.json ]; do sleep 120; done
    HD_DIRECTION=invasive35 .venv/bin/python hd_heads.py $b > logs/heads_invasive35_$b.log 2>&1 &
    echo "heads started $b $(date)" >> $L
  done; wait; echo "all heads done $(date)" >> $L ) &
H=$!
HD_DIRECTION=invasive35 .venv/bin/python hd_train.py > logs/hd_invasive35_train.log 2>&1
echo "CNN training done $(date)" >> $L
wait $H
# 4. frozen DINOv2 / CLIP and fusion (includes RegNetY features)
HF_HUB_OFFLINE=1 .venv/bin/python fusion_invasive35.py > logs/fusion_invasive35.log 2>&1
echo "ALLDONE $(date)" >> $L
