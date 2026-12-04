# SCAM-Shield viva questions and answers

1. **What is the research objective?**  
   To measure student recognition of common scams, combine recognition and reported behavior in a vulnerability index, and evaluate how closely three classifiers recover its risk label.

2. **What data were used?**  
   The study used 35 completed questionnaires from a Mumbai college-student research project. Each questionnaire provided 15 survey items, excluding the unused timestamp.

3. **What are the five scored scenarios?**  
   A QR payment request, a supposed SBI KYC link, a false payment credit message, a malicious utility APK and a digital arrest impersonation.

4. **How is cognitive awareness measured?**  
   Each correct scenario answer earns one point. The cognitive score ranges from zero to five.

5. **How are behavioral points assigned?**  
   Public Wi-Fi use contributes up to two points, third-party APK installation contributes three, infrequent URL checking contributes up to two, and credential reuse contributes up to two.

6. **What is the overconfidence penalty?**  
   Two points are added when a respondent selects Very Confident and answers three or fewer scenarios correctly. The rule operationalizes a confidence and recognition gap.

7. **What is the CVI formula and threshold?**  
   CVI = 2 × (5 − C_score) + B_score + O_gap. A score of 6 or above is High Risk. A score below 6 is Low Risk.

8. **Why can the model prediction and calculated CVI differ?**  
   The Random Forest estimates the label from profile and habits. The calculated CVI also incorporates the five actual scenario answers.

9. **Which nine features enter the fitted model?**  
   Age group, academic stream, level of study, daily UPI activity, stated confidence, public Wi-Fi use, third-party APK installation, URL checking, and PIN or password reuse.

10. **Why were the scenario answers excluded from the model inputs?**  
    The model estimates the CVI label before the quiz. The answers contribute to construction of the label. Several habit inputs also contribute, which limits the interpretation of model agreement.

11. **How were the survey responses prepared?**  
    The loader normalized whitespace, dropped blank rows and required complete responses. The timestamp was excluded and the documented question order was preserved.

12. **How was the evaluation split formed?**  
    The study used one stratified 70/30 split with a fixed random seed of 42. It yielded 24 training and 11 held-out records.

13. **How were categorical features handled?**  
    A one-hot encoder was fitted on the training partition within each pipeline. At inference, unseen categories are ignored by the encoder and flagged by the application.

14. **Which algorithms were evaluated?**  
    Logistic Regression, Decision Tree and Random Forest. The deployed estimator is the original 100-tree Random Forest.

15. **What do accuracy, precision, recall and F1 measure?**  
    Accuracy is the proportion of correct classifications. Precision is the proportion of predicted High Risk cases that are High Risk under the rule. Recall is the proportion of rule-defined High Risk cases correctly identified. F1 is the harmonic mean of precision and recall.

16. **What were the actual holdout accuracies?**  
    Logistic Regression matched 9/11 labels (81.8%), Decision Tree matched 10/11 (90.9%), and Random Forest matched 11/11 (100.0%).

17. **What were the confusion matrices?**  
    With rows as actual Low and High Risk and columns as predicted Low and High Risk, Logistic Regression produced `[[4, 1], [1, 5]]`, Decision Tree produced `[[5, 0], [1, 5]]`, and Random Forest produced `[[5, 0], [0, 6]]`.

18. **What can be concluded from the perfect Random Forest holdout result?**  
    Random Forest matched all 11 rule-derived CVI labels on this split. The small local sample, input overlap with label construction and absence of verified outcomes limit generalization.

19. **What does the probability gauge represent?**  
    It displays the fitted model’s uncalibrated probability for the survey-defined High Risk class given the submitted profile and habits.

20. **What did the scenario results show?**  
    The mean was 3.46/5. SBI domain recognition was lowest at 17/35, and fake credit SMS recognition was highest at 31/35. Nineteen respondents met the study’s High Risk threshold.

21. **What did the confidence and prior-fraud responses show?**  
    Four of 12 Very Confident respondents met the penalty criterion. Fifteen reported a financial loss affecting themselves or close family, seven reported a near miss and 13 selected Never.

22. **How are security recommendations personalized?**  
    The application identifies risky habits, missed quiz scenarios and any confidence penalty. It presents the corresponding guidance and links to official Indian resources.

23. **How does the shared ZIP support research while protecting participants?**  
    It includes a fitted model and whole-cohort marginal counts and metrics. The separate private survey is required for subgroup filters and reproduction. Groups smaller than five are suppressed in the restricted dashboard.

24. **How was the software verified?**  
    Streamlit AppTest and pytest exercise both predictions, input validation, quiz transitions, CVI boundaries, charts, evaluation and downloads. The private test also checks the aggregate snapshot and reproduced estimator against the original study.

25. **What should future research investigate?**  
    Recruit across multiple institutions, assess test and score stability, and compare results with independently verified future fraud outcomes. Probability calibration would require an appropriate validation sample and an explicitly defined target.
