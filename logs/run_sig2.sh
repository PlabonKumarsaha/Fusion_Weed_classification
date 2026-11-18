cd /Users/plabon/projects/Mres
# Significance (McNemar, bootstrap, near-duplicates) and tuned classifiers on every dataset once its runs finish.
# analysis_sig.py rewrites its json with all finished backbones; analysis_tuned.py resumes per backbone.
export HF_HUB_OFFLINE=1 PYTHONPATH=.
L=logs/sig2_chain.log; echo "start $(date)" > $L
until grep -qs SIGDONE logs/sig_field.log; do sleep 300; done
HD_DIRECTION=invasive_field .venv/bin/python paper/analysis_tuned.py > logs/tuned_field.log 2>&1
echo "field tuned (partial) $(date)" >> $L
until grep -q ALLDONE logs/invasive_field_chain.log; do sleep 300; done
HD_DIRECTION=invasive_field .venv/bin/python paper/analysis_sig.py > logs/sig_field_all.log 2>&1
HD_DIRECTION=invasive_field .venv/bin/python paper/analysis_tuned.py >> logs/tuned_field.log 2>&1
echo "field done $(date)" >> $L
until grep -q ALLDONE logs/dw9_chain.log; do sleep 300; done
HD_DIRECTION=dw9 .venv/bin/python paper/analysis_sig.py > logs/sig_dw9.log 2>&1
HD_DIRECTION=dw9 .venv/bin/python paper/analysis_tuned.py > logs/tuned_dw9.log 2>&1
echo "dw9 done $(date)" >> $L
.venv/bin/python paper/analysis_cea.py > logs/analysis_cea.log 2>&1
paper/.docenv/bin/python paper/build_paper_cea.py > logs/build_paper.log 2>&1
paper/.docenv/bin/python paper/build_review.py >> logs/build_paper.log 2>&1
echo "ALLDONE $(date)" >> $L
