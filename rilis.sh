#!/bin/bash
# Mengganti paket suara HD di rilis audio-v1 (untuk app versi 1.3 ke bawah). Paket lama tetap disimpan dengan nama n1-lama.zip dan seterusnya.
# Boleh dijalankan ulang: yang sudah terunggah atau sudah berganti nama dilewati.
set -euo pipefail
cd "$(dirname "$0")/rilis"
repo=ardnatt/kantan-jlpt-audio
tag=audio-v1
daftar() { gh api "repos/$repo/releases/tags/$tag" --jq '.assets[] | "\(.name) \(.id) \(.digest)"'; }
baris() { daftar | awk -v n="$1" '$1 == n'; }
sha() { echo "sha256:$(shasum -a 256 "$1" | cut -d' ' -f1)"; }
ganti() { # nama sekarang, nama baru
  gh api -X PATCH "repos/$repo/releases/assets/$(baris "$1" | cut -d' ' -f2)" -f name="$2" --jq .name
}

files="n1.zip n2.zip n3.zip n4.zip n5.zip manifest.json"
echo "Mengunggah paket baru dengan nama sementara..."
for f in $files; do
  baru=${f/./-baru.}
  if [ "$(baris "$f" | cut -d' ' -f3)" = "$(sha "$f")" ]; then echo "$f sudah terbit"; continue; fi
  if [ "$(baris "$baru" | cut -d' ' -f3)" != "$(sha "$f")" ]; then
    ln -f "$f" "$baru"
    gh release upload "$tag" -R "$repo" --clobber "$baru"
  fi
  [ "$(baris "$baru" | cut -d' ' -f3)" = "$(sha "$f")" ] || { echo "$baru tidak cocok. Beri tahu Claude."; exit 1; }
done

echo "Mengganti nama, manifest.json paling akhir..."
for f in $files; do
  [ -n "$(baris "${f/./-baru.}")" ] || continue
  if [ -n "$(baris "$f")" ] && [ -z "$(baris "${f/./-lama.}")" ]; then ganti "$f" "${f/./-lama.}"; fi
  ganti "${f/./-baru.}" "$f"
done

echo "Memeriksa hasilnya..."
for f in $files; do
  [ "$(baris "$f" | cut -d' ' -f3)" = "$(sha "$f")" ] || { echo "$f tidak cocok. Beri tahu Claude."; exit 1; }
done
echo "SELESAI: paket suara HD baru sudah terbit."
