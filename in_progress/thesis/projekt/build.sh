#!/bin/bash
# Build des Projekts (aus projekt/ aufrufen). Reihenfolge laut Vorlage (compile.sh).
f=Preambel_main
pdflatex -interaction=nonstopmode -draftmode $f.tex
makeglossaries $f 2>/dev/null || { makeindex -s $f.ist -t $f.alg -o $f.acr $f.acn; makeindex -s $f.ist -t $f.slg1 -o $f.syi1 $f.syg1; makeindex -s $f.ist -t $f.slg2 -o $f.syi2 $f.syg2; }
biber $f
pdflatex -interaction=nonstopmode -draftmode $f.tex
pdflatex -interaction=nonstopmode $f.tex
