#!/bin/bash
# veri_indir.command — P2 icin UCI Online Retail II'yi asil kaynagindan indirir (Claude hazirladi, 2026-12-04).
# Yalniz indirir ve SHA-256 yazar; hicbir sey yuklemez, gondermez. Cikti: data/raw/ + veri_indir.log
cd "$(dirname "$0")" || exit 1
mkdir -p data/raw
exec > >(tee veri_indir.log) 2>&1
URL="https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
echo "== $(date '+%F %T') indiriliyor: $URL"
if curl -fL --retry 3 -o data/raw/online_retail_ii.zip "$URL"; then
  cd data/raw && unzip -o online_retail_ii.zip && shasum -a 256 online_retail_ii.zip *.xlsx && ls -l
  echo "== bitti. Claude'a 'hazir' de."
else
  echo "HATA: indirilemedi. Elle: https://archive.ics.uci.edu/dataset/502/online+retail+ii -> Download -> zip'i data/raw/ icine birak."
fi
read -n1 -p "Kapatmak icin bir tusa bas"
