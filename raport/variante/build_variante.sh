#!/bin/sh
# Construieste cele doua variante de raport. Ruleaza din raport/variante:  sh build_variante.sh
set -e
mkdir -p build
cp ../build/template.tex build/
for v in raport_v1_standard raport_v2_mix; do
  pandoc $v.md -f markdown+autolink_bare_uris+raw_tex --shift-heading-level-by=-1 --template=build/template.tex -o build/$v.tex
  (cd build && xelatex -interaction=nonstopmode $v.tex >/dev/null 2>&1 || true; xelatex -interaction=nonstopmode $v.tex > $v.build.log 2>&1 || true)
  echo "== $v"; grep -E "Overfull|Missing character|Undefined" build/$v.log | head -5 || true
  pdfinfo build/$v.pdf | grep Pages
  cp build/$v.pdf $v.pdf
done
