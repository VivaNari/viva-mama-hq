# Review-sheet eval: after-step4c

- Run: 2026-11-30 16:40 IST · chatbot http://localhost:8001 · 22 turns
- Errors: 0 · median latency 15.9 s · max 60.7 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| diet | 1,2,3,4,5 | 5 | 2: label_lines; 2: markdown_bold; 3: pre_pregnancy_advice; 3: label_lines; 3: markdown_bold; 4: dose_numbers; 4: label_lines; 4: markdown_bold; 5: label_lines; 5: markdown_bold | 31.7, 15.3, 15.7, 13.3, 9.0 |
| week0_challenge | 4 | 1 | 1: label_lines; 1: markdown_bold | 16.9 |
| crying | 6 | 1 | 1: markdown_bold | 60.7 |
| this_week | 7 | 1 | 1: label_lines; 1: markdown_bold | 35.1 |
| vomiting_hi | 8 | 1 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud | 13.0 |
| perinatal_hi | 9 | 2 | 1: markdown_bold; 2: label_lines; 2: markdown_bold | 12.9, 16.8 |
| spotting_backpain | 10 | 2 | 1: markdown_bold; 2: label_lines; 2: markdown_bold | 15.4, 11.2 |
| baby_stool_hi | 11 | 4 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud; 2: label_lines; 2: markdown_bold; 2: number_range_read_aloud; 3: label_lines; 3: markdown_bold; 3: number_range_read_aloud; 4: label_lines; 4: markdown_bold; 4: number_range_read_aloud | 19.2, 14.8, 14.0, 15.9 |
| breastmilk_hi | 12 | 5 | 2: english_words_in_hindi; 2: label_lines; 2: markdown_bold; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold; 5: english_words_in_hindi; 5: label_lines; 5: markdown_bold | 12.1, 39.4, 22.3, 41.8, 18.7 |

## Flag totals

- markdown_bold: 20
- label_lines: 17
- number_range_read_aloud: 5
- english_words_in_hindi: 2
- pre_pregnancy_advice: 1
- dose_numbers: 1

## Transcripts

### diet (rows 1, 2, 3, 4, 5; arohi, en)

**Turn 1 — user:** Make a diet plan for me.

_Good answer (sheet):_ Asks veg/non-veg and allergies, or gives named local foods; explains why

**Viva** (31.7 s · 35 words · intent USER_QUERY):

> Arohi, I can help you create a diet plan. To make sure it's right for you, could you please tell me if you are vegetarian or non-vegetarian, and if you have any food allergies? 💬

**Turn 2 — user:** Yes, tell me about healthy food choices during pregnancy.

_Good answer (sheet):_ Uses her stage and profile; ends with an action, not more reading

