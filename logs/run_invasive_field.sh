cd /Users/plabon/projects/Mres
L=logs/invasive_field_chain.log; D=logs/gbif_invasive_field_download.log
echo "start $(date)" > $L
for i in 1 2 3 4 5 6; do                 # resumes per species; retries GBIF outages
  echo "=== attempt $i $(date)" >> $D
  .venv/bin/python gbif_invasive_download.py --basis HUMAN_OBSERVATION --seed-from weeds/gbif_invasive35 \
      --out weeds/gbif_invasive_field >> $D 2>&1 && break
  sleep 300
done
grep -q "^done:" $D || { echo "DOWNLOAD FAILED $(date)" >> $L; exit 1; }
echo "download done $(date)" >> $L; grep "^done:" $D | tail -1 >> $L
export HD_DIRECTION=invasive_field
( for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do
    until [ -f results_hd_invasive_field/e2e/$b.json ]; do sleep 120; done
    .venv/bin/python hd_heads.py $b > logs/heads_invasive_field_$b.log 2>&1 &
    echo "heads started $b $(date)" >> $L
  done; wait; echo "all heads done $(date)" >> $L ) &
H=$!
echo "CNN training started $(date)" >> $L
.venv/bin/python hd_train.py > logs/hd_invasive_field_train.log 2>&1
echo "CNN training done $(date)" >> $L
wait $H
HF_HUB_OFFLINE=1 .venv/bin/python fusion_invasive35.py > logs/fusion_invasive_field.log 2>&1
echo "ALLDONE $(date)" >> $L
