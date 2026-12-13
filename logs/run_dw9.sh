cd /Users/plabon/projects/Mres
L=logs/dw9_chain.log
echo "waiting for invasive_field chain $(date)" > $L
until grep -q ALLDONE logs/invasive_field_chain.log; do sleep 300; done
export HD_DIRECTION=dw9
( for b in mobilenet_v2 resnet50 densenet201 vgg16 vgg19 regnet_y_32gf; do
    until [ -f results_hd_dw9/e2e/$b.json ]; do sleep 120; done
    .venv/bin/python hd_heads.py $b > logs/heads_dw9_$b.log 2>&1 &
    echo "heads started $b $(date)" >> $L
  done; wait; echo "all heads done $(date)" >> $L ) &
H=$!
echo "CNN training started $(date)" >> $L
.venv/bin/python hd_train.py > logs/hd_dw9_train.log 2>&1
echo "CNN training done $(date)" >> $L
wait $H
HF_HUB_OFFLINE=1 .venv/bin/python fusion_invasive35.py > logs/fusion_dw9.log 2>&1
echo "ALLDONE $(date)" >> $L
