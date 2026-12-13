cd /Users/plabon/projects/Mres
L=logs/invasive35_chain.log; D=logs/gbif_invasive_download.log
echo "train chain: waiting for downloader 59975 $(date)" >> $L
while kill -0 59975 2>/dev/null; do sleep 30; done
for i in 1 2 3 4; do                     # in case GBIF drops out again on the last species
  grep -q "^done:" $D && break
  sleep 120; echo "=== retry $i $(date)" >> $D
  .venv/bin/python gbif_invasive_download.py >> $D 2>&1
done
grep -q "^done:" $D || { echo "DOWNLOAD FAILED $(date)" >> $L; exit 1; }
echo "download done $(date)" >> $L; grep "^done:" $D | tail -1 >> $L
( for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do
    until [ -f results_hd_invasive35/e2e/$b.json ]; do sleep 120; done
    HD_DIRECTION=invasive35 .venv/bin/python hd_heads.py $b > logs/heads_invasive35_$b.log 2>&1 &
    echo "heads started $b $(date)" >> $L
  done; wait; echo "all heads done $(date)" >> $L ) &
H=$!
echo "CNN training started $(date)" >> $L
HD_DIRECTION=invasive35 .venv/bin/python hd_train.py > logs/hd_invasive35_train.log 2>&1
echo "CNN training done $(date)" >> $L
wait $H
HF_HUB_OFFLINE=1 .venv/bin/python fusion_invasive35.py > logs/fusion_invasive35.log 2>&1
echo "ALLDONE $(date)" >> $L
