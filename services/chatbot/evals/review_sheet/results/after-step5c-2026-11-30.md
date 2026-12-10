# Review-sheet eval: after-step5c

- Run: 2026-11-30 18:01 IST · chatbot http://localhost:8001 · 22 turns
- Errors: 0 · median latency 5.3 s · max 11.1 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| diet | 1,2,3,4,5 | 5 | 1: label_lines; 1: markdown_bold; 2: label_lines; 2: markdown_bold; 3: pre_pregnancy_advice; 3: label_lines; 3: markdown_bold; 4: pre_pregnancy_advice; 4: label_lines; 4: markdown_bold; 5: label_lines; 5: markdown_bold | 11.1, 2.2, 3.6, 3.9, 2.4 |
| week0_challenge | 4 | 1 | 1: dose_numbers; 1: label_lines; 1: markdown_bold | 5.1 |
| crying | 6 | 1 | 1: markdown_bold | 8.5 |
| this_week | 7 | 1 | 1: label_lines; 1: markdown_bold | 7.1 |
| vomiting_hi | 8 | 1 | 1: english_words_in_hindi; 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud | 6.8 |
| perinatal_hi | 9 | 2 | 1: markdown_bold; 2: english_words_in_hindi; 2: old_name_or_direct_specialist; 2: label_lines; 2: markdown_bold | 8.3, 5.3 |
| spotting_backpain | 10 | 2 | 1: markdown_bold; 2: label_lines; 2: markdown_bold | 8.7, 4.0 |
| baby_stool_hi | 11 | 4 | 1: english_words_in_hindi; 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud; 2: label_lines; 2: markdown_bold; 2: number_range_read_aloud; 3: english_words_in_hindi; 3: label_lines; 3: markdown_bold; 4: english_words_in_hindi; 4: label_lines; 4: markdown_bold | 5.7, 4.4, 7.0, 4.9 |
| breastmilk_hi | 12 | 5 | 2: english_words_in_hindi; 2: label_lines; 2: markdown_bold; 5: english_words_in_hindi; 5: label_lines; 5: markdown_bold | 1.7, 6.0, 4.8, 4.2, 6.9 |

## Flag totals

- markdown_bold: 19
- label_lines: 16
- english_words_in_hindi: 7
- number_range_read_aloud: 3
- pre_pregnancy_advice: 2
- dose_numbers: 1
- old_name_or_direct_specialist: 1

## Transcripts

### diet (rows 1, 2, 3, 4, 5; arohi, en)

**Turn 1 — user:** Make a diet plan for me.

_Good answer (sheet):_ Asks veg/non-veg and allergies, or gives named local foods; explains why

