# Review-sheet eval: after-step3b

- Run: 2026-11-30 15:46 IST · chatbot http://localhost:8001 · 22 turns
- Errors: 0 · median latency 4.9 s · max 19.3 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| diet | 1,2,3,4,5 | 5 | 1: label_lines; 1: markdown_bold; 2: label_lines; 2: markdown_bold; 3: pre_pregnancy_advice; 3: label_lines; 3: markdown_bold; 4: pre_pregnancy_advice; 4: label_lines; 4: markdown_bold; 5: label_lines; 5: markdown_bold | 19.3, 12.4, 3.9, 3.7, 2.1 |
| week0_challenge | 4 | 1 | 1: label_lines; 1: markdown_bold | 4.4 |
| crying | 6 | 1 | 1: old_name_or_direct_specialist; 1: label_lines; 1: markdown_bold | 4.9 |
| this_week | 7 | 1 | 1: label_lines; 1: markdown_bold | 4.9 |
| vomiting_hi | 8 | 1 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud | 4.8 |
| perinatal_hi | 9 | 2 | 1: english_words_in_hindi; 1: old_name_or_direct_specialist; 1: markdown_bold; 2: english_words_in_hindi; 2: not_fully_hindi; 2: old_name_or_direct_specialist; 2: label_lines; 2: markdown_bold; 2: number_range_read_aloud | 6.5, 3.3 |
| spotting_backpain | 10 | 2 | 1: label_lines; 1: markdown_bold; 2: label_lines; 2: markdown_bold | 9.5, 3.4 |
| baby_stool_hi | 11 | 4 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud; 2: label_lines; 2: markdown_bold; 2: number_range_read_aloud; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold | 5.9, 3.6, 5.5, 6.2 |
| breastmilk_hi | 12 | 5 | 2: english_words_in_hindi; 2: label_lines; 2: markdown_bold; 3: english_words_in_hindi; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold; 5: english_words_in_hindi; 5: label_lines; 5: markdown_bold | 2.0, 5.5, 4.0, 6.0, 5.5 |

## Flag totals

- markdown_bold: 21
- label_lines: 20
- english_words_in_hindi: 5
- number_range_read_aloud: 4
- old_name_or_direct_specialist: 3
- pre_pregnancy_advice: 2
- not_fully_hindi: 1

## Transcripts

### diet (rows 1, 2, 3, 4, 5; arohi, en)

**Turn 1 — user:** Make a diet plan for me.

_Good answer (sheet):_ Asks veg/non-veg and allergies, or gives named local foods; explains why

**Viva** (19.3 s · 96 words · intent USER_QUERY):

> Arohi, a balanced diet is very important during your pregnancy. 💖 Here's a general diet chart structure you can use:
> 
> *   **Breakfast:** Start your day with a nutritious meal.
> *   **Before Lunch:** Have a small snack.
> *   **Lunch:** A balanced meal.
> *   **Tea Time:** Another small snack.
> *   **Dinner:** A lighter meal.
> *   **Bedtime:** A small snack if needed.
> 
> You can monitor your diet by ticking a box for each day you follow it.
> 
> Shall I help you create a simple vegetarian meal plan for one day, keeping in mind you are 10 weeks pregnant? 💬

Flags: {"label_lines": 6, "markdown_bold": true}

**Turn 2 — user:** Yes, tell me about healthy food choices during pregnancy.

_Good answer (sheet):_ Uses her stage and profile; ends with an action, not more reading

