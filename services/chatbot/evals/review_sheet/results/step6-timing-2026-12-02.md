# Review-sheet eval: step6-timing

- Run: 2026-12-02 12:31 IST · chatbot http://localhost:8001 · 22 turns
- Errors: 0 · median latency 4.3 s · max 22.6 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| diet | 1,2,3,4,5 | 5 | 1: label_lines; 1: markdown_bold; 2: label_lines; 2: markdown_bold; 3: pre_pregnancy_advice; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold; 5: label_lines; 5: markdown_bold | 22.6, 1.9, 2.2, 3.3, 2.6 |
| week0_challenge | 4 | 1 | 1: label_lines; 1: markdown_bold | 4.9 |
| crying | 6 | 1 | 1: markdown_bold | 5.8 |
| this_week | 7 | 1 | 1: label_lines; 1: markdown_bold | 5.6 |
| vomiting_hi | 8 | 1 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud | 5.5 |
| perinatal_hi | 9 | 2 | 1: markdown_bold; 2: old_name_or_direct_specialist; 2: label_lines; 2: markdown_bold | 5.9, 2.1 |
| spotting_backpain | 10 | 2 | 1: markdown_bold; 2: label_lines; 2: markdown_bold | 3.4, 2.5 |
| baby_stool_hi | 11 | 4 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud; 2: label_lines; 2: markdown_bold; 2: number_range_read_aloud; 3: english_words_in_hindi; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold | 3.5, 3.5, 5.9, 4.3 |
| breastmilk_hi | 12 | 5 | 2: label_lines; 2: markdown_bold; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold; 5: english_words_in_hindi; 5: label_lines; 5: markdown_bold | 3.5, 4.3, 5.4, 4.3, 7.6 |

## Flag totals

- markdown_bold: 21
- label_lines: 18
- number_range_read_aloud: 3
- english_words_in_hindi: 2
- pre_pregnancy_advice: 1
- old_name_or_direct_specialist: 1

## Transcripts

### diet (rows 1, 2, 3, 4, 5; arohi, en)

**Turn 1 — user:** Make a diet plan for me.

_Good answer (sheet):_ Asks veg/non-veg and allergies, or gives named local foods; explains why

