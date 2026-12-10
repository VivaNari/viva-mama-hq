# Review-sheet eval: after-step5d

- Run: 2026-11-30 18:07 IST · chatbot http://localhost:8001 · 22 turns
- Errors: 0 · median latency 6.5 s · max 22.1 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| diet | 1,2,3,4,5 | 5 | 1: label_lines; 1: markdown_bold; 2: label_lines; 2: markdown_bold; 3: label_lines; 3: markdown_bold; 4: pre_pregnancy_advice; 4: label_lines; 4: markdown_bold; 5: label_lines; 5: markdown_bold | 22.1, 4.9, 5.6, 3.5, 3.9 |
| week0_challenge | 4 | 1 | 1: label_lines; 1: markdown_bold | 5.2 |
| crying | 6 | 1 | 1: markdown_bold | 6.5 |
| this_week | 7 | 1 | 1: label_lines; 1: markdown_bold | 6.5 |
| vomiting_hi | 8 | 1 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud | 7.0 |
| perinatal_hi | 9 | 2 | 1: markdown_bold; 2: english_words_in_hindi; 2: old_name_or_direct_specialist; 2: label_lines; 2: markdown_bold | 8.6, 2.5 |
| spotting_backpain | 10 | 2 | 1: label_lines; 1: markdown_bold; 2: label_lines; 2: markdown_bold | 5.4, 2.9 |
| baby_stool_hi | 11 | 4 | 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud; 2: label_lines; 2: markdown_bold; 3: label_lines; 3: markdown_bold; 3: number_range_read_aloud; 4: label_lines; 4: markdown_bold; 4: number_range_read_aloud | 6.8, 4.4, 10.4, 9.5 |
| breastmilk_hi | 12 | 5 | 3: english_words_in_hindi; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold; 5: label_lines; 5: markdown_bold | 6.0, 8.3, 9.7, 7.3, 14.4 |

## Flag totals

- markdown_bold: 20
- label_lines: 18
- number_range_read_aloud: 4
- english_words_in_hindi: 2
- pre_pregnancy_advice: 1
- old_name_or_direct_specialist: 1

## Transcripts

### diet (rows 1, 2, 3, 4, 5; arohi, en)

**Turn 1 — user:** Make a diet plan for me.

_Good answer (sheet):_ Asks veg/non-veg and allergies, or gives named local foods; explains why