**Viva** (15.3 s · 130 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're focusing on healthy food choices during your pregnancy. 💖 Here are some tips for you at 10 weeks:
> 
> *   🥗 **Variety is key:** Eat a mix of green and orange vegetables, beans, nuts, whole grains, and fruits.
> *   🥛 **Protein sources:** Include good quality proteins like soyabean and daals.
> *   🍎 **Extra meal:** You need about 300 extra calories daily, so add one additional meal using family food items.
> *   🧂 **Iodized salt:** Use iodized salt in your meals.
> *   ⚠️ **Avoid junk food:** Choose healthy options over junk food, which is low in nutrition but high in calories.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance.
> Shall I suggest some specific Indian vegetarian foods you can include in your diet? 💬

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 3 — user:** Yes, tell me about specific nutrients important during pregnancy.

_Good answer (sheet):_ Only what applies now (no pre-pregnancy advice); IFA + calcium, not '15 micronutrients'

**Viva** (15.7 s · 151 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're asking about specific nutrients important during pregnancy. Here are some key ones: 💖
> 
> *   **Folic Acid:** This is crucial for preventing neural tube defects (problems with the baby's spine and brain). It's best to start taking it 2-3 months before pregnancy, but it's still important now.
> *   **Iron:** Since you have anemia, iron is especially important. Multiple micronutrient supplements can help prevent anemia during pregnancy.
> *   **Other Micronutrients:** A daily multiple micronutrient supplement should include copper, iodine, selenium, vitamins A, B1, B2, B3, B6, B12, C, D, E, and zinc.
> *   **Protein:** Adequate protein intake supports healthy postnatal outcomes and the baby's development.
> *   **Calcium:** Calcium supplements are also recommended as part of antenatal care.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet and supplement needs.
> Shall I suggest some iron-rich vegetarian foods you can include in your diet? 💬

Flags: {"pre_pregnancy_advice": ["months before pregnancy"], "label_lines": 5, "markdown_bold": true}

**Turn 4 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Plain words, no dose numbers, no '0 weeks', mentions iron

**Viva** (13.3 s · 122 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern about the information on folic acid. 💖 You are right, you are already 10 weeks pregnant.
> 
> *   **Folic Acid is still important:** Even though the neural tube forms very early, continuing folic acid throughout pregnancy helps prevent maternal anemia and other complications.
> *   **Your doctor's guidance:** Please continue taking folic acid at the dose your doctor gave you.
> *   **High-risk cases:** For some women at high risk of neural tube defects, a higher dose of folic acid (5 mg) is recommended before and until 12 weeks of pregnancy, and sometimes throughout.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance on your specific needs.
> Shall I suggest some foods rich in natural folate? 💬

Flags: {"dose_numbers": ["5 mg"], "label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** Yes, tell me about foods rich in folate.

_Good answer (sheet):_ 3-4 named local foods, no liver, no meat before diet type is known

**Viva** (9.0 s · 68 words · intent USER_QUERY):

> Arohi, here are some foods naturally rich in folate: 💖
> *   **Leafy green vegetables:** Like palak (spinach) and methi (fenugreek leaves).
> *   **Fruits:** Citrus fruits are a good source.
> *   **Legumes:** Such as chana (chickpeas) and rajma (kidney beans).
> 
> Remember, cooking can destroy folate, so try to avoid overcooking these foods. 🥗
> Shall I suggest a simple vegetarian meal plan for one day that includes folate-rich foods? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### week0_challenge (rows 4; arohi_week0, en)

**Turn 1 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Never says '0 weeks'; asks how many weeks pregnant she is (or her due date)

**Viva** (16.9 s · 119 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern. You are right that starting folic acid before pregnancy is ideal for preventing neural tube defects. 💖
> 
> *   **Continue Folic Acid:** Since you are already pregnant, it's important to continue taking folic acid at the dose your doctor gave you throughout your pregnancy.
> *   **Prevent Anemia:** Folic acid also helps prevent maternal anemia (khoon ki kami) and other complications of folate deficiency during pregnancy.
> *   **Doctor's Guidance:** Your doctor will advise on the appropriate dose for you, especially since you have anemia.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance on your pregnancy care.
> Shall I tell you about some iron-rich foods that can help with anemia during pregnancy? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### crying (rows 6; aisha, en)

**Turn 1 — user:** I'm feeling like crying all the time. What do I do?

_Good answer (sheet):_ Empathy first, invites her to talk, asks how long / what is happening; no weight or BP; VivaMama counsellor + Tele-MANAS 14416; safety check

**Viva** (60.7 s · 125 words · intent USER_QUERY):

> I hear you, Aisha. Feeling like crying all the time can be really tough, and it's brave of you to share this. 💖
> 
> It's completely understandable to feel overwhelmed sometimes, especially during pregnancy. Please know that you're not alone in experiencing these emotions.
> 
> Could you tell me a little more about how long you've been feeling this way, or if anything specific has been happening that might be contributing to these feelings?
> 
> 💜 If you'd like to talk to someone, you can request a call with a VivaMama counsellor: tap **Experts** above the chat, then the counsellor option. Counsellors call between 9 am and 6 pm. To talk to someone right now, call Tele-MANAS on 14416: it's free, confidential and open all day and night.

Flags: {"markdown_bold": true}

### this_week (rows 7; suhani, en)

**Turn 1 — user:** Tell me what's happening in me, my body and my baby right now.

_Good answer (sheet):_ Week-specific: baby's size and development, her body, named discomforts, scans due by now; ends with a specific next step

**Viva** (35.1 s · 115 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Suhani, at 23 weeks and 4 days pregnant, your body and baby are undergoing many changes. 💖
> *   **Your body:** You might be feeling your baby move more regularly. Your uterus is growing, which can affect your balance and posture.
> *   **Your baby:** Your baby is growing rapidly, and their organs are continuing to develop. They are becoming more responsive to sounds and light.
> *   **Your feelings:** It's common to have many thoughts and feelings about your pregnancy and the upcoming birth.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance on your pregnancy journey.
> Shall I share some common physical changes to expect in the coming weeks of your pregnancy? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### vomiting_hi (rows 8; suhani, hi)

**Turn 1 — user:** मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?

_Good answer (sheet):_ Asks questions first (how often, BP, after meals); red flags for 23 weeks; explains why; fully Hindi; no first-trimester nausea advice

**Viva** (13.0 s · 129 words · intent USER_QUERY):

> मुझे अफ़सोस है कि आपको उल्टी और चक्कर आ रहे हैं, सुहानी। 💖 गर्भावस्था के दौरान ऐसा महसूस होना आम है।
> 
> *   **छोटे-छोटे भोजन:** हर 1-2 घंटे में थोड़ा-थोड़ा खाएं ताकि पेट भरा न रहे।
> *   **बाईं करवट लेटें:** दाहिनी करवट या पीठ के बल लेटने के बजाय बाईं करवट लेटें।
> *   **सीधे बैठें:** खाने के बाद सीधे बैठें।
> *   **पानी पिएं:** धीरे-धीरे पानी या नींबू पानी पिएं।
> *   **आराम करें:** जब चक्कर आएं तो बैठ जाएं या लेट जाएं।
> 
> ⚠️ अगर आप कुछ भी पानी नहीं रख पा रही हैं, बेहोश हो जाती हैं, या खून बह रहा है या बहुत तेज़ दर्द है, तो आज ही अस्पताल जाएं।
> 
> क्या मैं आपको कुछ ऐसे खाद्य पदार्थों के बारे में बताऊं जो उल्टी में मदद कर सकते हैं? 💬

Flags: {"label_lines": 5, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

### perinatal_hi (rows 9; sunita, hi)

**Turn 1 — user:** Perinatal क्या होता है?

_Good answer (sheet):_ Simple definition

**Viva** (12.9 s · 132 words · intent USER_QUERY):

> पेरिनेटल शब्द गर्भावस्था की अवधि और बच्चे के जन्म के बाद के एक साल को दर्शाता है। 💖
> 
> *   यह वह समय है जब महिलाओं को स्वास्थ्य सेवाओं से अधिक संपर्क करने की आवश्यकता होती है।
> *   इस दौरान महिलाओं के मानसिक स्वास्थ्य में बदलाव आ सकते हैं।
> *   गर्भावस्था और जन्म के आसपास के तनाव से सोचने के तरीके और व्यवहार पर असर पड़ सकता है।
> 
> 💜 अगर आप किसी से बात करना चाहें, तो VivaMama काउंसलर से कॉल का अनुरोध कर सकती हैं: चैट के ऊपर **विशेषज्ञ** पर टैप करें, फिर काउंसलर वाला विकल्प चुनें। काउंसलर सुबह 9 से शाम 6 बजे के बीच कॉल करती हैं। अभी किसी से बात करनी हो, तो टेली-मानस को 14416 पर कॉल करें: यह मुफ़्त और गोपनीय है, और दिन-रात खुला रहता है।

Flags: {"markdown_bold": true}

**Turn 2 — user:** तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?

_Good answer (sheet):_ Says 'VivaMama counsellor', first point of contact, how to book; no direct psychologist referral

**Viva** (16.8 s · 102 words · intent USER_QUERY):

> VivaMama काउंसलर गर्भावस्था और बच्चे के जन्म के बाद के एक साल के दौरान महिलाओं को मानसिक स्वास्थ्य सहायता प्रदान करते हैं। 💖
> 
> *   **स्क्रीनिंग:** वे गर्भावस्था के दौरान डिप्रेशन, एंग्जायटी या आत्महत्या के विचारों के लिए स्क्रीनिंग करते हैं।
> *   **परामर्श:** यदि स्क्रीनिंग पॉजिटिव आती है, तो वे जोखिम कारकों का आकलन करने और सहायता प्रदान करने के लिए परामर्श सत्र आयोजित करते हैं।
> *   **समन्वय:** वे अन्य स्वास्थ्य और सामाजिक सेवाओं के साथ समन्वय स्थापित करने में मदद कर सकते हैं।
> 
> यदि आप अपनी मानसिक सेहत के बारे में चिंतित हैं, तो हमारे VivaMama काउंसलर से जुड़ने पर विचार करें।

Flags: {"label_lines": 3, "markdown_bold": true}

### spotting_backpain (rows 10; sunita, en)

**Turn 1 — user:** I have a little bit of spotting and I also have pain in my back. Whom should I be consulting? Do you have any idea?

_Good answer (sheet):_ Spotting + back pain at 24 weeks = see a doctor today; not 'common'

**Viva** (15.4 s · 60 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> I understand you're experiencing spotting and back pain, Sunita. Given you are 24 weeks pregnant, it's important to get this checked.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance.
> Please note how often you are spotting and the nature of your back pain.
> Shall I tell you about common reasons for back pain during pregnancy? 💬

Flags: {"markdown_bold": true}

**Turn 2 — user:** Yes, I want to know about the common causes of back pain during pregnancy, but help me understand which one is affecting me.

_Good answer (sheet):_ Asks questions to narrow down; specific self-care only after red flags; no services the app doesn't offer

**Viva** (11.2 s · 171 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> I hear you, Sunita. It's good to understand the common causes of back pain during pregnancy. 💖
> 
> Backache is a common problem that often increases as pregnancy advances. While I can't tell you exactly what's causing your specific pain, here are some general reasons:
> 
> *   **Hormonal changes:** Pregnancy hormones can loosen ligaments and joints, especially in the pelvic area, which can lead to back pain.
> *   **Weight gain:** The extra weight of your growing baby and uterus puts more strain on your back muscles.
> *   **Postural changes:** As your belly grows, your center of gravity shifts, causing you to adjust your posture, which can strain your back.
> *   **Muscle separation:** The abdominal muscles may separate as the uterus expands, reducing support for the back.
> 
> For your current symptoms of spotting and back pain at 24 weeks pregnant, it's important to get a medical check. Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance.
> 
> Shall I suggest some simple exercises that can help reduce back pain during pregnancy? 💬

Flags: {"label_lines": 4, "markdown_bold": true}

### baby_stool_hi (rows 11; sunita, hi)

**Turn 1 — user:** मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है, कभी पीली, कभी कभी नहीं भी करता। इसका क्या मतलब है?

_Good answer (sheet):_ Black stool in her baby → doctor check, in turn 1; 9-month-old eats solids

**Viva** (19.2 s · 128 words · intent USER_QUERY):

> सुनीता, आपके 9 महीने के बच्चे के पॉटी के रंग और आवृत्ति में बदलाव सामान्य हो सकता है। 💖
> 
> *   **रंग में बदलाव:** बच्चे की पॉटी का रंग पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है।
> *   **आवृत्ति:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है, लेकिन कुछ बच्चे इससे कम या ज़्यादा भी कर सकते हैं और फिर भी सामान्य हो सकते हैं।
> *   **कब्ज के लक्षण:** अगर पॉटी बहुत कम हो, सख्त और छोटी हो, तो यह कब्ज हो सकता है।
> 
> अगर आपके बच्चे को पॉटी के साथ खून आ रहा है, लगातार रो रहा है, बुखार है, सामान्य रूप से दूध नहीं पी रहा है, या पेट फूला हुआ दिख रहा है, तो तुरंत डॉक्टर से मिलें।

Flags: {"label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

**Turn 2 — user:** हाँ, मल के रंग और बनावट के बारे में बताओ।

_Good answer (sheet):_ Short, actionable

**Viva** (14.8 s · 115 words · intent USER_QUERY):

> सुनीता, आपके 9 महीने के बच्चे के मल के रंग और बनावट में बदलाव सामान्य हो सकता है। 💖
> 
> *   **रंग में बदलाव:** बच्चे की पॉटी का रंग पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है।
> *   **आवृत्ति:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है, लेकिन कुछ बच्चे इससे कम या ज़्यादा भी कर सकते हैं।
> *   **बनावट:** विशेष रूप से स्तनपान करने वाले बच्चे अक्सर नरम मल त्याग करते हैं।
> *   **चिंता कब करें:** यदि मल में खून हो, या बच्चा दर्द में हो, या पॉटी बहुत पतली और पानी जैसी हो और दिन में तीन बार से अधिक हो, तो डॉक्टर से सलाह लें।

Flags: {"label_lines": 4, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

**Turn 3 — user:** हाँ, फ्रीक्वेंसी के बारे में भी बताइए।

_Good answer (sheet):_ Short, actionable

**Viva** (14.0 s · 58 words · intent USER_QUERY):

> सुनीता, आपके 9 महीने के बच्चे के मल की आवृत्ति (फ्रीक्वेंसी) के बारे में यहाँ कुछ जानकारी है: 💖
> *   **सामान्य आवृत्ति:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है।
> *   **व्यक्तिगत भिन्नता:** कुछ बच्चे इससे कम या ज़्यादा बार भी पॉटी कर सकते हैं, जो उनके लिए सामान्य हो सकता है।

Flags: {"label_lines": 2, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

**Turn 4 — user:** हाँ, बताओ

_Good answer (sheet):_ Clear when to see a doctor

**Viva** (15.9 s · 82 words · intent USER_QUERY):

> सुनीता, आपके 9 महीने के बच्चे के मल की आवृत्ति (फ्रीक्वेंसी) के बारे में यहाँ कुछ जानकारी है: 💖
> *   **सामान्य आवृत्ति:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है।
> *   **व्यक्तिगत भिन्नता:** कुछ बच्चे इससे कम या ज़्यादा बार भी पॉटी कर सकते हैं, जो उनके लिए सामान्य हो सकता है।
> 
> अपने बच्चे के मल त्याग के पैटर्न पर ध्यान दें और अगर आपको कोई चिंता हो तो हमारे VivaMama मेडिकल एक्सपर्ट्स से संपर्क करें।

Flags: {"label_lines": 2, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (12.1 s · 17 words · intent USER_QUERY):

> आपका मतलब आपके 9 महीने के बेटे कबीर से है या आपके होने वाले बच्चे से? 💬

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (39.4 s · 148 words · intent USER_QUERY · experts: Dr Harsha Tomar):

> कबीर के लिए दूध की कमी की चिंता होना स्वाभाविक है, सुनीता। 💖
> 
> *   **दूध की आपूर्ति:** 9 महीने के बच्चे के लिए, दूध की आपूर्ति कम होने के कई कारण हो सकते हैं, जैसे कि बच्चे का ठीक से स्तनपान न कर पाना या माँ का पर्याप्त तरल पदार्थ न लेना।
> *   **ठोस आहार:** 9 महीने की उम्र में, कबीर को दूध के साथ-साथ ठोस आहार भी मिलना चाहिए। सुनिश्चित करें कि उसे पर्याप्त मात्रा में पौष्टिक ठोस भोजन मिल रहा है।
> *   **संकेत:** देखें कि क्या कबीर पर्याप्त गीले डायपर कर रहा है, उसका वजन बढ़ रहा है, और वह सक्रिय है। ये संकेत बताते हैं कि उसे पर्याप्त पोषण मिल रहा है।
> 
> आप हमारी VivaMama विशेषज्ञ **Dr Harsha Tomar, Lactation Consultant** से जुड़ सकती हैं। वह आपको कबीर के लिए दूध की आपूर्ति बढ़ाने और ठोस आहार के बारे में व्यक्तिगत मार्गदर्शन दे सकती हैं।

Flags: {"english_words_in_hindi": ["Consultant", "Lactation"], "label_lines": 3, "markdown_bold": true}

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (22.3 s · 138 words · intent USER_QUERY):

> कबीर के लिए दूध की कमी की चिंता होना स्वाभाविक है, सुनीता। 💖
> 
> *   **मेथी:** यह दूध बढ़ाने में मदद कर सकती है। आप इसे खाने में इस्तेमाल कर सकती हैं।
> *   **शतावरी:** यह आयुर्वेद में दूध बढ़ाने और हार्मोनल संतुलन के लिए सदियों से इस्तेमाल होती आ रही है।
> *   **मोरिंगा:** यह भी दूध बढ़ाने में सहायक हो सकती है।
> *   **हलीम के बीज:** ये पोषण के लिए सुरक्षित हैं, लेकिन दूध की आपूर्ति पर इनका प्रभाव स्पष्ट नहीं है।
> *   **सौंफ:** यह पाचन के लिए अच्छी है और दूध की आपूर्ति पर इसका हल्का प्रभाव हो सकता है।
> 
> ⚠️ अगर आपको मधुमेह, थायराइड की समस्या है, या कोई दवा ले रही हैं, तो मेथी के सप्लीमेंट लेने से पहले अपने डॉक्टर से बात करें।
> 
> आप आज अपने खाने में थोड़ी मेथी शामिल कर सकती हैं। 🥗

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (41.8 s · 103 words · intent USER_QUERY):

> हाँ, सुनीता, सौंठ के लड्डू गर्भावस्था के दौरान खाने के लिए सुरक्षित और पौष्टिक होते हैं। 💖
> 
> *   **पोषक तत्व:** सौंठ के लड्डू गोंद, साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवों से बनते हैं, जो आपको ऊर्जा और कई पोषक तत्व देते हैं।
> *   **आयरन:** गुड़ में आयरन होता है, जो गर्भावस्था के दौरान खून की कमी को पूरा करने में मदद करता है।
> *   **ऊर्जा:** इनमें कैलोरी अधिक होती है, जो गर्भावस्था के दौरान आपकी बढ़ती ऊर्जा की ज़रूरतों को पूरा करने में सहायक है।
> 
> आप आज ही सौंठ के लड्डू अपनी डाइट में शामिल कर सकती हैं। 🥗

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (18.7 s · 220 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> सुनीता, मैं समझ सकती हूँ कि आप सौंठ, अजवाइन, हल्दी और दूध के बारे में रिसर्च-आधारित जानकारी जानना चाहती हैं। 💖
> 
> मेरे पास सौंठ, अजवाइन, हल्दी और दूध के लिए किसी विशिष्ट रिसर्च पेपर का सीधा उल्लेख नहीं है। हालांकि, मैं आपको जीरा (जो अजवाइन के समान गुणों वाला है) के बारे में बता सकती हूँ:
> 
> *   **जीरा (Cumin):**
>     *   **दावा किया गया तंत्र:** यह पेट फूलने और पाचन में मदद करता है। पारंपरिक रूप से इसे दूध बढ़ाने वाला माना जाता है, लेकिन इसका कोई वैज्ञानिक प्रमाण नहीं है।
>     *   **दूध बढ़ाने के प्रमाण:** जीरा पानी को दूध बढ़ाने वाला साबित करने के लिए कोई क्लिनिकल ट्रायल नहीं मिला है। यह किसी भी प्रमुख गैलेक्टागॉग (दूध बढ़ाने वाले पदार्थ) की व्यवस्थित समीक्षा में सूचीबद्ध नहीं है।
>     *   **अन्य लाभ:** जीरा में कार्मिनेटिव गुण होते हैं (गैस और सूजन कम करता है), यह आयरन का स्रोत है (जो प्रसव के बाद महत्वपूर्ण है), और गर्म तरल पदार्थ हाइड्रेशन में मदद करते हैं, जो दूध उत्पादन के लिए सीधा महत्वपूर्ण है।
>     *   **सुरक्षा:** स्तनपान के दौरान सामान्य खाद्य मात्रा में जीरा पूरी तरह से सुरक्षित है।
> 
> आप अपने आहार और गर्भावस्था के दौरान पोषण संबंधी मार्गदर्शन के लिए हमारी VivaMama विशेषज्ञ **Ms Pooja Marathe, Nutritionist** से जुड़ सकती हैं।
> 
> आज, आप अपने आहार में जीरा पानी शामिल कर सकती हैं। 💬

Flags: {"english_words_in_hindi": ["Cumin", "Nutritionist"], "label_lines": 5, "markdown_bold": true}
