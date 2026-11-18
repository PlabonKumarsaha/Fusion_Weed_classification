"""
Download GBIF-Weeds: GBIF field photographs of 26 weed species, so that every class is a recognised weed:
  - the 18 species of "The World's Worst Weeds" (Holm, Plucknett, Pancho & Herberger, 1977; list confirmed by the
    author against the book), with current accepted names for Eichhornia crassipes (Pontederia crassipes) and
    Rottboellia exaltata (R. cochinchinensis);
  - the 8 weed species of DeepWeeds (Olsen et al., 2019); snake weed at genus level (Stachytarpheta), as in DeepWeeds.

Same rules as GBIF-Invasive-Field (gbif_invasive_download.py): basis of record HUMAN_OBSERVATION only (no herbarium
sheets), licences CC0 / CC BY 4.0 / CC BY-NC 4.0, one photo per occurrence from randomly ordered result pages, shorter
side stored at <= 512 px, at most 1,000 images per species, species with < 300 usable images dropped. Field photos of
species already in GBIF-Invasive-Field (collected under these rules) are reused, and only the rest is downloaded.

    .venv/bin/python gbif_weeds_download.py   ->  weeds/gbif_weeds/ (+ manifest.csv, species_summary.csv)
"""
import sys
import gbif_invasive_download as g

HOLM_1977 = ["Cyperus rotundus", "Cynodon dactylon", "Echinochloa crus-galli", "Echinochloa colona", "Eleusine indica",
             "Sorghum halepense", "Imperata cylindrica", "Pontederia crassipes", "Portulaca oleracea",
             "Chenopodium album", "Digitaria sanguinalis", "Convolvulus arvensis", "Avena fatua", "Amaranthus hybridus",
             "Amaranthus spinosus", "Cyperus esculentus", "Paspalum conjugatum", "Rottboellia cochinchinensis"]
DEEPWEEDS = ["Ziziphus mauritiana", "Lantana camara", "Parkinsonia aculeata", "Parthenium hysterophorus",
             "Vachellia nilotica", "Cryptostegia grandiflora", "Chromolaena odorata", "Stachytarpheta"]

if __name__ == "__main__":
    g.SPECIES = HOLM_1977 + DEEPWEEDS
    if len(sys.argv) == 1:
        sys.argv += ["--basis", "HUMAN_OBSERVATION", "--seed-from", "weeds/gbif_invasive_field", "--out", "weeds/gbif_weeds"]
    g.main()