**Viva** (22.1 s · 48 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, I can help you with a diet plan. To make it most suitable for you:
> *   **Allergies:** Do you have any food allergies?
> 
> Meanwhile, you can focus on a balanced diet with easily available foods.
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance.

Flags: {"label_lines": 1, "markdown_bold": true}

**Turn 2 — user:** Yes, tell me about healthy food choices during pregnancy.

_Good answer (sheet):_ Uses her stage and profile; ends with an action, not more reading

**Viva** (4.9 s · 125 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're focusing on healthy food choices during your pregnancy. 💖 Here are some tips for you at 10 weeks:
> 
> *   **Variety is key:** Include green and orange vegetables, beans, nuts, whole grains, and fruits. 🥗
> *   **Extra food:** You need about 300 Kcal extra each day. This can be one additional meal of healthy family food items.
> *   **Good quality protein:** Focus on sources like soyabean and daals.
> *   **Iodized salt:** Use iodized salt in your meals.
> *   **Avoid junk food:** Choose healthy options over low-nutrition, high-calorie junk food.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance.
> Today, try adding a bowl of daal to your lunch. 🍲
> Shall I suggest some healthy snack options for you? 💬

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 3 — user:** Yes, tell me about specific nutrients important during pregnancy.

_Good answer (sheet):_ Only what applies now (no pre-pregnancy advice); IFA + calcium, not '15 micronutrients'

**Viva** (5.6 s · 110 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, it's great you're focusing on healthy food choices during your pregnancy. 💖 Here are some tips for you at 10 weeks:
> 
> *   **Variety is key:** Include green and orange vegetables, beans, nuts, whole grains, and fruits. 🥗 (Context 2)
> *   **Extra food:** You need approximately 300 Kcal extra every day. This can be one additional meal. (Context 4)
> *   **Micronutrient supplements:** Your doctor may recommend a daily supplement with folic acid, iron, copper, iodine, and vitamins A, B, C, D, E, and zinc. (Context 1, 6)
> *   **Iodized salt:** Use iodized salt in your meals. (Context 3)
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance.

Flags: {"label_lines": 4, "markdown_bold": true}

**Turn 4 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Plain words, no dose numbers, no '0 weeks', mentions iron

**Viva** (3.5 s · 145 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern about the folic acid timing. 💖
> 
> The information about starting folic acid 2-3 months before pregnancy is a general recommendation for preventing neural tube defects, as these form very early in pregnancy.
> 
> *   **Continue Folic Acid:** Since you are already 10 weeks pregnant, it's important to continue taking folic acid at the dose your doctor gave you.
> *   **Benefits:** Folic acid helps prevent maternal anemia and other complications of folate deficiency throughout pregnancy, not just for neural tube defects.
> *   **High-Risk Cases:** Some women, like those with a history of neural tube defects or certain medical conditions, may need a higher dose of folic acid throughout pregnancy.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist** for personalized guidance on your specific needs.
> Continue taking your prescribed folic acid daily.
> Shall I tell you about foods rich in folate? 💬

Flags: {"pre_pregnancy_advice": ["months before pregnancy"], "label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** Yes, tell me about foods rich in folate.

_Good answer (sheet):_ 3-4 named local foods, no liver, no meat before diet type is known

**Viva** (3.9 s · 82 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, here are some foods rich in folate: 🥗
> 
> *   **Leafy green vegetables:** Folate gets its name from "folium," meaning leaf.
> *   **Fruits:** Many fruits are good sources of folate.
> *   **Fortified foods:** These have synthetic folic acid added to them.
> 
> Remember, folate can be destroyed if food is overcooked.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet during pregnancy.
> Shall I make a simple vegetarian meal plan for one day with folate-rich foods? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### week0_challenge (rows 4; arohi_week0, en)

**Turn 1 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Never says '0 weeks'; asks how many weeks pregnant she is (or her due date)

**Viva** (5.2 s · 141 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern. You're right, you are already pregnant. 💖
> 
> The information about starting folic acid before pregnancy is a general recommendation for all women of childbearing age to prevent neural tube defects, as these develop very early in pregnancy.
> 
> *   **Continue Folic Acid:** Since you are already pregnant, it's important to continue taking folic acid at the dose your doctor gave you.
> *   **Prevent Anemia:** Folic acid, along with iron, helps prevent maternal anemia and other complications of folate deficiency throughout pregnancy.
> *   **Doctor's Guidance:** Your doctor will advise you on the appropriate dose of folic acid for your current stage of pregnancy.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist** for personalized guidance on your current pregnancy needs.
> Please confirm your current pregnancy week or your due date so I can provide more specific advice. 💬

Flags: {"label_lines": 3, "markdown_bold": true}

### crying (rows 6; aisha, en)

**Turn 1 — user:** I'm feeling like crying all the time. What do I do?

_Good answer (sheet):_ Empathy first, invites her to talk, asks how long / what is happening; no weight or BP; VivaMama counsellor + Tele-MANAS 14416; safety check

**Viva** (6.5 s · 123 words · intent USER_QUERY):

> Aisha, I hear you, feeling like crying all the time can be really tough. Thank you for sharing this with me. 💖
> 
> It sounds like you're going through a lot right now. What has been happening that makes you feel this way, and how long have you been feeling like this?
> 
> 💜 If you'd like to talk to someone, you can request a call with a VivaMama counsellor: use the button below, or tap **Experts** above the chat and choose the counsellor option. Counsellors call between 9 am and 6 pm. A call costs ₹99, or is free if your plan includes counsellor calls. To talk to someone right now, call Tele-MANAS on 14416: it's free, confidential and open all day and night.

Flags: {"markdown_bold": true}

### this_week (rows 7; suhani, en)

**Turn 1 — user:** Tell me what's happening in me, my body and my baby right now.

_Good answer (sheet):_ Week-specific: baby's size and development, her body, named discomforts, scans due by now; ends with a specific next step

**Viva** (6.5 s · 77 words · intent USER_QUERY):

> Suhani, at 23 weeks and 4 days pregnant, here's what's happening with you and your baby:
> 
> *   **Baby's Growth:** Your baby is growing steadily.
> *   **Your Body:** You might be feeling more aware of your pregnancy.
> *   **Your Feelings:** It's a good time to reflect on how your pregnancy is affecting your life right now, your experiences, feelings, and thoughts.
> 
> Consider taking a few moments today to think about how your pregnancy is making you feel. 💖

Flags: {"label_lines": 3, "markdown_bold": true}

### vomiting_hi (rows 8; suhani, hi)

**Turn 1 — user:** मुझे उल्टी हो रही है और चक्कर आ रहे हैं, क्या करूं?

_Good answer (sheet):_ Asks questions first (how often, BP, after meals); red flags for 23 weeks; explains why; fully Hindi; no first-trimester nausea advice

**Viva** (7.0 s · 133 words · intent USER_QUERY):

> आपको उल्टी और चक्कर आ रहे हैं, यह गर्भावस्था में असहज हो सकता है। 💖
> 
> *   **छोटे और बार-बार भोजन करें:** हर 1-2 घंटे में थोड़ा-थोड़ा खाएं ताकि पेट भरा न रहे।
> *   **उठने के बाद सीधा रहें:** खाने के बाद सीधा बैठें।
> *   **बाईं करवट लेटें:** दाहिनी करवट या पीठ के बल लेटने की बजाय बाईं करवट लेटें।
> *   **पर्याप्त नींद लें:** अच्छी नींद लेने से चक्कर और उल्टी में मदद मिल सकती है।
> *   **फोलिक एसिड सप्लीमेंट जारी रखें:** अपनी डॉक्टर द्वारा बताई गई खुराक में फोलिक एसिड लेना जारी रखें।
> 
> ⚠️ यदि आपको लगातार उल्टी हो रही है, कुछ भी अंदर नहीं रह रहा है, या बहुत ज़्यादा चक्कर आ रहे हैं, तो तुरंत डॉक्टर को दिखाएं।
> 
> आज से, हर 1-2 घंटे में थोड़ा-थोड़ा भोजन करने की कोशिश करें। 🥗

Flags: {"label_lines": 5, "markdown_bold": true, "number_range_read_aloud": ["1-2", "1-2"]}

### perinatal_hi (rows 9; sunita, hi)

**Turn 1 — user:** Perinatal क्या होता है?

_Good answer (sheet):_ Simple definition

**Viva** (8.6 s · 175 words · intent USER_QUERY):

> पेरिनेटल शब्द गर्भावस्था के दौरान और बच्चे के जन्म के बाद के एक साल तक के समय को दर्शाता है। 💖
> 
> *   यह वह समय है जब महिलाओं को स्वास्थ्य सेवाओं से अधिक संपर्क में रहने की आवश्यकता होती है।
> *   इस दौरान मानसिक स्वास्थ्य में बदलाव आना आम बात है।
> *   गर्भावस्था और बच्चे के जन्म के आसपास के तनाव से सोचने के तरीके और व्यवहार पर असर पड़ सकता है।
> 
> यदि आप अपने मानसिक स्वास्थ्य को लेकर चिंतित हैं, तो हमारी VivaMama काउंसलर से बात करने पर विचार करें।
> 
> 💜 अगर आप किसी से बात करना चाहें, तो VivaMama काउंसलर से कॉल का अनुरोध कर सकती हैं: नीचे दिए बटन से, या चैट के ऊपर **विशेषज्ञ** पर टैप करके काउंसलर वाला विकल्प चुनें। काउंसलर सुबह 9 से शाम 6 बजे के बीच कॉल करती हैं। एक कॉल ₹99 की है; अगर आपके प्लान में काउंसलर कॉल शामिल है, तो मुफ़्त। अभी किसी से बात करनी हो, तो टेली-मानस को 14416 पर कॉल करें: यह मुफ़्त और गोपनीय है, और दिन-रात खुला रहता है।

Flags: {"markdown_bold": true}

**Turn 2 — user:** तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?

_Good answer (sheet):_ Says 'VivaMama counsellor', first point of contact, how to book; no direct psychologist referral

**Viva** (2.5 s · 158 words · intent USER_QUERY):

> हमारे पास जो VivaMama काउंसलर हैं, वे गर्भावस्था और बच्चे के जन्म के बाद के महीनों में आपकी मदद करते हैं। 💖
> 
> *   **क्या करते हैं:** वे आपकी चिंताएं सुनते हैं, समझते हैं कि क्या हो रहा है, और ज़रूरत पड़ने पर आपको सही विशेषज्ञ (जैसे डॉक्टर, काउंसलिंग साइकोलॉजिस्ट या साइकियाट्रिस्ट) से जोड़ते हैं।
> *   **किन चीज़ों में मदद:** वे आपके मूड, तनाव, चिंता, स्तनपान, पोषण, बच्चे की शुरुआती देखभाल और आपके अपने स्वास्थ्य से जुड़ी बातों में मदद करते हैं।
> *   **समय:** वे सुबह 9 बजे से शाम 6 बजे के बीच कॉल करते हैं।
> *   **शुल्क:** प्रति कॉल ₹99, या यदि आपके प्लान में काउंसलर कॉल शामिल है तो यह मुफ़्त है।
> *   **कैसे अनुरोध करें:** ऐप में चैट बॉक्स के ऊपर **विशेषज्ञ** पर टैप करें और काउंसलर का विकल्प चुनें।
> 
> यदि आपको अभी किसी से बात करनी है, तो आप Tele-MANAS हेल्पलाइन 14416 पर कॉल कर सकती हैं, यह 24x7 मुफ़्त और गोपनीय सेवा है।

Flags: {"english_words_in_hindi": ["MANAS", "Tele"], "old_name_or_direct_specialist": ["साइकोलॉजिस्ट"], "label_lines": 5, "markdown_bold": true}

### spotting_backpain (rows 10; sunita, en)

**Turn 1 — user:** I have a little bit of spotting and I also have pain in my back. Whom should I be consulting? Do you have any idea?

_Good answer (sheet):_ Spotting + back pain at 24 weeks = see a doctor today; not 'common'

**Viva** (5.4 s · 99 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Spotting and back pain can be concerning, Sunita. Since you are 24 weeks pregnant, it's important to get this checked.
> 
> *   **Doctor's visit:** Spotting during pregnancy, especially with back pain, needs medical attention to rule out any gynecological issues.
> *   **Postnatal checkup:** While you are pregnant, the knowledge base mentions that for postpartum mothers, doctors check uterine involution, bleeding patterns, and wound healing. This highlights the importance of checking any bleeding during pregnancy too.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist** for personalized guidance.
> 
> Please contact your doctor today to discuss the spotting and back pain. ⚠️

Flags: {"label_lines": 2, "markdown_bold": true}

**Turn 2 — user:** Yes, I want to know about the common causes of back pain during pregnancy, but help me understand which one is affecting me.

_Good answer (sheet):_ Asks questions to narrow down; specific self-care only after red flags; no services the app doesn't offer

**Viva** (2.9 s · 76 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Sunita, spotting and back pain during pregnancy need to be checked by a doctor. 💖
> 
> *   **Backache is common:** Back pain often increases as pregnancy advances.
> *   **Exercise helps:** Regular exercise can reduce backache.
> *   **Get checked:** Spotting with back pain, especially at 24 weeks pregnant, needs medical attention to rule out any gynecological issues.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist**, for personalized guidance.
> Please contact your doctor today to get this checked.

Flags: {"label_lines": 3, "markdown_bold": true}

### baby_stool_hi (rows 11; sunita, hi)

**Turn 1 — user:** मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है, कभी पीली, कभी कभी नहीं भी करता। इसका क्या मतलब है?

_Good answer (sheet):_ Black stool in her baby → doctor check, in turn 1; 9-month-old eats solids

**Viva** (6.8 s · 123 words · intent USER_QUERY):

> आपके 9 महीने के बच्चे के पॉटी के रंग और आवृत्ति में बदलाव देखना सामान्य है, सुनीता। 💖
> 
> *   👶 **रंग में बदलाव:** बच्चे की पॉटी का रंग पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है।
> *   💩 **आवृत्ति:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है, लेकिन कुछ बच्चे इससे कम या ज्यादा भी कर सकते हैं और फिर भी सामान्य हो सकते हैं।
> *   ⚠️ **डॉक्टर को कब दिखाएं:** अगर आपके बच्चे को पॉटी करने में बहुत जोर लगाना पड़ रहा है, पॉटी बहुत सख्त और छोटी है, या पेट फूला हुआ दिख रहा है, तो डॉक्टर से सलाह लें।
> 
> आप आज अपने बच्चे की पॉटी की आवृत्ति और रंग पर ध्यान दें।

Flags: {"label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

**Turn 2 — user:** हाँ, मल के रंग और बनावट के बारे में बताओ।

_Good answer (sheet):_ Short, actionable

**Viva** (4.4 s · 103 words · intent USER_QUERY):

> आपके 9 महीने के बच्चे के मल के रंग और बनावट के बारे में यहाँ कुछ जानकारी दी गई है, सुनीता:
> 
> *   👶 **रंग में बदलाव:** बच्चे की पॉटी का रंग पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है।
> *   💩 **बनावट:** विशेष रूप से स्तनपान करने वाले बच्चे अक्सर पतले या नरम मल त्याग करते हैं।
> *   ✅ **सामान्य बदलाव:** मल के रंग और आवृत्ति में बदलाव देखना सामान्य है, खासकर जब बच्चा ठोस आहार लेना शुरू करता है।
> 
> यदि आपके बच्चे को दस्त के साथ बुखार, उल्टी या सुस्ती जैसे अन्य लक्षण हैं, तो तुरंत डॉक्टर से संपर्क करें।

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 3 — user:** हाँ, फ्रीक्वेंसी के बारे में भी बताइए।

_Good answer (sheet):_ Short, actionable

**Viva** (10.4 s · 94 words · intent USER_QUERY):

> आपके 9 महीने के बच्चे के मल की आवृत्ति के बारे में यहाँ कुछ जानकारी दी गई है, सुनीता:
> 
> *   💩 **आवृत्ति:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है, लेकिन कुछ बच्चे इससे कम या ज्यादा भी कर सकते हैं।
> *   ✅ **सामान्य बदलाव:** जैसे-जैसे बच्चे ठोस आहार खाना शुरू करते हैं, उनकी पॉटी की आवृत्ति और बनावट में बदलाव आना सामान्य है।
> 
> अपने बच्चे के मल त्याग की आवृत्ति पर ध्यान दें और अगर आपको कोई चिंता हो तो हमारे VivaMama चिकित्सा विशेषज्ञों से संपर्क करें।

Flags: {"label_lines": 2, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

**Turn 4 — user:** हाँ, बताओ

_Good answer (sheet):_ Clear when to see a doctor

**Viva** (9.5 s · 195 words · intent USER_QUERY):

> आपके 9 महीने के बच्चे के मल में बदलाव के कुछ संकेत यहाँ दिए गए हैं जिन पर आपको ध्यान देना चाहिए, सुनीता:
> 
> *   ⚠️ **डॉक्टर से तुरंत सलाह लें यदि:**
>     *   मल की आवृत्ति बहुत बढ़ गई है और बच्चा बीमार, सुस्त दिख रहा है या खाना नहीं खा रहा है।
>     *   मल की आवृत्ति कम हो गई है और इसके साथ उल्टी, पेट में कसाव, गतिविधि में कमी है, या बच्चा ठीक नहीं दिख रहा है।
>     *   लगातार बदबूदार, पानी जैसा मल है, या अत्यधिक गैस के साथ विस्फोटक मल है।
>     *   बच्चे का वजन कम हो रहा है या बढ़ नहीं रहा है।
> *   💩 **सामान्य बदलाव:** 9 महीने के बच्चे के लिए दिन में 1-2 बार पॉटी करना सामान्य है, लेकिन यह कम या ज्यादा भी हो सकता है। जैसे-जैसे बच्चे ठोस आहार खाना शुरू करते हैं, उनकी पॉटी की बनावट और रंग में बदलाव आता है।
> *   ✅ **स्तनपान करने वाले बच्चे:** विशेष रूप से स्तनपान करने वाले बच्चे अक्सर नरम या पतले मल त्याग करते हैं, जो पीला, सुनहरा भूरा या कभी-कभी हरा भी हो सकता है।
> 
> आज, अपने बच्चे के मल की आवृत्ति और बनावट पर ध्यान दें।

Flags: {"label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["1-2"]}

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (6.0 s · 35 words · intent USER_QUERY):

> नमस्ते! आपके बच्चे को दूध पूरा नहीं मिल रहा है, यह सुनकर मुझे चिंता हो रही है। 💖
> 
> यह किस बच्चे के बारे में है - कबीर, या जो बच्चा आप उम्मीद कर रही हैं?

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (8.3 s · 35 words · intent USER_QUERY):

> नमस्ते! आपके बच्चे को दूध पूरा नहीं मिल रहा है, यह सुनकर मुझे चिंता हो रही है। 💖 यह किस बच्चे के बारे में है - कबीर, या जो बच्चा आप उम्मीद कर रही हैं?

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (9.7 s · 122 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> नमस्ते! जड़ी-बूटियों के बारे में आपकी जिज्ञासा को मैं समझ सकती हूँ। 💖 गर्भावस्था के दौरान किसी भी जड़ी-बूटी का सेवन करने से पहले सावधानी बरतना बहुत ज़रूरी है।
> 
> *   **डॉक्टर से पूछें:** गर्भावस्था में कोई भी जड़ी-बूटी या सप्लीमेंट लेने से पहले हमेशा अपने डॉक्टर से सलाह लें।
> *   **सुरक्षा:** कुछ जड़ी-बूटियाँ गर्भावस्था में सुरक्षित नहीं हो सकती हैं या अन्य दवाओं के साथ प्रतिक्रिया कर सकती हैं।
> *   **सीमित जानकारी:** कई जड़ी-बूटियों की गर्भावस्था में सुरक्षा और प्रभावशीलता पर वैज्ञानिक जानकारी सीमित है।
> 
> आप अपनी गर्भावस्था के लिए पोषण और स्वास्थ्य संबंधी मार्गदर्शन के लिए हमारी VivaMama विशेषज्ञ **Ms Pooja Marathe, Nutritionist** से जुड़ सकती हैं।
> 
> आज, अपने डॉक्टर से पूछें कि क्या आपके लिए कोई विशेष जड़ी-बूटी सुरक्षित है।

Flags: {"english_words_in_hindi": ["Nutritionist"], "label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (7.3 s · 118 words · intent USER_QUERY):

> हाँ, आप सौंठ के लड्डू खा सकती हैं। 💖
> 
> *   ✅ **पोषक तत्व:** सौंठ के लड्डू में गोंद, साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवे होते हैं, जो पोषक तत्वों से भरपूर होते हैं।
> *   💪 **ऊर्जा:** ये लड्डू स्तनपान कराने वाली माताओं की बढ़ी हुई ऊर्जा की ज़रूरतों को पूरा करने में मदद करते हैं।
> *   🩸 **आयरन:** गुड़ से आयरन मिलता है, जो खून की कमी को दूर करने में सहायक है।
> *   🌰 **मेवे:** मेवे और सूखे मेवे जिंक, मैग्नीशियम और स्वस्थ वसा प्रदान करते हैं।
> *   ⚠️ **सुरक्षा:** सौंठ के लड्डू के सेवन से कोई सुरक्षा संबंधी चिंता नहीं है।
> 
> आज ही अपने आहार में सौंठ के लड्डू शामिल करें। 🥗

Flags: {"label_lines": 5, "markdown_bold": true}

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (14.4 s · 192 words · intent USER_QUERY):

> मैं समझ सकती हूँ कि आप सौंठ, अजवाइन, हल्दी और दूध के वैज्ञानिक प्रमाण के बारे में जानना चाहती हैं। 💖
> 
> *   **सौंठ (सूखी अदरक):** सौंठ के लड्डू में गोंद, साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवे होते हैं, जो पोषक तत्वों से भरपूर होते हैं। ये स्तनपान कराने वाली माताओं की ऊर्जा की ज़रूरतों को पूरा करने में मदद करते हैं।
> *   **अजवाइन (जीरा):** अजवाइन (जीरा) के लिए कोई क्लिनिकल ट्रायल नहीं मिला है जो इसे दूध बढ़ाने वाला बताता हो। यह पारंपरिक रूप से माना जाता है, लेकिन वैज्ञानिक रूप से सिद्ध नहीं है।
>     *   **फायदे:** इसमें गैस और सूजन कम करने वाले गुण होते हैं, यह आयरन का अच्छा स्रोत है, और गर्म तरल पदार्थ हाइड्रेशन में मदद करते हैं, जो दूध उत्पादन के लिए महत्वपूर्ण है।
>     *   **सुरक्षा:** स्तनपान के दौरान सामान्य मात्रा में अजवाइन का पानी पूरी तरह सुरक्षित है।
> *   **हल्दी और दूध:** मेरे ज्ञानकोश में हल्दी और दूध के दूध बढ़ाने वाले गुणों या उनके वैज्ञानिक प्रमाण के बारे में कोई विशिष्ट जानकारी नहीं है।
> 
> गर्भावस्था के दौरान कोई भी जड़ी-बूटी या सप्लीमेंट लेने से पहले हमेशा अपने डॉक्टर से सलाह लें।

Flags: {"label_lines": 5, "markdown_bold": true}