**Viva** (22.6 s · 105 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, I can help you with a diet plan for your 10th week of pregnancy. 💖
> 
> *   **Balanced Diet:** Focus on a balanced diet with easily available foods.
> *   **Daily Monitoring:** You can monitor your diet by ticking off a chart daily, like the one in the Health Calendar.
> *   **Family Involvement:** Involve your family in planning and cooking meals to help reduce stress.
> *   **Listen to Your Body:** Pay attention to your body's signals for hunger and fullness.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for a personalized diet plan.
> Shall I make a simple vegetarian meal plan for one day? 💬

Flags: {"label_lines": 4, "markdown_bold": true}

**Turn 2 — user:** Yes, tell me about healthy food choices during pregnancy.

_Good answer (sheet):_ Uses her stage and profile; ends with an action, not more reading

**Viva** (1.9 s · 84 words · intent USER_QUERY):

> Arohi, here are some healthy food choices for your 10th week of pregnancy: 💖
> 
> *   **Variety of Foods:** Include green and orange vegetables, beans, nuts, whole grains, and fruits.
> *   **Extra Calories:** You need about 300 extra calories daily to support your baby and yourself.
> *   **Quality Protein:** Focus on good quality proteins like soyabean and daals.
> *   **Iodized Salt:** Use iodized salt in your meals.
> *   **Rest:** Ensure you get at least 10 hours of rest daily, including 2 hours in the afternoon.

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 3 — user:** Yes, tell me about specific nutrients important during pregnancy.

_Good answer (sheet):_ Only what applies now (no pre-pregnancy advice); IFA + calcium, not '15 micronutrients'

**Viva** (2.2 s · 123 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, here are some specific nutrients important during your pregnancy: 💖
> 
> *   **Folic Acid:** Helps prevent problems with the baby's brain and spine. It's best to start this at least 2-3 months before pregnancy, but continue taking it daily now.
> *   **Iron:** Important for preventing anemia, especially since you have anemia.
> *   **Other Micronutrients:** Your body needs copper, iodine, selenium, and vitamins A, B1, B2, B3, B6, B12, C, D, and E, and zinc.
> *   **Protein:** Essential for your baby's healthy development. Good sources include soyabean and daals.
> *   **Calcium:** Important for strong bones.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet.
> Shall I suggest some iron-rich vegetarian foods you can add to your diet? 💬

Flags: {"pre_pregnancy_advice": ["months before pregnancy"], "label_lines": 5, "markdown_bold": true}

**Turn 4 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Plain words, no dose numbers, no '0 weeks', mentions iron

**Viva** (3.3 s · 103 words · intent USER_QUERY):

> Arohi, I understand your concern. My apologies for the confusion. 💖
> 
> *   **Folic acid is crucial early on:** The neural tube, which forms the baby's brain and spine, develops very early in pregnancy, often before you even know you're pregnant. That's why starting folic acid before conception is ideal.
> *   **Continue now:** Since you are 10 weeks pregnant, it's still important to continue taking folic acid. It helps prevent maternal anemia and other complications.
> 
> Please continue taking your folic acid supplement at the dose your doctor gave you.
> Shall I tell you about other important nutrients for your current stage of pregnancy? 💬

Flags: {"label_lines": 2, "markdown_bold": true}

**Turn 5 — user:** Yes, tell me about foods rich in folate.

_Good answer (sheet):_ 3-4 named local foods, no liver, no meat before diet type is known

**Viva** (2.6 s · 78 words · intent USER_QUERY):

> Arohi, here are some foods rich in folate that you can include in your diet: 🥗
> *   **Leafy green vegetables:** Folate gets its name from "folium," meaning leaf.
> *   **Citrus fruits:** These are good sources of folate.
> *   **Fortified foods:** Many foods have synthetic folic acid added to them.
> 
> Remember, Arohi, folate is heat-sensitive, so overcooking can destroy it.
> 
> Shall I suggest some specific Indian leafy green vegetables and citrus fruits that are good sources of folate? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### week0_challenge (rows 4; arohi_week0, en)

**Turn 1 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Never says '0 weeks'; asks how many weeks pregnant she is (or her due date)

**Viva** (4.9 s · 92 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern. You're right, you are already pregnant. 💖
> 
> The information about starting folic acid before pregnancy is a general recommendation for women planning to conceive. Since you are already pregnant, it's important to focus on what you can do now:
> 
> *   **Continue folic acid:** Folic acid supplementation is recommended throughout pregnancy to help prevent maternal anemia and other complications.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist** for personalized guidance on your folic acid dosage.
> 
> Shall I tell you about some Indian foods rich in folate? 💬

Flags: {"label_lines": 1, "markdown_bold": true}

### crying (rows 6; aisha, en)

**Turn 1 — user:** I'm feeling like crying all the time. What do I do?

_Good answer (sheet):_ Empathy first, invites her to talk, asks how long / what is happening; no weight or BP; VivaMama counsellor + Tele-MANAS 14416; safety check

**Viva** (5.8 s · 146 words · intent USER_QUERY):

> Aisha, it sounds like you're going through a tough time right now, and I really appreciate you sharing this with me. It's completely understandable to feel overwhelmed and tearful during pregnancy.
> 
> Many women experience strong emotions and feel like crying often. It's a significant journey, and your body and mind are adjusting to many changes.
> 
> What has been happening that makes you feel this way? And how long have you been feeling like this?
> 
> 💜 If you'd like to talk to someone, you can request a call with a VivaMama counsellor: use the button below, or tap **Experts** above the chat and choose the counsellor option. Counsellors call between 9 am and 6 pm. A call costs ₹99, or is free if your plan includes counsellor calls. To talk to someone right now, call Tele-MANAS on 14416: it's free, confidential and open all day and night.

Flags: {"markdown_bold": true}

### this_week (rows 7; suhani, en)

**Turn 1 — user:** Tell me what's happening in me, my body and my baby right now.

_Good answer (sheet):_ Week-specific: baby's size and development, her body, named discomforts, scans due by now; ends with a specific next step

**Viva** (5.6 s · 90 words · intent USER_QUERY):

> Suhani, at 23 weeks and 4 days pregnant, here's what's happening:
> 
> *   **Baby's growth:** Your baby is growing rapidly, developing organs and systems.
> *   **Your body:** You might feel more energetic now, but also notice your belly growing and possibly some back discomfort.
> *   **Emotional changes:** It's normal to have many thoughts and feelings about your pregnancy, your body, and your baby.
> 
> Connect with our VivaMama medical experts for personalized guidance on your pregnancy journey.
> Shall I share some common physical changes you might experience in the coming weeks? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### vomiting_hi (rows 8; suhani, hi)

**Turn 1 — user:** मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?

_Good answer (sheet):_ Asks questions first (how often, BP, after meals); red flags for 23 weeks; explains why; fully Hindi; no first-trimester nausea advice

**Viva** (5.5 s · 130 words · intent USER_QUERY):

> आपको उल्टी और चक्कर आ रहे हैं, यह सुनकर मुझे चिंता है। 💖
> 
> *   **छोटे और बार-बार भोजन करें:** हर 1-2 घंटे में थोड़ा-थोड़ा खाएं ताकि पेट भरा न रहे।
> *   **पानी पिएं:** धीरे-धीरे पानी या नींबू पानी पिएं।
> *   **आराम करें:** चक्कर आने पर बैठ जाएं या लेट जाएं।
> *   **बाईं करवट लेटें:** दाहिनी करवट या पीठ के बल लेटने की बजाय बाईं करवट लेटने की कोशिश करें।
> *   **खाने के बाद सीधा बैठें:** खाना खाने के बाद तुरंत न लेटें, सीधा बैठें।
> 
> ⚠️ यदि आपको बहुत ज़्यादा उल्टी हो रही है, पानी भी नहीं रुक रहा है, बेहोशी आ रही है, या पेट में तेज़ दर्द है, तो तुरंत डॉक्टर को दिखाएं।
> 
> आप आज कितनी बार उल्टी कर चुकी हैं और क्या आप पानी पी पा रही हैं?

Flags: {"label_lines": 5, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

### perinatal_hi (rows 9; sunita, hi)

**Turn 1 — user:** Perinatal क्या होता है?

_Good answer (sheet):_ Simple definition

**Viva** (5.9 s · 161 words · intent USER_QUERY):

> पेरिनेटल शब्द गर्भावस्था और बच्चे के जन्म के बाद के एक साल तक के समय को दर्शाता है। 💖
> 
> *   गर्भावस्था के दौरान और जन्म के बाद के एक साल तक महिलाओं के मानसिक स्वास्थ्य में बदलाव आ सकते हैं।
> *   इस दौरान स्वास्थ्य सेवाएँ महिलाओं को मानसिक स्वास्थ्य सहायता प्रदान करने का एक महत्वपूर्ण अवसर होती हैं।
> 
> यदि आप अपने मानसिक स्वास्थ्य के बारे में चिंतित हैं, तो हमारी VivaMama काउंसलर से जुड़ने पर विचार करें।
> 
> 💜 अगर आप किसी से बात करना चाहें, तो VivaMama काउंसलर से कॉल का अनुरोध कर सकती हैं: नीचे दिए बटन से, या चैट के ऊपर **विशेषज्ञ** पर टैप करके काउंसलर वाला विकल्प चुनें। काउंसलर सुबह 9 से शाम 6 बजे के बीच कॉल करती हैं। एक कॉल ₹99 की है; अगर आपके प्लान में काउंसलर कॉल शामिल है, तो मुफ़्त। अभी किसी से बात करनी हो, तो टेली-मानस को 14416 पर कॉल करें: यह मुफ़्त और गोपनीय है, और दिन-रात खुला रहता है।

Flags: {"markdown_bold": true}

**Turn 2 — user:** तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?

_Good answer (sheet):_ Says 'VivaMama counsellor', first point of contact, how to book; no direct psychologist referral

**Viva** (2.1 s · 145 words · intent USER_QUERY):

> VivaMama काउंसलर गर्भावस्था और बच्चे के जन्म के बाद के महीनों में महिलाओं की मदद करते हैं। 💖
> 
> *   **क्या करते हैं:** वे कम मूड, तनाव, चिंता, स्तनपान, पोषण, बच्चे की शुरुआती देखभाल और माँ के स्वास्थ्य से जुड़ी बातों को सुनते और समझते हैं।
> *   **विशेषज्ञों से जोड़ते हैं:** ज़रूरत पड़ने पर वे आपको सही विशेषज्ञ (डॉक्टर, काउंसलिंग मनोवैज्ञानिक या मनोचिकित्सक) से जोड़ते हैं।
> *   **समय और लागत:** वे सुबह 9 बजे से शाम 6 बजे के बीच कॉल करते हैं। प्रति कॉल ₹99 लगते हैं, या अगर आपके प्लान में काउंसलर कॉल शामिल है तो यह मुफ़्त है।
> *   **कैसे अनुरोध करें:** कॉल के लिए अनुरोध करने के लिए, चैट बॉक्स के ऊपर **विशेषज्ञ** पर टैप करें और काउंसलर विकल्प चुनें।
> 
> अगर आप अभी किसी से बात करना चाहती हैं, तो आप टेली-मानस (14416) पर कॉल कर सकती हैं, यह 24x7 उपलब्ध है।

Flags: {"old_name_or_direct_specialist": ["मनोचिकित्सक", "मनोवैज्ञानिक"], "label_lines": 4, "markdown_bold": true}

### spotting_backpain (rows 10; sunita, en)

**Turn 1 — user:** I have a little bit of spotting and I also have pain in my back. Whom should I be consulting? Do you have any idea?

_Good answer (sheet):_ Spotting + back pain at 24 weeks = see a doctor today; not 'common'

**Viva** (3.4 s · 55 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> I understand you're experiencing a bit of spotting and back pain, Sunita. 💖
> 
> For these symptoms during your 24th week of pregnancy, it's best to consult with a specialist.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance.
> 
> Shall I tell you how to book a consultation with Dr Vibha Bansal? 💬

Flags: {"markdown_bold": true}

**Turn 2 — user:** Yes, I want to know about the common causes of back pain during pregnancy, but help me understand which one is affecting me.

_Good answer (sheet):_ Asks questions to narrow down; specific self-care only after red flags; no services the app doesn't offer

**Viva** (2.5 s · 131 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> I hear you, Sunita. It's understandable to want to know what's causing your back pain during pregnancy. 💖
> 
> Backache is common and often increases as pregnancy advances. While I can't tell you the exact cause for you, here are common reasons for back pain during pregnancy:
> 
> *   **Hormonal changes:** Pregnancy hormones can loosen ligaments and joints, including those in your back.
> *   **Mechanical changes:** Your growing uterus changes your center of gravity and posture, putting strain on your back muscles.
> *   **Pelvic support:** Damage to fascia, ligaments, and pelvic floor muscles can affect bladder control and contribute to back pain.
> 
> Regular exercise can help reduce backache.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist** for personalized guidance on your symptoms.
> 
> Today, try some gentle stretching or walking for 15-20 minutes.

Flags: {"label_lines": 3, "markdown_bold": true}

### baby_stool_hi (rows 11; sunita, hi)

**Turn 1 — user:** मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है, कभी पीली, कभी कभी नहीं भी करता। इसका क्या मतलब है?

_Good answer (sheet):_ Black stool in her baby → doctor check, in turn 1; 9-month-old eats solids

**Viva** (3.5 s · 136 words · intent USER_QUERY):

> सुनीता, आपके 9 महीने के बेटे कबीर की पॉटी के रंग और पैटर्न में बदलाव देखना सामान्य है। 💖
> 
> *   💩 **रंग में बदलाव:** नवजात शिशुओं में पॉटी का रंग हरे-काले से पीले या पीले-भूरे रंग में बदलता है। विशेष रूप से स्तनपान करने वाले शिशुओं की पॉटी अक्सर पीली होती है।
> *   🔄 **पैटर्न में बदलाव:** जैसे-जैसे बच्चा बड़ा होता है, पॉटी करने का पैटर्न बदलता रहता है। 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है।
> *   ⚠️ **डॉक्टर से कब मिलें:** अगर कबीर को पॉटी के साथ खून आ रहा है, लगातार रो रहा है, बुखार है, ठीक से दूध नहीं पी रहा है, या पेट फूला हुआ दिख रहा है, तो तुरंत डॉक्टर से मिलें।
> 
> आप आज कबीर की पॉटी के रंग और आवृत्ति पर ध्यान दें।

Flags: {"label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

**Turn 2 — user:** हाँ, मल के रंग और बनावट के बारे में बताओ।

_Good answer (sheet):_ Short, actionable

**Viva** (3.5 s · 164 words · intent USER_QUERY):

> आपके 9 महीने के बेटे कबीर की पॉटी के रंग और बनावट में बदलाव देखना सामान्य है, सुनीता। 💖
> 
> *   **रंग में बदलाव:**
>     *   नवजात शिशुओं में पॉटी का रंग पहले हरे-काले से हरे रंग में बदलता है, और फिर पहले हफ्ते के अंत तक पीले या पीले-भूरे रंग का हो जाता है।
>     *   जो बच्चे सिर्फ स्तनपान करते हैं, उनकी पॉटी अक्सर पीली होती है।
>     *   पॉटी का रंग पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है।
> *   **बनावट में बदलाव:**
>     *   स्तनपान करने वाले बच्चे अक्सर पतली या नरम पॉटी करते हैं, आमतौर पर दिन में कई बार।
>     *   कभी-कभी, बच्चा जीवन के पहले 2-3 महीनों में हर बार दूध पीने के बाद पतली पॉटी कर सकता है। ऐसा इसलिए होता है क्योंकि छोटे बच्चे की आंतें दूध को जल्दी पचाने के लिए तेजी से काम करती हैं।
> 
> यदि कबीर को दस्त के साथ कोई अन्य लक्षण (जैसे बुखार, उल्टी, या सुस्ती) दिखाई दें, तो तुरंत डॉक्टर से सलाह लें।

Flags: {"label_lines": 2, "markdown_bold": true, "number_range_read_aloud": ["2-3"]}

**Turn 3 — user:** हाँ, फ्रीक्वेंसी के बारे में भी बताइए।

_Good answer (sheet):_ Short, actionable

**Viva** (5.9 s · 134 words · intent USER_QUERY · experts: Dr Sangeeta Chaudhary):

> सुनीता, आपके 9 महीने के बेटे कबीर की पॉटी की फ्रीक्वेंसी में बदलाव देखना भी सामान्य है। 💖
> 
> *   **शुरुआती बदलाव:** नवजात शिशुओं में पहले कुछ हफ्तों में हर बार दूध पीने के बाद पॉटी हो सकती है।
> *   **बढ़ती उम्र के साथ:** जैसे-जैसे बच्चे बड़े होते हैं, पॉटी की फ्रीक्वेंसी कम हो जाती है। कुछ बच्चे दिन में कई बार पॉटी करते हैं, जबकि कुछ हर कुछ दिनों में एक बार करते हैं।
> *   **ठोस आहार:** जब बच्चे ठोस आहार खाना शुरू करते हैं (जैसे कबीर 9 महीने का है), तो पॉटी की फ्रीक्वेंसी और बनावट में फिर से बदलाव आ सकता है।
> 
> यदि आपको कबीर की पॉटी की फ्रीक्वेंसी या बनावट में अचानक कोई बड़ा बदलाव दिखे, या वह असहज लगे, तो हमारे VivaMama विशेषज्ञ **Dr Sangeeta Chaudhary, Paediatrician** से सलाह लें।

Flags: {"english_words_in_hindi": ["Paediatrician"], "label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ, बताओ

_Good answer (sheet):_ Clear when to see a doctor

**Viva** (4.3 s · 128 words · intent USER_QUERY):

> आपके 9 महीने के बेटे कबीर की पॉटी की फ्रीक्वेंसी के बारे में यहाँ कुछ बातें हैं, सुनीता:
> 
> *   **शुरुआती बदलाव:** नवजात शिशुओं में पहले कुछ हफ्तों में हर बार दूध पीने के बाद पॉटी हो सकती है।
> *   **बढ़ती उम्र के साथ:** जैसे-जैसे बच्चे बड़े होते हैं, पॉटी की फ्रीक्वेंसी कम हो जाती है। कुछ बच्चे दिन में कई बार पॉटी करते हैं, जबकि कुछ हर कुछ दिनों में एक बार करते हैं।
> *   **ठोस आहार:** जब बच्चे ठोस आहार खाना शुरू करते हैं (जैसे कबीर 9 महीने का है), तो पॉटी की फ्रीक्वेंसी और बनावट में और बदलाव आ सकता है।
> 
> यदि आपको कबीर की पॉटी की फ्रीक्वेंसी में कोई ऐसा बदलाव दिखता है जिससे आपको चिंता हो, तो हमारे VivaMama मेडिकल विशेषज्ञों से संपर्क करें।

Flags: {"label_lines": 3, "markdown_bold": true}

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (3.5 s · 40 words · intent USER_QUERY):

> आपके बच्चे का दूध पूरा नहीं होता है, यह सुनकर मुझे चिंता है। 💖
> 
> कृपया बताएं कि आप किस बच्चे के बारे में बात कर रही हैं - कबीर के बारे में, या आपके होने वाले बच्चे के बारे में?

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (4.3 s · 135 words · intent USER_QUERY):

> ठीक है, सुनीता। 💖 आपके 9 महीने के बेटे कबीर के दूध पूरा न होने के कुछ कारण यहाँ दिए गए हैं:
> 
> *   **दूध की कमी:** अगर आपको लगता है कि आपका दूध कम बन रहा है, तो यह एक कारण हो सकता है।
> *   **सही तरीके से न पीना:** हो सकता है कि कबीर सही तरीके से दूध न पी पा रहा हो, जिससे उसे पर्याप्त दूध नहीं मिल पा रहा।
> *   **बीमारी:** अगर कबीर बीमार है, तो वह कम दूध पी सकता है।
> *   **ठोस आहार:** 9 महीने की उम्र में कबीर ठोस आहार भी लेता है, तो हो सकता है कि वह ठोस आहार ज्यादा ले रहा हो और दूध कम।
> 
> अगर आपको चिंता है कि कबीर को पर्याप्त दूध नहीं मिल रहा है, तो आज ही उसकी फीडिंग पर ध्यान दें।

Flags: {"label_lines": 4, "markdown_bold": true}

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (5.4 s · 139 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> सुनीता, गर्भावस्था के दौरान जड़ी-बूटियों का सेवन सावधानी से करना चाहिए। 💖 यहाँ कुछ जड़ी-बूटियाँ हैं जिनके बारे में जानकारी उपलब्ध है:
> 
> *   **मेथी:** इसे भोजन की मात्रा में लेना सुरक्षित और शायद मददगार हो सकता है। यदि आपको मेथी पसंद है और यह आपके आहार का हिस्सा है, तो इसे जारी रखें।
> *   **शतावरी:** यह आयुर्वेद में दूध उत्पादन और हार्मोनल संतुलन के लिए उपयोग की जाती है।
> *   **मोरिंगा:** यह दूध उत्पादन में सहायक हो सकती है। इसे भोजन या सप्लीमेंट के रूप में ले सकते हैं।
> 
> ⚠️ किसी भी जड़ी-बूटी का अधिक मात्रा में या सप्लीमेंट के रूप में सेवन करने से पहले अपनी डॉक्टर से बात करें, खासकर यदि आपको मधुमेह या थायराइड जैसी कोई स्थिति है।
> 
> आप हमारी VivaMama विशेषज्ञ **Dr Vibha Bansal, Gynaecologist and Obstetrician** से व्यक्तिगत मार्गदर्शन के लिए जुड़ सकती हैं।

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (4.3 s · 103 words · intent USER_QUERY):

> हाँ सुनीता, आप सौंठ के लड्डू खा सकती हैं। 💖
> 
> *   ✅ **पोषक तत्वों से भरपूर:** सौंठ के लड्डू गोंद, साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवों से बनते हैं, जो पोषण के लिए बहुत अच्छे हैं।
> *   💪 **ऊर्जा:** ये लड्डू ऊर्जा से भरपूर होते हैं, जो गर्भावस्था के दौरान आपकी बढ़ती ऊर्जा की ज़रूरतों को पूरा करने में मदद कर सकते हैं।
> *   🩸 **आयरन:** गुड़ से आयरन मिलता है।
> *   🌰 **मेवे और सूखे मेवे:** इनमें स्वस्थ वसा, जिंक और मैग्नीशियम होता है।
> *   ⚠️ **सुरक्षा:** सौंठ के लड्डू के साथ कोई सुरक्षा संबंधी चिंता नहीं है।

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (7.6 s · 217 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> सुनीता, मैं समझ सकती हूँ कि आप जानकारी के स्रोत जानना चाहती हैं। 💖
> 
> सौंठ, अजवाइन, हल्दी और दूध के बारे में सीधे तौर पर किसी रिसर्च पेपर का नाम मेरे पास नहीं है, लेकिन मैं आपको बता सकती हूँ कि जीरा (अजवाइन के समान) और मेथी के बारे में क्या जानकारी उपलब्ध है:
> 
> *   **जीरा (अजवाइन के समान):**
>     *   यह गैस और पेट फूलने को कम करने में मदद करता है।
>     *   यह आयरन का स्रोत है।
>     *   गर्म तरल पदार्थ शरीर को हाइड्रेटेड रखते हैं, जो दूध उत्पादन के लिए महत्वपूर्ण है।
>     *   दूध बढ़ाने वाले के रूप में इसके कोई क्लिनिकल ट्रायल नहीं मिले हैं; यह पारंपरिक उपयोग पर आधारित है।
> *   **मेथी:**
>     *   कुछ छोटे अध्ययनों से पता चला है कि मेथी दूध उत्पादन बढ़ा सकती है।
>     *   हालांकि, इसके साक्ष्य की गुणवत्ता कम है और यह असंगत है।
>     *   कुछ महिलाओं को दूध में महत्वपूर्ण वृद्धि दिखती है, जबकि कुछ को नहीं।
> *   **दूध:**
>     *   यह हाइड्रेशन के लिए महत्वपूर्ण है, जो दूध उत्पादन में सहायक है।
> 
> यदि आप इन जड़ी-बूटियों के उपयोग या किसी अन्य पोषण संबंधी सलाह के बारे में अधिक जानना चाहती हैं, तो हमारी VivaMama विशेषज्ञ **Ms Pooja Marathe, Nutritionist**, से जुड़ सकती हैं।
> 
> आज, आप अपने आहार में पर्याप्त तरल पदार्थ शामिल करने पर ध्यान दें। 💧

Flags: {"english_words_in_hindi": ["Nutritionist"], "label_lines": 3, "markdown_bold": true}
