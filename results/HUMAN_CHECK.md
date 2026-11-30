# Human check of the LoL labels

**Not independent.** These labels were made with an LLM's help, so their agreement with the LLM labels is inflated and they do not validate the LLM labels or Kev's scores. They are kept as a record and are not in the report. An independent labeller (no AI help) is needed for a real check.

200 lol-test utterances (100 where the two LLM labelers agreed, 100 adjudicated; seed 230), labelled by Iris without seeing the committee's or Kev's labels, but asking an LLM for advice on items she was unsure of (English is not her first language) (`human_check/human_Iris.csv`; sample, guide and scorer in `human_check/`). Kev's `toxic` question is trained on the chat-only meaning label (E or I) and its 4-way `conda_class` on the CONDA-convention label, so "its LLM gold" uses those; the human labelled by meaning, so Kev-vs-human class agreement mixes the two conventions. The sample is half adjudicated, while 23% of lol-test is: stratum rows are the comparable numbers.

## Scores with Kev = `lol-chat-4b-e2`

```
Iris: 200 of 200 items labelled; classes {'O': 102, 'I': 72, 'E': 22, 'A': 4}

human Iris vs LLM chat-only meaning (200 items both labelled)
  all          toxic: acc 0.920  kappa 0.839  n=200   class: acc 0.885  kappa 0.809  n=200
  agree        toxic: acc 0.940  kappa 0.788  n=100   class: acc 0.940  kappa 0.813  n=100
  adjudicated  toxic: acc 0.900  kappa 0.726  n=100   class: acc 0.830  kappa 0.724  n=100

human Iris vs LLM CONDA convention (200 items both labelled)
  all          toxic: acc 0.890  kappa 0.777  n=200   class: acc 0.855  kappa 0.756  n=200
  agree        toxic: acc 0.920  kappa 0.704  n=100   class: acc 0.920  kappa 0.741  n=100
  adjudicated  toxic: acc 0.860  kappa 0.671  n=100   class: acc 0.790  kappa 0.677  n=100

Kev vs human Iris (200 items both labelled)
  all          toxic: acc 0.845  kappa 0.688  n=200   class: acc 0.760  kappa 0.586  n=200
  agree        toxic: acc 0.900  kappa 0.675  n=100   class: acc 0.910  kappa 0.725  n=100
  adjudicated  toxic: acc 0.790  kappa 0.475  n=100   class: acc 0.610  kappa 0.403  n=100

Kev vs its LLM gold (class: CONDA convention, toxic: chat-only meaning) (200 items both labelled)
  all          toxic: acc 0.835  kappa 0.667  n=200   class: acc 0.815  kappa 0.669  n=200
  agree        toxic: acc 0.920  kappa 0.717  n=100   class: acc 0.950  kappa 0.826  n=100
  adjudicated  toxic: acc 0.750  kappa 0.362  n=100   class: acc 0.680  kappa 0.519  n=100
```

## Scores with Kev = `lol-chat-08b-e2`

```
Iris: 200 of 200 items labelled; classes {'O': 102, 'I': 72, 'E': 22, 'A': 4}

human Iris vs LLM chat-only meaning (200 items both labelled)
  all          toxic: acc 0.920  kappa 0.839  n=200   class: acc 0.885  kappa 0.809  n=200
  agree        toxic: acc 0.940  kappa 0.788  n=100   class: acc 0.940  kappa 0.813  n=100
  adjudicated  toxic: acc 0.900  kappa 0.726  n=100   class: acc 0.830  kappa 0.724  n=100

human Iris vs LLM CONDA convention (200 items both labelled)
  all          toxic: acc 0.890  kappa 0.777  n=200   class: acc 0.855  kappa 0.756  n=200
  agree        toxic: acc 0.920  kappa 0.704  n=100   class: acc 0.920  kappa 0.741  n=100
  adjudicated  toxic: acc 0.860  kappa 0.671  n=100   class: acc 0.790  kappa 0.677  n=100

Kev vs human Iris (200 items both labelled)
  all          toxic: acc 0.815  kappa 0.627  n=200   class: acc 0.735  kappa 0.534  n=200
  agree        toxic: acc 0.870  kappa 0.616  n=100   class: acc 0.860  kappa 0.610  n=100
  adjudicated  toxic: acc 0.760  kappa 0.461  n=100   class: acc 0.610  kappa 0.392  n=100

Kev vs its LLM gold (class: CONDA convention, toxic: chat-only meaning) (200 items both labelled)
  all          toxic: acc 0.805  kappa 0.605  n=200   class: acc 0.770  kappa 0.585  n=200
  agree        toxic: acc 0.890  kappa 0.654  n=100   class: acc 0.870  kappa 0.599  n=100
  adjudicated  toxic: acc 0.720  kappa 0.365  n=100   class: acc 0.670  kappa 0.496  n=100
```

