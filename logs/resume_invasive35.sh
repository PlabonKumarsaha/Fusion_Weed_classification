cd /Users/plabon/projects/Mres
# rerun the downloader (it resumes per species) until it finishes; GBIF API outages are transient
for i in 1 2 3 4 5 6; do
  echo "=== attempt $i $(date)" >> logs/gbif_invasive_download.log
  .venv/bin/python gbif_invasive_download.py >> logs/gbif_invasive_download.log 2>&1
  grep -q "^done:" logs/gbif_invasive_download.log && break
  sleep 300
done