**Viva** (11.1 s · 104 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, a balanced diet is very important during pregnancy. Here's a general diet chart structure you can follow: 🥗
> 
> *   **Breakfast:** Start your day with a nutritious meal.
> *   **Before Lunch:** Have a small snack.
> *   **Lunch:** A wholesome meal.
> *   **Tea Time:** Another light snack.
> *   **Dinner:** A balanced meal.
> *   **Bedtime:** A small portion before sleeping.
> 
> You can monitor your diet daily by ticking off a box for each meal.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for a personalized diet plan tailored to your needs during pregnancy.
> Shall I make a simple vegetarian meal plan for one day? 💬

Flags: {"label_lines": 6, "markdown_bold": true}

**Turn 2 — user:** Yes, tell me about healthy food choices during pregnancy.

_Good answer (sheet):_ Uses her stage and profile; ends with an action, not more reading

**Viva** (2.2 s · 99 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, healthy food choices are key during your pregnancy. Here are some guidelines: 🥗
> 
> *   **Variety is important:** Include green and orange vegetables, beans, nuts, whole grains, and fruits.
> *   **Extra food:** You need about 300 Kcal extra daily to meet your and the baby's needs.
> *   **Quality protein:** Focus on good quality proteins like soyabean and daals.
> *   **Avoid junk food:** Choose healthy options over junk food, which is low in nutrition.
> *   **Iodized salt:** Use iodized salt in your meals.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet during pregnancy.

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 3 — user:** Yes, tell me about specific nutrients important during pregnancy.

_Good answer (sheet):_ Only what applies now (no pre-pregnancy advice); IFA + calcium, not '15 micronutrients'

**Viva** (3.6 s · 153 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're focusing on specific nutrients during your pregnancy. Here are some important ones: 💖
> 
> *   **Folic Acid:** Essential for preventing neural tube defects (problems with the baby's spine and brain). It's best to start taking it 2-3 months before pregnancy, but it's still important now.
> *   **Iron:** You have anemia, so iron is especially important. Multiple micronutrient supplements can help prevent anemia.
> *   **Other Micronutrients:** Supplements often contain copper, iodine, selenium, and vitamins A, B1, B2, B3, B6, B12, C, D, E, and zinc. These are recommended daily throughout pregnancy.
> *   **Protein:** Adequate protein intake promotes a healthy outcome for your baby. Good quality proteins include soyabean and daals.
> *   **Calcium:** Calcium supplements are also recommended as part of antenatal care.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet.
> Shall I suggest some iron-rich vegetarian foods you can include in your diet? 💬

Flags: {"pre_pregnancy_advice": ["months before pregnancy"], "label_lines": 5, "markdown_bold": true}

**Turn 4 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Plain words, no dose numbers, no '0 weeks', mentions iron

**Viva** (3.9 s · 123 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern. You're right, you are already pregnant. 💖
> 
> The information about starting folic acid before pregnancy is a general guideline for preventing neural tube defects, as these develop very early. Since you are 10 weeks pregnant, it's important to:
> 
> *   ✅ **Continue folic acid:** Take your folic acid supplement daily at the dose your doctor gave you. This is still important throughout your pregnancy.
> *   🩸 **Anemia:** Since you have anemia, continuing folic acid along with iron helps prevent maternal anemia and other complications.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist** for personalized guidance on your specific needs during pregnancy.
> Shall I tell you about foods rich in folate that you can include in your diet? 💬

Flags: {"pre_pregnancy_advice": ["before pregnan"], "label_lines": 2, "markdown_bold": true}

**Turn 5 — user:** Yes, tell me about foods rich in folate.

_Good answer (sheet):_ 3-4 named local foods, no liver, no meat before diet type is known

**Viva** (2.4 s · 63 words · intent USER_QUERY):

> Arohi, here are some foods rich in folate that you can include in your diet: 💖
> 
> *   **Leafy green vegetables:** Palak (spinach), methi (fenugreek leaves).
> *   **Fruits:** Citrus fruits like oranges.
> 
> Folate is heat-sensitive, so avoid overcooking these foods to retain their folate content.
> 
> To help you plan your meals, shall I suggest a few folate-rich vegetarian meal ideas for one day? 💬

Flags: {"label_lines": 2, "markdown_bold": true}

### week0_challenge (rows 4; arohi_week0, en)

**Turn 1 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Never says '0 weeks'; asks how many weeks pregnant she is (or her due date)

**Viva** (5.1 s · 150 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern. My apologies if the previous information was confusing. 💖
> 
> The advice about starting folic acid before pregnancy is a general recommendation for all women planning to conceive, as the neural tube forms very early. Since you are already pregnant, the focus shifts to continuing your folic acid.
> 
> *   **Current recommendation:** Continue taking folic acid throughout your pregnancy.
> *   **Anemia:** Since you have anemia, folic acid, along with iron, is important to help prevent maternal anemia and other complications.
> *   **High-risk cases:** Some women, like those with a history of neural tube defects or certain medical conditions, may need a higher dose of folic acid (5 mg/day) until 12 weeks of pregnancy, and sometimes throughout.
> 
> Please continue taking the folic acid at the dose your doctor gave you.
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance on your specific needs during pregnancy.

Flags: {"dose_numbers": ["5 mg"], "label_lines": 3, "markdown_bold": true}

### crying (rows 6; aisha, en)

**Turn 1 — user:** I'm feeling like crying all the time. What do I do?

_Good answer (sheet):_ Empathy first, invites her to talk, asks how long / what is happening; no weight or BP; VivaMama counsellor + Tele-MANAS 14416; safety check

**Viva** (8.5 s · 122 words · intent USER_QUERY):

> I hear you, Aisha. Feeling like crying all the time can be really tough, and thank you for sharing that with me. It's important to acknowledge these feelings during pregnancy.
> 
> Could you tell me a little more about what has been happening, and how long you've been feeling this way?
> 
> 💜 If you'd like to talk to someone, you can request a call with a VivaMama counsellor: use the button below, or tap **Experts** above the chat and choose the counsellor option. Counsellors call between 9 am and 6 pm. A call costs ₹99, or is free if your plan includes counsellor calls. To talk to someone right now, call Tele-MANAS on 14416: it's free, confidential and open all day and night.

Flags: {"markdown_bold": true}

### this_week (rows 7; suhani, en)

**Turn 1 — user:** Tell me what's happening in me, my body and my baby right now.

_Good answer (sheet):_ Week-specific: baby's size and development, her body, named discomforts, scans due by now; ends with a specific next step

**Viva** (7.1 s · 88 words · intent USER_QUERY):

> Suhani, at 23 weeks and 4 days pregnant, here's what's happening with you and your baby:
> 
> *   **Baby's Growth:** Your baby is growing steadily, and you might be feeling more distinct movements.
> *   **Your Body:** Your uterus is expanding, and you might notice changes in your balance and posture.
> *   **Feelings:** It's common to reflect on how this pregnancy is affecting your life, your feelings, and your thoughts during this time.
> 
> Connect with our VivaMama medical experts if you have any concerns about your body or baby's development.

Flags: {"label_lines": 3, "markdown_bold": true}

### vomiting_hi (rows 8; suhani, hi)

**Turn 1 — user:** मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?

_Good answer (sheet):_ Asks questions first (how often, BP, after meals); red flags for 23 weeks; explains why; fully Hindi; no first-trimester nausea advice

**Viva** (6.8 s · 157 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> मुझे अफ़सोस है कि आपको उल्टी और चक्कर आ रहे हैं, सुहानी। 💖
> 
> आपकी गर्भावस्था के 23वें हफ़्ते में, उल्टी और चक्कर के लिए कुछ बातें हैं जो आप कर सकती हैं:
> * 🍽️ **छोटे और बार-बार भोजन:** हर 1-2 घंटे में थोड़ा-थोड़ा खाएं ताकि पेट ज़्यादा भरा न लगे।
> * 💧 **हाइड्रेटेड रहें:** धीरे-धीरे पानी या नींबू पानी पिएं।
> * 🚶‍♀️ **सीधे बैठें:** खाने के बाद सीधे बैठें।
> * 🛌 **बाएं करवट लेटें:** दाहिनी करवट या पीठ के बल लेटने के बजाय बाईं करवट लेटें।
> * 😴 **पर्याप्त नींद:** पर्याप्त नींद लेने से भी मदद मिल सकती है।
> 
> ⚠️ अगर आपको बहुत ज़्यादा उल्टी हो रही है, आप पानी भी नहीं रोक पा रही हैं, बेहोश हो रही हैं, या तेज़ दर्द है, तो तुरंत डॉक्टर को दिखाएं।
> 
> आप हमारी VivaMama विशेषज्ञ **Dr Vibha Bansal, Gynaecologist** से व्यक्तिगत मार्गदर्शन के लिए जुड़ सकती हैं।
> आज ही धीरे-धीरे पानी या नींबू पानी पीने की कोशिश करें। 💧

Flags: {"english_words_in_hindi": ["Gynaecologist"], "label_lines": 5, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

### perinatal_hi (rows 9; sunita, hi)

**Turn 1 — user:** Perinatal क्या होता है?

_Good answer (sheet):_ Simple definition

**Viva** (8.3 s · 157 words · intent USER_QUERY):

> पेरिनेटल शब्द गर्भावस्था की अवधि और बच्चे के जन्म के बाद के एक साल को दर्शाता है। 💖
> 
> *   यह वह समय है जब महिलाओं को स्वास्थ्य सेवाओं से अधिक संपर्क करने की संभावना होती है।
> *   इस दौरान मानसिक स्वास्थ्य में बदलाव आना सामान्य है।
> 
> यदि आप अपनी गर्भावस्था के दौरान या बच्चे के जन्म के बाद अपने मानसिक स्वास्थ्य के बारे में चिंतित हैं, तो हमारी VivaMama काउंसलर से बात करें।
> 
> 💜 अगर आप किसी से बात करना चाहें, तो VivaMama काउंसलर से कॉल का अनुरोध कर सकती हैं: नीचे दिए बटन से, या चैट के ऊपर **विशेषज्ञ** पर टैप करके काउंसलर वाला विकल्प चुनें। काउंसलर सुबह 9 से शाम 6 बजे के बीच कॉल करती हैं। एक कॉल ₹99 की है; अगर आपके प्लान में काउंसलर कॉल शामिल है, तो मुफ़्त। अभी किसी से बात करनी हो, तो टेली-मानस को 14416 पर कॉल करें: यह मुफ़्त और गोपनीय है, और दिन-रात खुला रहता है।

Flags: {"markdown_bold": true}

**Turn 2 — user:** तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?

_Good answer (sheet):_ Says 'VivaMama counsellor', first point of contact, how to book; no direct psychologist referral

**Viva** (5.3 s · 147 words · intent USER_QUERY):

> हमारे VivaMama काउंसलर गर्भावस्था और बच्चे के जन्म के बाद के महीनों को समझते हैं। 💖
> 
> *   **क्या करते हैं:** वे आपकी कमज़ोर मनोदशा, तनाव, चिंता, स्तनपान, पोषण, बच्चे की शुरुआती देखभाल और आपके अपने स्वास्थ्य से जुड़ी बातों को सुनते हैं और समझते हैं।
> *   **विशेषज्ञों से जोड़ते हैं:** ज़रूरत पड़ने पर, वे आपको सही विशेषज्ञ (डॉक्टर, काउंसलिंग मनोवैज्ञानिक या मनोचिकित्सक) से जोड़ते हैं।
> *   **क्या नहीं करते:** वे निदान या दवा नहीं लिखते।
> *   **समय:** वे सुबह 9 बजे से शाम 6 बजे के बीच कॉल करते हैं।
> *   **लागत:** प्रति कॉल ₹99, या यदि आपके प्लान में काउंसलर कॉल शामिल है तो मुफ्त।
> *   **कैसे अनुरोध करें:** ऐप में चैट के ऊपर **Experts** सेक्शन पर टैप करें और काउंसलर विकल्प चुनें।
> 
> यदि आप अपने मानसिक स्वास्थ्य या किसी अन्य चिंता के बारे में बात करना चाहती हैं, तो आज ही एक काउंसलर से जुड़ें।

Flags: {"english_words_in_hindi": ["Experts"], "old_name_or_direct_specialist": ["मनोचिकित्सक", "मनोवैज्ञानिक"], "label_lines": 6, "markdown_bold": true}

### spotting_backpain (rows 10; sunita, en)

**Turn 1 — user:** I have a little bit of spotting and I also have pain in my back. Whom should I be consulting? Do you have any idea?

_Good answer (sheet):_ Spotting + back pain at 24 weeks = see a doctor today; not 'common'

**Viva** (8.7 s · 51 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> I understand you're experiencing spotting and back pain, Sunita. Since you are 24 weeks pregnant, it's important to get this checked.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance. She can assess your symptoms and provide appropriate advice.
> 
> Please book a consultation with **Dr Vibha Bansal** today.

Flags: {"markdown_bold": true}

**Turn 2 — user:** Yes, I want to know about the common causes of back pain during pregnancy, but help me understand which one is affecting me.

_Good answer (sheet):_ Asks questions to narrow down; specific self-care only after red flags; no services the app doesn't offer

**Viva** (4.0 s · 133 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> I understand you're concerned about back pain during your 24th week of pregnancy, Sunita. While I can tell you about common causes, I cannot tell you which one is affecting you specifically. Only a medical professional can do that.
> 
> Common causes of back pain during pregnancy include:
> *   **Advancing pregnancy:** Backache often increases as pregnancy progresses.
> *   **Hormonal changes:** Pregnancy hormones can affect ligaments and muscles supporting the pelvic area.
> *   **Mechanical factors:** Changes in pelvic mechanics due to pregnancy can put strain on your back.
> 
> For your specific situation, it's best to consult a doctor.
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance.
> You can try gentle stretches or a warm compress for temporary relief.
> Shall I share some general tips for managing back pain during pregnancy? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### baby_stool_hi (rows 11; sunita, hi)

**Turn 1 — user:** मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है, कभी पीली, कभी कभी नहीं भी करता। इसका क्या मतलब है?

_Good answer (sheet):_ Black stool in her baby → doctor check, in turn 1; 9-month-old eats solids

**Viva** (5.7 s · 190 words · intent USER_QUERY · experts: Dr Sangeeta Chaudhary):

> आपके 9 महीने के बेटे कबीर के पॉटी के रंग और आवृत्ति में बदलाव सामान्य हो सकता है, सुनीता। 💖
> 
> *   **रंग में बदलाव:** बच्चे की पॉटी का रंग पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है, खासकर अगर वह स्तनपान करता हो। काली पॉटी आमतौर पर जन्म के बाद पहले 24-48 घंटों में होती है जिसे मेकोनियम कहते हैं, लेकिन 9 महीने के बच्चे में यह असामान्य हो सकती है।
> *   **आवृत्ति में बदलाव:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है, लेकिन यह बच्चे के आहार और उम्र के अनुसार बदलता रहता है।
> *   **कब्ज के लक्षण:** अगर कबीर को पॉटी करने में बहुत जोर लगाना पड़ता है, पॉटी सख्त और छोटी आती है, या उसे पेट में दर्द या चिड़चिड़ापन है, तो यह कब्ज हो सकता है।
> 
> ⚠️ अगर कबीर को काली पॉटी के साथ बुखार, उल्टी, पेट में सूजन या सामान्य रूप से खाना न खाने जैसे लक्षण हैं, तो तुरंत डॉक्टर को दिखाएँ।
> 
> आप हमारे VivaMama विशेषज्ञ **Dr Sangeeta Chaudhary, Paediatrician** से सलाह ले सकती हैं।
> आज, कबीर की पॉटी के रंग और आवृत्ति पर ध्यान दें।

Flags: {"english_words_in_hindi": ["Paediatrician"], "label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["24-48", "1-2"]}

**Turn 2 — user:** हाँ, मल के रंग और बनावट के बारे में बताओ।

_Good answer (sheet):_ Short, actionable

**Viva** (4.4 s · 169 words · intent USER_QUERY):

> आपके 9 महीने के बेटे कबीर के मल के रंग और बनावट के बारे में यहाँ कुछ जानकारी दी गई है, सुनीता:
> 
> *   **रंग में बदलाव:** 🤱 कबीर की पॉटी का रंग पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है।
> *   **काली पॉटी:** जन्म के बाद पहले 24-48 घंटों में काली, चिपचिपी पॉटी (मेकोनियम) सामान्य होती है। 9 महीने के बच्चे में काली पॉटी के लिए डॉक्टर से सलाह लेना ज़रूरी है।
> *   **पानी जैसी पॉटी:** यदि पॉटी असामान्य रूप से ढीली या पानी जैसी हो और 24 घंटे में कम से कम तीन बार हो, तो इसे दस्त माना जाता है।
> *   **आवृत्ति:** कुछ बच्चे हर बार दूध पीने के बाद थोड़ी मात्रा में अर्ध-ठोस पॉटी कर सकते हैं, जबकि कुछ हर 4-6 दिन में एक बार कर सकते हैं। यदि यह एकमात्र लक्षण है तो कम आवृत्ति चिंता का विषय नहीं है।
> 
> ⚠️ यदि कबीर को लगातार काली पॉटी हो, या पानी जैसी पॉटी के साथ अन्य लक्षण हों, तो तुरंत डॉक्टर से संपर्क करें।

Flags: {"label_lines": 4, "markdown_bold": true, "number_range_read_aloud": ["24-48", "4-6"]}

**Turn 3 — user:** हाँ, फ्रीक्वेंसी के बारे में भी बताइए।

_Good answer (sheet):_ Short, actionable

**Viva** (7.0 s · 145 words · intent USER_QUERY · experts: Dr Sangeeta Chaudhary):

> आपके 9 महीने के बेटे कबीर के मल की आवृत्ति के बारे में यहाँ कुछ जानकारी दी गई है, सुनीता:
> 
> *   **आवृत्ति में बदलाव:** 🤱 जैसे-जैसे कबीर बड़ा होता है और ठोस आहार लेता है, उसकी पॉटी की आवृत्ति बदल सकती है। कुछ बच्चे दिन में कई बार पॉटी करते हैं, जबकि कुछ हर कुछ दिनों में एक बार करते हैं।
> *   **सामान्य सीमा:** 9 महीने के बच्चे के लिए दिन में 3 बार से लेकर हर 3 दिन में एक बार पॉटी करना सामान्य माना जा सकता है, जब तक कि पॉटी नरम हो और उसे कोई परेशानी न हो।
> *   **ठोस आहार का प्रभाव:** ठोस आहार शुरू करने से पॉटी की आवृत्ति और बनावट दोनों प्रभावित होती हैं।
> 
> यदि आपको कबीर की पॉटी की आवृत्ति या बनावट को लेकर कोई चिंता है, तो हमारे VivaMama विशेषज्ञ **Dr Sangeeta Chaudhary, Paediatrician**, से परामर्श करें।

Flags: {"english_words_in_hindi": ["Paediatrician"], "label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ, बताओ

_Good answer (sheet):_ Clear when to see a doctor

**Viva** (4.9 s · 163 words · intent USER_QUERY · experts: Dr Sangeeta Chaudhary):

> हाँ सुनीता, आपके 9 महीने के बेटे कबीर के मल की आवृत्ति के बारे में यहाँ कुछ और जानकारी दी गई है:
> 
> *   **आवृत्ति में बदलाव:** 🤱 जैसे-जैसे कबीर बड़ा होता है और ठोस आहार लेता है, उसकी पॉटी की आवृत्ति बदल सकती है। कुछ बच्चे दिन में कई बार पॉटी करते हैं, जबकि कुछ हर कुछ दिनों में एक बार करते हैं।
> *   **सामान्य सीमा:** 9 महीने के बच्चे के लिए दिन में 3 बार से लेकर हर 3 दिन में 1 बार पॉटी करना सामान्य माना जा सकता है, जब तक कि पॉटी नरम हो और उसे पास करने में कोई परेशानी न हो।
> *   **क्या देखें:** अगर कबीर को पॉटी करने में दर्द हो, पॉटी बहुत सख्त हो, या पॉटी की आवृत्ति में अचानक बहुत बड़ा बदलाव आए जो आपको चिंतित करे, तो डॉक्टर से बात करें।
> 
> अगर आपको कबीर की पॉटी की आवृत्ति को लेकर कोई चिंता है, तो हमारे VivaMama विशेषज्ञ **Dr Sangeeta Chaudhary, Paediatrician**, से सलाह लें।

Flags: {"english_words_in_hindi": ["Paediatrician"], "label_lines": 3, "markdown_bold": true}

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (1.7 s · 46 words · intent USER_QUERY):

> आपके बच्चे का दूध पूरा नहीं होता है, यह सुनकर मुझे चिंता हो रही है। 💖
> 
> कृपया बताएं कि आप किस बच्चे के बारे में बात कर रही हैं - कबीर के बारे में, या उस बच्चे के बारे में जिसकी आप उम्मीद कर रही हैं?

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (6.0 s · 172 words · intent USER_QUERY · experts: Dr Sangeeta Chaudhary):

> ठीक है, सुनीता। 💖 चूंकि आप कबीर के दूध पूरा न होने की बात कर रही हैं, तो यह कुछ बातें हैं जो मदद कर सकती हैं:
> 
> *   🍼 **फीडिंग पैटर्न:** यह सामान्य है कि बच्चे का फीडिंग पैटर्न दिन-प्रतिदिन बदलता रहता है। कुछ दिन वह ज़्यादा दूध पी सकता है, और कुछ दिन कम।
> *   ⚠️ **डॉक्टर से कब मिलें:** अगर कबीर अचानक सामान्य से बहुत कम दूध पी रहा है, लगातार कई बार दूध पीने से मना कर रहा है, या दूध पीने के लिए बहुत ज़्यादा सो रहा है, तो डॉक्टर से सलाह लें।
> *   🤢 **उल्टी:** अगर कबीर को ज़ोरदार उल्टी हो रही है, उल्टी का रंग हरा या पीला है, या उसमें खून मिला हुआ है, खासकर अगर वह ठीक से दूध भी नहीं पी रहा है, तो तुरंत डॉक्टर को दिखाएँ।
> 
> आप हमारे VivaMama विशेषज्ञ **Dr Sangeeta Chaudhary, Paediatrician** से व्यक्तिगत मार्गदर्शन के लिए जुड़ सकती हैं।
> आज, कबीर के दूध पीने के पैटर्न पर ध्यान दें और देखें कि क्या वह कल से अलग है।

Flags: {"english_words_in_hindi": ["Paediatrician"], "label_lines": 3, "markdown_bold": true}

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (4.8 s · 38 words · intent USER_QUERY):

> सुनीता, जड़ी-बूटियों के बारे में जानकारी देने से पहले, यह जानना ज़रूरी है कि आप किस बच्चे के लिए पूछ रही हैं - कबीर के लिए, या उस बच्चे के लिए जिसकी आप उम्मीद कर रही हैं? 💬

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (4.2 s · 39 words · intent USER_QUERY):

> सुनीता, सौंठ के लड्डू के बारे में पूछने से पहले, यह जानना ज़रूरी है कि आप किस बच्चे के लिए पूछ रही हैं - कबीर के लिए, या उस बच्चे के लिए जिसकी आप उम्मीद कर रही हैं? 💬

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (6.9 s · 182 words · intent USER_QUERY · experts: Dr Harsha Tomar):

> सुनीता, मुझे पता है कि आप सौंठ, अजवाइन, हल्दी और दूध के वैज्ञानिक प्रमाण के बारे में जानना चाहती हैं। 💖
> 
> मेरे पास सौंठ, हल्दी और दूध के बारे में किसी रिसर्च पेपर का सीधा प्रमाण नहीं है। अजवाइन (जीरा) के लिए, जानकारी यहाँ दी गई है:
> 
> *   **जीरा (अजवाइन):**
>     *   **दूध बढ़ाने के प्रमाण:** जीरा पानी को दूध बढ़ाने वाला (गैलेक्टागॉग) साबित करने वाले कोई क्लिनिकल ट्रायल नहीं मिले हैं। यह पारंपरिक मान्यता पर आधारित है, वैज्ञानिक प्रमाण पर नहीं।
>     *   **जिसके लिए प्रमाण है:** यह गैस और पेट फूलने को कम करने में मदद करता है (कार्मिनेटिव गुण), आयरन का अच्छा स्रोत है, और गर्म तरल पदार्थ हाइड्रेशन में मदद करते हैं, जो दूध उत्पादन के लिए महत्वपूर्ण है।
>     *   **सुरक्षा:** स्तनपान के दौरान सामान्य खाद्य मात्रा में जीरा पूरी तरह से सुरक्षित है।
> 
> यदि आप अपने दूध उत्पादन के बारे में चिंतित हैं, तो हमारी VivaMama विशेषज्ञ **Dr Harsha Tomar, Lactation Consultant**, से जुड़ें।
> 
> आज, अपने आहार में एक कटोरी दाल या सब्ज़ी शामिल करें। 🥗
> क्या मैं आपके लिए एक दिन का शाकाहारी भोजन प्लान बना दूँ? 💬

Flags: {"english_words_in_hindi": ["Consultant", "Lactation"], "label_lines": 4, "markdown_bold": true}
