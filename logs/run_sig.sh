cd /Users/plabon/projects/Mres
export HF_HUB_OFFLINE=1 PYTHONPATH=.
HD_DIRECTION=dw2gbif649 .venv/bin/python paper/analysis_sig.py > logs/sig_dw8.log 2>&1
# field: wait until the running ResNet-50 classifiers are written, then use the backbones finished so far
until [ -f results_hd_invasive_field/heads/resnet50.json ]; do sleep 120; done
HD_DIRECTION=invasive_field .venv/bin/python paper/analysis_sig.py > logs/sig_field.log 2>&1
echo SIGDONE >> logs/sig_field.log
