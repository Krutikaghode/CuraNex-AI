# Sample diabetes lab reports (synthetic)

Made-up reports for testing CuraNex. They describe no real person, lab or result, and
every page says so.

All three are for a patient named **Kaustubh, age 30**. Create that patient first, then
upload a report on **Medical Reports** and ask about it on **AI Assistant**.

| File | Profile | Fasting glucose | 2 h OGTT | HbA1c | BMI | Diastolic BP | Model risk* |
|---|---|---|---|---|---|---|---|
| `kaustubh-30y-normal.pdf` | Normal | 88 | 98 | 5.2 % | 23.4 | 74 | ~5 %, low |
| `kaustubh-30y-borderline.pdf` | Prediabetes | 112 | 142 | 6.0 % | 28.5 | 82 | ~52 %, moderate |
| `kaustubh-30y-high-risk.pdf` | Diabetes range | 168 | 212 | 8.1 % | 35.6 | 92 | ~90 %, high |
| `kaustubh-30y-borderline-scan.png` | Same as borderline, as an image | | | | | | |

\*From the bundled model, entering the values below on **Disease Prediction** with
Pregnancies = 0.

| Prediction field | Normal | Borderline | High risk |
|---|---|---|---|
| Glucose, 2 h OGTT (mg/dL) | 98 | 142 | 212 |
| Diastolic BP (mm Hg) | 74 | 82 | 92 |
| Insulin, 2 h (mu U/mL) | 60 | 140 | 280 |
| BMI | 23.4 | 28.5 | 35.6 |
| Triceps skin fold (mm) | 20 | 27 | 36 |
| Diabetes pedigree function | 0.25 | 0.45 | 0.95 |
| Age | 30 | 30 | 30 |

The PDFs have a text layer, so they are read directly. The PNG has none and goes through
Tesseract OCR, which tests the scanned-report path.

Each report also has lipids, kidney function and urine glucose, so the assistant has
something to answer for questions like "Is the LDL high?" or "What does the impression say?".
Upload one profile per patient if you want answers that don't mix reports.