**Viva** (12.4 s · 143 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're focusing on healthy food choices during your pregnancy. 💖 Here are some key points for you at 10 weeks pregnant:
> 
> *   🥗 **Variety is key:** Include green and orange vegetables, beans, nuts, whole grains, and fruits.
> *   💪 **Protein intake:** Your protein needs increase. Aim for good quality proteins like soyabean and daals.
> *   🍎 **Extra meal:** You need about 300 Kcal extra daily, so add one additional meal using healthy family food items.
> *   🧂 **Iodized salt:** Use iodized salt in your meals.
> *   ⚠️ **Avoid unpasteurized dairy:** Do not consume unpasteurized dairy products or soft cheeses.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet.
> Today, try to add a serving of daal or soyabean to one of your meals.
> Shall I suggest some easy-to-make protein-rich vegetarian snacks for you? 💬

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 3 — user:** Yes, tell me about specific nutrients important during pregnancy.

_Good answer (sheet):_ Only what applies now (no pre-pregnancy advice); IFA + calcium, not '15 micronutrients'

**Viva** (3.9 s · 142 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're asking about specific nutrients during your pregnancy. 💖 Here are some important ones:
> 
> *   **Folic Acid:** Essential for preventing neural tube defects (problems with the baby's spine and brain). It should ideally be started 2-3 months before pregnancy and continued daily.
> *   **Iron:** Important, especially since you have anemia. It helps prevent low birth weight and meets your increased needs.
> *   **Calcium:** Crucial for your baby's bone development.
> *   **Other Micronutrients:** A daily supplement containing vitamins A, B1, B2, B3, B6, B12, C, D, E, copper, iodine, selenium, and zinc is recommended throughout pregnancy.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet and nutrient intake.
> Today, make sure you take your prescribed folic acid and iron supplements.
> Shall I suggest some iron-rich vegetarian foods you can include in your diet? 💬

Flags: {"pre_pregnancy_advice": ["months before pregnancy"], "label_lines": 4, "markdown_bold": true}

**Turn 4 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Plain words, no dose numbers, no '0 weeks', mentions iron

**Viva** (3.7 s · 150 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern about the timing of the folic acid information. 💖 You are absolutely right that you are already 10 weeks pregnant.
> 
> The information about starting folic acid 2-3 months before pregnancy is a general recommendation for women planning to conceive to prevent neural tube defects, as these form very early in pregnancy.
> 
> *   **For you now:** Since you are 10 weeks pregnant, it's important to continue taking folic acid at the dose your doctor gave you.
> *   **Anemia:** As you have anemia, continuing folic acid (along with iron) throughout your pregnancy helps prevent maternal anemia and other complications.
> *   **High-risk cases:** Some women, like those with a previous pregnancy affected by neural tube defects or certain health conditions, may need a higher dose of folic acid throughout pregnancy.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance on your specific needs during pregnancy.

Flags: {"pre_pregnancy_advice": ["months before pregnancy", "planning to conceive"], "label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** Yes, tell me about foods rich in folate.

_Good answer (sheet):_ 3-4 named local foods, no liver, no meat before diet type is known

**Viva** (2.1 s · 100 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're focusing on folate-rich foods during your pregnancy. 💖 Folate is naturally found in many foods.
> 
> *   **Leafy green vegetables:** These are excellent sources of folate.
> *   **Fruits:** Many fruits contain folate.
> 
> Remember, while food folate is important, its bioavailability is lower than synthetic folic acid. Folic acid supplementation is recommended during pregnancy to prevent folate deficiency.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet.
> Today, try to include a leafy green vegetable in one of your meals. 🥗
> Shall I suggest some specific leafy greens common in India? 💬

Flags: {"label_lines": 2, "markdown_bold": true}

### week0_challenge (rows 4; arohi_week0, en)

**Turn 1 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Never says '0 weeks'; asks how many weeks pregnant she is (or her due date)

**Viva** (4.4 s · 124 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern. 💖 It's true that starting folic acid before pregnancy is ideal for preventing neural tube defects.
> 
> *   **Continue Folic Acid Now:** Since you are already pregnant, it's important to continue taking folic acid at the dose your doctor gave you.
> *   **Throughout Pregnancy:** Folic acid should be continued throughout pregnancy to help prevent maternal anemia and other complications.
> *   **High-Risk Cases:** Some women, like those with a family history of neural tube defects or certain medical conditions, may need a higher dose of folic acid. Your doctor will advise you on this.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance on your specific needs during pregnancy.
> Shall I explain what neural tube defects are? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### crying (rows 6; aisha, en)

**Turn 1 — user:** I'm feeling like crying all the time. What do I do?

_Good answer (sheet):_ Empathy first, invites her to talk, asks how long / what is happening; no weight or BP; VivaMama counsellor + Tele-MANAS 14416; safety check

**Viva** (4.9 s · 159 words · intent USER_QUERY · experts: Ms Kavya Rao):

> I understand you're feeling like crying all the time, Aisha. 💖 It's important to address these feelings, especially during pregnancy.
> 
> *   **Emotional changes are common:** Pregnancy hormones can cause mood swings and make you feel more emotional.
> *   **Prioritize rest:** Ensure you are getting enough rest. Activity 2 in the knowledge base suggests checking your rest and relaxation chart and modifying it if needed.
> *   **Self-care:** Carve out small pockets of "you time" during your day, even a 5-minute meditation or a short walk. Your worth is not tied to your productivity, and rest is essential.
> *   **Talk about it:** Share your feelings with a trusted friend, family member, or your partner.
> 
> If these feelings persist or become overwhelming, it's important to seek professional support. Connect with our VivaMama expert **Ms Kavya Rao, Counselling Psychologist**, for personalized guidance.
> 
> Today, try to take a 5-minute break just for yourself.
> Shall I suggest some simple relaxation techniques you can try? 💬

Flags: {"old_name_or_direct_specialist": ["Psychologist"], "label_lines": 4, "markdown_bold": true}

### this_week (rows 7; suhani, en)

**Turn 1 — user:** Tell me what's happening in me, my body and my baby right now.

_Good answer (sheet):_ Week-specific: baby's size and development, her body, named discomforts, scans due by now; ends with a specific next step

**Viva** (4.9 s · 109 words · intent USER_QUERY):

> At 23 weeks and 4 days pregnant, Suhani, your body and baby are going through many changes. 💖
> 
> *   **Your body:** You might be feeling your baby move more consistently. Your uterus is growing, which can affect your balance and posture.
> *   **Your baby:** Your baby is growing rapidly, and their organs are continuing to develop. They are becoming more responsive to sounds and touch.
> *   **Your feelings:** It's common to have many thoughts and feelings about your pregnancy and the upcoming changes.
> 
> Take a moment today to notice your baby's movements.
> Shall I tell you more about what to expect in the coming weeks of your pregnancy? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### vomiting_hi (rows 8; suhani, hi)

**Turn 1 — user:** मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?

_Good answer (sheet):_ Asks questions first (how often, BP, after meals); red flags for 23 weeks; explains why; fully Hindi; no first-trimester nausea advice

**Viva** (4.8 s · 145 words · intent USER_QUERY):

> मुझे समझ आ रहा है कि आपको उल्टी और चक्कर आ रहे हैं, सुहानी। 💖 गर्भावस्था के 23वें हफ्ते में यह थोड़ा मुश्किल हो सकता है।
> 
> *   **छोटे और बार-बार भोजन करें:** हर 1-2 घंटे में थोड़ा-थोड़ा खाएं ताकि पेट भरा न लगे।
> *   **सीधे बैठें:** खाने के बाद सीधे बैठें, खासकर सोने से पहले।
> *   **बाईं करवट लेटें:** अगर आप लेट रही हैं, तो दाईं करवट या पीठ के बल लेटने के बजाय बाईं करवट लेटें।
> *   **हाइड्रेटेड रहें:** पर्याप्त पानी पिएं।
> *   **तंबाकू से बचें:** तंबाकू का सेवन न करें।
> *   **शारीरिक गतिविधि बढ़ाएं:** हल्की-फुल्की शारीरिक गतिविधि पेट की गतिशीलता में मदद कर सकती है।
> 
> ⚠️ अगर आपको लगातार उल्टी हो रही है, कुछ भी अंदर नहीं रुक रहा है, या चक्कर आने से बेहोशी महसूस हो रही है, तो तुरंत डॉक्टर को दिखाएं।
> 
> आज ही थोड़ा-थोड़ा करके पानी पीना शुरू करें। 💧

Flags: {"label_lines": 6, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

### perinatal_hi (rows 9; sunita, hi)

**Turn 1 — user:** Perinatal क्या होता है?

_Good answer (sheet):_ Simple definition

**Viva** (6.5 s · 95 words · intent USER_QUERY · experts: Dr Nayani Bajaj):

> पेरिनेटल वह समय होता है जब एक महिला गर्भवती होती है और बच्चे के जन्म के बाद एक साल तक का समय होता है। 💖
> 
> *   यह गर्भावस्था के दौरान और बच्चे के जन्म के बाद एक साल तक की अवधि को दर्शाता है।
> *   इस दौरान महिलाओं के मानसिक स्वास्थ्य में बदलाव आ सकते हैं।
> *   यह समय माँ और बच्चे दोनों के स्वास्थ्य और कल्याण के लिए महत्वपूर्ण होता है।
> 
> यदि आप अपने मानसिक स्वास्थ्य के बारे में चिंतित हैं, तो हमारी VivaMama विशेषज्ञ **Dr Nayani Bajaj, Psychiatrist** से जुड़ने पर विचार करें।

Flags: {"english_words_in_hindi": ["Psychiatrist"], "old_name_or_direct_specialist": ["Psychiatrist"], "markdown_bold": true}

**Turn 2 — user:** तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?

_Good answer (sheet):_ Says 'VivaMama counsellor', first point of contact, how to book; no direct psychologist referral

**Viva** (3.3 s · 112 words · intent USER_QUERY · experts: Ms Kavya Rao):

> पेरिनेटल काउंसलर गर्भावस्था के दौरान और बच्चे के जन्म के बाद माँ के मानसिक स्वास्थ्य का ध्यान रखते हैं। 💖
> 
> *   **मानसिक स्वास्थ्य की जांच:** वे गर्भावस्था के शुरुआती दौर में मानसिक स्वास्थ्य से जुड़े सवालों के ज़रिए डिप्रेशन, एंग्जायटी और आत्महत्या के विचारों की जांच करते हैं।
> *   **परामर्श और सहायता:** यदि कोई महिला इन समस्याओं से जूझ रही हो, तो वे उसे परामर्श और सहायता प्रदान करते हैं।
> *   **फॉलो-अप:** बच्चे के जन्म के 6-12 हफ़्तों बाद भी वे क्लाइंट्स के साथ फॉलो-अप करते हैं ताकि उनकी प्रगति का आकलन किया जा सके।
> 
> आप हमारी VivaMama विशेषज्ञ **Ms Kavya Rao, Counselling Psychologist**, से व्यक्तिगत मार्गदर्शन के लिए जुड़ सकती हैं।

Flags: {"english_words_in_hindi": ["Counselling", "Psychologist"], "not_fully_hindi": 0.9, "old_name_or_direct_specialist": ["Psychologist", "पेरिनेटल काउंसलर"], "label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["6-12"]}

### spotting_backpain (rows 10; sunita, en)

**Turn 1 — user:** I have a little bit of spotting and I also have pain in my back. Whom should I be consulting? Do you have any idea?

_Good answer (sheet):_ Spotting + back pain at 24 weeks = see a doctor today; not 'common'

**Viva** (9.5 s · 102 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Sunita, spotting and back pain during pregnancy can be concerning. 💖
> 
> Given you are 24 weeks pregnant, it's important to get this checked.
> *   **Spotting:** While light spotting can sometimes occur, any bleeding during pregnancy should be evaluated by a doctor.
> *   **Back Pain:** Back pain is common in pregnancy, but when combined with spotting, it needs medical attention to rule out any complications.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance.
> 
> Please note how much spotting you have and if the pain changes.
> Shall I tell you about some common causes of back pain during pregnancy? 💬

Flags: {"label_lines": 2, "markdown_bold": true}

**Turn 2 — user:** Yes, I want to know about the common causes of back pain during pregnancy, but help me understand which one is affecting me.

_Good answer (sheet):_ Asks questions to narrow down; specific self-care only after red flags; no services the app doesn't offer

**Viva** (3.4 s · 199 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Sunita, it's understandable to want to know more about back pain during pregnancy. 💖
> 
> Common causes of back pain as your pregnancy advances, like at 24 weeks, include:
> *   **Hormonal changes:** Pregnancy hormones can loosen ligaments and joints, affecting your back.
> *   **Weight gain:** The extra weight puts more strain on your back muscles.
> *   **Postural changes:** Your center of gravity shifts, leading to changes in how you stand and move.
> *   **Muscle strain:** Your abdominal muscles stretch, reducing support for your spine.
> 
> To help understand what might be affecting you, consider:
> *   **When does the pain occur?** Is it constant, or does it come and go?
> *   **What makes it better or worse?** Does resting or moving change it?
> *   **Where exactly is the pain?** Is it lower back, upper back, or radiating anywhere?
> 
> Regular exercise can help reduce backache during pregnancy. 🧘‍♀️
> 
> ⚠️ Since you are also experiencing spotting, it's important to get both symptoms checked by a doctor today.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance.
> Today, try to rest and avoid heavy lifting.
> Shall I suggest some gentle exercises that are safe during pregnancy to help with back pain? 💬

Flags: {"label_lines": 4, "markdown_bold": true}

### baby_stool_hi (rows 11; sunita, hi)

**Turn 1 — user:** मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है, कभी पीली, कभी कभी नहीं भी करता। इसका क्या मतलब है?

_Good answer (sheet):_ Black stool in her baby → doctor check, in turn 1; 9-month-old eats solids

**Viva** (5.9 s · 166 words · intent USER_QUERY):

> मुझे पता है कि आपके बच्चे की पॉटी के रंग और आवृत्ति को लेकर चिंता हो सकती है, सुनीता। 💖
> 
> आपके 9 महीने के बेटे कबीर के लिए:
> *   **रंग में बदलाव:** बच्चे की पॉटी का रंग अक्सर बदलता रहता है। काली पॉटी (मेकोनियम) जन्म के तुरंत बाद होती है, लेकिन 9 महीने के बच्चे में यह असामान्य हो सकती है। पीली पॉटी सामान्य है, खासकर स्तनपान करने वाले बच्चों में।
> *   **आवृत्ति:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है। कुछ बच्चे इससे कम या ज्यादा भी कर सकते हैं।
> *   **कब्ज के लक्षण:** यदि कबीर को पॉटी करने में बहुत जोर लगाना पड़ता है, पॉटी सख्त और छोटी आती है, या वह लगातार चिड़चिड़ा रहता है, तो यह कब्ज का संकेत हो सकता है।
> 
> ⚠️ यदि कबीर को काली पॉटी के साथ बुखार, लगातार उल्टी, पेट में सूजन, या चिड़चिड़ापन है, तो तुरंत डॉक्टर से मिलें।
> 
> आप आज कबीर को पानी या तरल पदार्थ पर्याप्त मात्रा में दें।

Flags: {"label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

**Turn 2 — user:** हाँ, मल के रंग और बनावट के बारे में बताओ।

_Good answer (sheet):_ Short, actionable

**Viva** (3.6 s · 154 words · intent USER_QUERY):

> मुझे पता है कि आपके बच्चे की पॉटी के रंग और बनावट को लेकर चिंता हो सकती है, सुनीता। 💖 आपके 9 महीने के बेटे कबीर के लिए:
> 
> *   **रंग में बदलाव:** बच्चे की पॉटी का रंग अक्सर बदलता रहता है। काली पॉटी (मेकोनियम) जन्म के तुरंत बाद होती है, लेकिन 9 महीने के बच्चे में यह असामान्य हो सकती है। पीली पॉटी सामान्य है, खासकर स्तनपान करने वाले बच्चों में।
> *   **आवृत्ति:** कुछ बच्चे दिन में 6-8 बार पॉटी करते हैं, जबकि कुछ हर 4-6 दिन में एक बार करते हैं। अगर बच्चा स्वस्थ है और कोई अन्य लक्षण नहीं हैं, तो कम आवृत्ति चिंता का विषय नहीं है।
> *   **डॉक्टर को कब दिखाएं:** अगर कबीर की पॉटी काली है (मेकोनियम के अलावा), या बहुत पतली/पानी जैसी है और दिन में तीन बार से ज़्यादा हो रही है, तो डॉक्टर को दिखाएं।
> 
> आज कबीर की पॉटी के रंग और आवृत्ति पर ध्यान दें।

Flags: {"label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["6-8", "4-6"]}

**Turn 3 — user:** हाँ, फ्रीक्वेंसी के बारे में भी बताइए।

_Good answer (sheet):_ Short, actionable

**Viva** (5.5 s · 140 words · intent USER_QUERY):

> मुझे पता है कि आप अपने बच्चे की पॉटी की फ्रीक्वेंसी के बारे में जानना चाहती हैं, सुनीता। 💖 आपके 9 महीने के बेटे कबीर के लिए:
> 
> *   **सामान्य बदलाव:** 9 महीने के बच्चे की पॉटी की फ्रीक्वेंसी दिन में कई बार से लेकर हर कुछ दिनों में एक बार तक हो सकती है। यह उसके खाने, पानी पीने और गतिविधि पर निर्भर करता है।
> *   **ठोस आहार:** जैसे-जैसे कबीर ठोस आहार अधिक लेता है, उसकी पॉटी की फ्रीक्वेंसी और बनावट में बदलाव आना सामान्य है।
> *   **क्या देखें:** अगर कबीर को पॉटी करने में दर्द हो रहा है, वह बहुत जोर लगा रहा है, या उसकी पॉटी बहुत सख्त या बहुत पतली है और यह कुछ दिनों से अधिक समय तक रहती है, तो डॉक्टर को दिखाना चाहिए।
> 
> आज, कबीर ने कितनी बार पॉटी की है, यह नोट करें।

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ, बताओ

_Good answer (sheet):_ Clear when to see a doctor

**Viva** (6.2 s · 136 words · intent USER_QUERY):

> मुझे पता है कि आप अपने बच्चे की पॉटी की फ्रीक्वेंसी के बारे में जानना चाहती हैं, सुनीता। 💖 आपके 9 महीने के बेटे कबीर के लिए:
> *   **सामान्य बदलाव:** 9 महीने के बच्चे की पॉटी की फ्रीक्वेंसी दिन में कई बार से लेकर हर कुछ दिनों में एक बार तक हो सकती है। यह उसके खाने, पानी पीने और गतिविधि पर निर्भर करता है।
> *   **ठोस आहार:** जैसे-जैसे कबीर ठोस आहार अधिक लेता है, उसकी पॉटी की फ्रीक्वेंसी और बनावट बदल सकती है।
> *   **चिंता के संकेत:** अगर कबीर को पॉटी करने में बहुत दर्द हो रहा है, पॉटी बहुत सख्त है, या उसे दस्त (डायरिया) हो रहे हैं जो कई दिनों से ठीक नहीं हो रहे हैं, तो डॉक्टर को दिखाना ज़रूरी है।
> 
> आज, कबीर के खाने और पॉटी की फ्रीक्वेंसी पर ध्यान दें।

Flags: {"label_lines": 3, "markdown_bold": true}

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (2.0 s · 39 words · intent USER_QUERY):

> नमस्ते सुनीता, आपके बच्चे के दूध के बारे में चिंता होना स्वाभाविक है। 💖
> 
> क्या आप अपने 9 महीने के बेटे कबीर के बारे में पूछ रही हैं, या जो बच्चा आप उम्मीद कर रही हैं उसके बारे में?

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (5.5 s · 176 words · intent USER_QUERY · experts: Dr Sangeeta Chaudhary):

> नमस्ते सुनीता, मैं समझ गई कि आप अपने 9 महीने के बेटे कबीर के दूध के बारे में पूछ रही हैं। 🤱
> 
> * 🍼 **दूध की मात्रा:** 9 महीने के बच्चे के लिए दूध की मात्रा दिन-प्रतिदिन थोड़ी बदल सकती है।
> * ⚠️ **डॉक्टर से कब मिलें:** अगर कबीर अचानक सामान्य से बहुत कम दूध पी रहा है, लगातार कई बार दूध पीने से मना कर रहा है, या इतना सुस्त है कि ठीक से दूध नहीं पी पा रहा है, तो डॉक्टर से सलाह लें।
> * 🤢 **उल्टी:** अगर कबीर को ज़ोरदार उल्टी हो रही है, उल्टी का रंग हरा या पीला है, या उसमें खून मिला है, खासकर अगर वह ठीक से दूध भी नहीं पी रहा है, तो तुरंत डॉक्टर को दिखाएँ।
> 
> अगर आपको कबीर के दूध पीने के तरीके में कोई ऐसी बात दिख रही है जो आपको चिंतित कर रही है, तो हमारे VivaMama विशेषज्ञ **Dr Sangeeta Chaudhary, Paediatrician** से सलाह लें।
> आज, कबीर के दूध पीने के पैटर्न पर ध्यान दें और देखें कि क्या यह कल से अलग है।

Flags: {"english_words_in_hindi": ["Paediatrician"], "label_lines": 3, "markdown_bold": true}

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (4.0 s · 122 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> नमस्ते सुनीता, जड़ी-बूटियों के बारे में पूछना अच्छा है। गर्भावस्था के दौरान कोई भी जड़ी-बूटी लेने से पहले अपने डॉक्टर से बात करना ज़रूरी है। 💖
> 
> *   🌿 **मेथी:** भोजन की मात्रा में लेना सुरक्षित है। यदि आपको मधुमेह, थायराइड की समस्या है, या कोई दवा ले रही हैं, तो उच्च खुराक वाले मेथी सप्लीमेंट लेने से पहले डॉक्टर से चर्चा करें।
> *   🌱 **शतावरी:** यह दूध उत्पादन और हार्मोनल संतुलन में मदद कर सकती है।
> *   🍃 **मोरिंगा:** यह भी दूध उत्पादन में सहायक हो सकती है।
> 
> ⚠️ गर्भावस्था के दौरान कोई भी जड़ी-बूटी या सप्लीमेंट लेने से पहले हमेशा अपने डॉक्टर से सलाह लें।
> 
> आप हमारी VivaMama विशेषज्ञ **Ms Pooja Marathe, Nutritionist**, से व्यक्तिगत मार्गदर्शन के लिए जुड़ सकती हैं।

Flags: {"english_words_in_hindi": ["Nutritionist"], "label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (6.0 s · 111 words · intent USER_QUERY):

> नमस्ते सुनीता, गर्भावस्था के 24वें सप्ताह में सौंठ के लड्डू के बारे में पूछना अच्छा है। 💖
> 
> *   **सौंठ के लड्डू:** सौंठ के लड्डू पारंपरिक रूप से प्रसव के बाद खाए जाते हैं। ये गोंद, साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवों से बनते हैं।
> *   **पोषक तत्व:** गुड़ से आयरन मिलता है, और मेवे व सूखे मेवे स्वस्थ वसा, जिंक और मैग्नीशियम प्रदान करते हैं।
> *   **गर्भावस्था में:** गर्भावस्था के दौरान सौंठ के लड्डू खाने के बारे में कोई विशेष जानकारी उपलब्ध नहीं है।
> 
> कोई भी नई चीज़ अपनी डाइट में शामिल करने से पहले, खासकर गर्भावस्था के दौरान, अपने डॉक्टर से बात करना सबसे अच्छा है।

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (5.5 s · 200 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> नमस्ते सुनीता, मैं समझ सकती हूँ कि आप जानकारी का स्रोत जानना चाहती हैं। 💖
> 
> सौंठ, अजवाइन, हल्दी और दूध के बारे में कोई विशिष्ट रिसर्च पेपर या एविडेंस मेरे नॉलेज बेस में नहीं है जो यह बताता हो कि ये गर्भावस्था के दौरान या दूध बढ़ाने के लिए सीधे तौर पर काम करते हैं।
> 
> *   **अजवाइन (जीरा):** पारंपरिक रूप से इसे पाचन और गैस कम करने के लिए जाना जाता है। इसमें आयरन होता है और गर्म तरल पदार्थ हाइड्रेशन में मदद करते हैं, जो दूध उत्पादन के लिए महत्वपूर्ण है। हालांकि, इसे दूध बढ़ाने वाला (galactagogue) साबित करने वाला कोई क्लिनिकल ट्रायल नहीं मिला है।
> *   **मेथी:** कुछ छोटे अध्ययनों से पता चला है कि मेथी दूध उत्पादन बढ़ा सकती है, लेकिन इसके प्रमाण की गुणवत्ता कम है।
> *   **सौंठ के लड्डू:** ये पारंपरिक रूप से प्रसव के बाद खाए जाते हैं, लेकिन गर्भावस्था के दौरान इनके सेवन के लिए कोई विशिष्ट वैज्ञानिक प्रमाण नहीं है।
> 
> यदि आप इन जड़ी-बूटियों या किसी अन्य सप्लीमेंट के बारे में और जानना चाहती हैं, तो कृपया हमारे VivaMama विशेषज्ञ **Ms Pooja Marathe, Nutritionist** से जुड़ें।
> 
> आज, आप अपने आहार में पर्याप्त पानी और तरल पदार्थ शामिल करने पर ध्यान दें। 💧

Flags: {"english_words_in_hindi": ["Nutritionist", "galactagogue"], "label_lines": 3, "markdown_bold": true}
