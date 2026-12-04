# SCAM-Shield demonstration guide

Allow approximately eight minutes. Start the app from the extracted project according to the [README](../README.md). The shared copy supports the full assessment and full-cohort analytics. Subgroup filters appear only in a restricted research copy with the [private survey file](PRIVATE_DATASET.md).

## Walkthrough

1. **Home and research scope.** Introduce the Mumbai student survey and point out the five dashboard indicators. The dataset contains 35 respondents and 15 questionnaire items. Average recognition was 3.46 correct responses out of five. [Home dashboard](screenshots/home.png)
2. **Random Forest assessment.** Open Cyber Risk Assessment. Use the baseline profile below, run the assessment, and observe Low Risk. Apply the five changes in the demonstration profile and rerun to observe High Risk. Point out the warning that frequent public Wi-Fi use was absent from model training and the gauge represents the uncalibrated probability of the CVI-defined class. [Assessment result](screenshots/risk_assessment.png)
3. **Fraud quiz and calculated CVI.** On Interactive Fraud Quiz, answer the QR payment, fake credit SMS and malicious APK questions correctly. Choose “Not sure” for the SBI domain and digital arrest questions. Submit and review the feedback. With the demonstration profile, the cognitive score is 3/5, behavioral points are 9, and the penalty is 2. The calculated CVI is 2 × (5 − 3) + 9 + 2 = 15, which meets the High Risk threshold of 6. [Quiz](screenshots/fraud_quiz.png) · [Answer review](screenshots/quiz_review.png) · [CVI breakdown](screenshots/cvi_breakdown.png)
4. **Research analytics.** Show profile, payment habits, fraud experience and awareness charts. Explain that SBI domain recognition was lowest at 17/35 and fake credit SMS recognition was highest at 31/35. If the restricted copy is available, demonstrate an age or education filter that leaves at least five responses. [Awareness results](screenshots/research_awareness.png)
5. **Model evaluation.** Compare Accuracy, Precision, Recall and F1 across all three classifiers. Switch the confusion matrix among the models. Explain that Random Forest agreed with 11 out of 11 CVI labels on the held-out partition. The evaluation does not establish future fraud prediction. [Model comparison](screenshots/model_performance.png) · [Confusion matrix](screenshots/model_confusion_matrix.png)
6. **Guidance and handoff.** Open Security Recommendations to review the priorities produced by the demonstration responses. Open About Project and Downloads and download the project ZIP or the report. Use Reset profile and Restart quiz to clear the corresponding inputs before the next demonstration. [Recommendations](screenshots/recommendations.png) · [Downloads](screenshots/about_downloads.png)

## Illustrative inputs

These selections are for demonstration. They do not represent an identified participant.

| Field | Baseline profile | High Risk demonstration |
| --- | --- | --- |
| Age group | 18–20 | 18–20 |
| Stream | Arts / Humanities | Arts / Humanities |
| Level of study | Postgraduate | Postgraduate |
| Daily UPI transactions | 0–2 | 0–2 |
| Confidence | Not Confident | Very Confident |
| Public Wi-Fi | Never | Frequently |
| Third-party APK installation | No | Yes |
| URL verification | Always | Rarely / Never |
| Password and PIN reuse | Every credential is unique | Yes, for most apps |

## Evidence to cite in discussion

The **profile prediction** uses nine inputs and the saved Random Forest. The **calculated CVI** also uses answers to the five scenarios. The two classifications can differ because their inputs differ. The high-risk profile demonstrates why an unseen training category can still contribute points under the published CVI rules.
