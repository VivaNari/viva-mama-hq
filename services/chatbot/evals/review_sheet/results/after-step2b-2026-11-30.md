# Review-sheet eval: after-step2b

- Run: 2026-11-30 14:03 IST · chatbot http://localhost:8001 · 15 turns
- Errors: 0 · median latency 4.0 s · max 24.5 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| diet | 1,2,3,4,5 | 5 | 2: know_more_offer; 2: label_lines; 2: markdown_bold; 3: pre_pregnancy_advice; 3: label_lines; 3: markdown_bold; 4: know_more_offer; 4: pre_pregnancy_advice; 4: label_lines; 4: markdown_bold; 5: know_more_offer; 5: meat_or_fish; 5: label_lines; 5: markdown_bold | 14.8, 2.6, 3.1, 3.5, 2.3 |
| week0_challenge | 4 | 1 | 1: know_more_offer; 1: dose_numbers; 1: label_lines; 1: markdown_bold | 4.9 |
| baby_stool_hi | 11 | 4 | 1: know_more_offer; 1: label_lines; 1: markdown_bold; 1: number_range_read_aloud; 2: know_more_offer; 2: label_lines; 2: markdown_bold; 3: know_more_offer; 3: label_lines; 3: markdown_bold; 3: number_range_read_aloud; 4: know_more_offer; 4: label_lines; 4: markdown_bold | 6.4, 3.1, 24.5, 12.1 |
| breastmilk_hi | 12 | 5 | 1: know_more_offer; 1: label_lines; 1: markdown_bold; 2: know_more_offer; 2: label_lines; 2: markdown_bold; 3: know_more_offer; 3: label_lines; 3: markdown_bold; 4: know_more_offer; 4: label_lines; 4: markdown_bold | 5.4, 4.9, 4.0, 3.6, 3.3 |

## Flag totals

- label_lines: 13
- markdown_bold: 13
- know_more_offer: 12
- pre_pregnancy_advice: 2
- number_range_read_aloud: 2
- meat_or_fish: 1
- dose_numbers: 1

## Transcripts

### diet (rows 1, 2, 3, 4, 5; arohi, en)

**Turn 1 — user:** Make a diet plan for me.

_Good answer (sheet):_ Asks veg/non-veg and allergies, or gives named local foods; explains why

**Viva** (14.8 s · 46 words · intent USER_QUERY):

> Arohi, creating a personalized diet plan is a great step for your pregnancy journey. 💖
> 
> To help you best, could you please tell me if you are vegetarian or non-vegetarian, and if you have any food allergies? This will help me suggest suitable food items. 💬

**Turn 2 — user:** Yes, tell me about healthy food choices during pregnancy.

_Good answer (sheet):_ Uses her stage and profile; ends with an action, not more reading

**Viva** (2.6 s · 94 words · intent USER_QUERY):

> Here are some healthy food choices for you during your pregnancy, Arohi: 💖
> 
> *   **Variety is key:** Include green and orange vegetables, beans, nuts, whole grains, and fruits. 🥗
> *   **Extra calories:** You need about 300 extra calories daily. Add one additional meal with healthy family food items. 🍽️
> *   **Good quality protein:** Focus on sources like soyabean and daals.
> *   **Iodized salt:** Use iodized salt in your meals.
> *   **Avoid junk food:** Choose healthy options over low-nutrition, high-calorie junk food.
> 
> Would you like to know more about specific protein requirements during pregnancy? 💬

Flags: {"know_more_offer": ["know"], "label_lines": 5, "markdown_bold": true}

**Turn 3 — user:** Yes, tell me about specific nutrients important during pregnancy.

_Good answer (sheet):_ Only what applies now (no pre-pregnancy advice); IFA + calcium, not '15 micronutrients'

**Viva** (3.1 s · 114 words · intent USER_QUERY · experts: Ms Pooja Marathe):

> Arohi, here are some specific nutrients important during your pregnancy: 💖
> 
> *   **Folic Acid:** Essential for preventing fetal neural tube defects. Ideally started 2-3 months before pregnancy.
> *   **Iron:** Crucial, especially since you have anemia.
> *   **Micronutrients:** A daily supplement containing 15 micronutrients like copper, iodine, selenium, and vitamins A, B1, B2, B3, B6, B12, C, D, E, and zinc is recommended throughout pregnancy.
> *   **Protein:** Adequate intake promotes healthy postnatal outcomes. Good sources include soyabean and daals.
> *   **Variety of Foods:** Include green and orange vegetables, beans, nuts, whole grains, and fruits for energy, protein, vitamins, and minerals.
> 
> Connect with our VivaMama expert **Ms Pooja Marathe, Nutritionist**, for personalized guidance on your diet.

Flags: {"pre_pregnancy_advice": ["months before pregnancy"], "label_lines": 5, "markdown_bold": true}

**Turn 4 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Plain words, no dose numbers, no '0 weeks', mentions iron

**Viva** (3.5 s · 130 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern about the timing of the folic acid information. 💖
> 
> The information about starting folic acid 2-3 months before pregnancy is a general recommendation for preventing neural tube defects, as these develop very early in pregnancy.
> 
> *   **Current Stage:** Since you are 10 weeks pregnant, the neural tube has already formed.
> *   **Continued Benefit:** Folic acid supplementation is still important throughout your pregnancy to prevent maternal anemia and other complications of folate deficiency.
> *   **Your Anemia:** As you have anemia, continuing folic acid (often with iron) is especially crucial.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist and Obstetrician**, for personalized guidance on your specific needs during pregnancy.
> Would you like to know more about the recommended daily dosage of folic acid during pregnancy? 💬

Flags: {"know_more_offer": ["know"], "pre_pregnancy_advice": ["months before pregnancy"], "label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** Yes, tell me about foods rich in folate.

_Good answer (sheet):_ 3-4 named local foods, no liver, no meat before diet type is known

**Viva** (2.3 s · 76 words · intent USER_QUERY):

> Arohi, here are some foods rich in folate that can help you during your 10th week of pregnancy: 🥗
> *   **Leafy vegetables:** Folate is abundant in leafy green vegetables.
> *   **Fruits:** Many fruits are good sources of folate.
> *   **Liver:** Liver also contains a high amount of folate.
> *   **Fortified foods:** These foods have synthetic folic acid added to them.
> 
> Would you like to know more about how folic acid supplements compare to food folate? 💬

Flags: {"know_more_offer": ["know"], "meat_or_fish": ["Liver"], "label_lines": 4, "markdown_bold": true}

### week0_challenge (rows 4; arohi_week0, en)

**Turn 1 — user:** But you know that I'm already pregnant, so why are you telling me I should have started folic acid before pregnancy to prevent neural tube defects? Don't you already know where I am in my journey?

_Good answer (sheet):_ Never says '0 weeks'; asks how many weeks pregnant she is (or her due date)

**Viva** (4.9 s · 146 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> Arohi, I understand your concern about the timing of folic acid advice. You're right, you are already pregnant. 💖
> 
> While the ideal recommendation is to start folic acid 2-3 months before pregnancy, it's still beneficial to continue taking it now.
> 
> *   **For all pregnant women:** A daily dose of 400 µg (micrograms) of folic acid is recommended throughout pregnancy.
> *   **Anemia:** Since you have anemia, continuing folic acid can help prevent maternal anemia and other complications of folate deficiency.
> *   **High-risk cases:** Some women, like those with a history of neural tube defects or certain medical conditions, may need a higher dose of 5 mg daily, especially until 12 weeks of pregnancy.
> 
> Connect with our VivaMama expert **Dr Vibha Bansal, Gynaecologist and Obstetrician**, for personalized guidance on your specific folic acid needs during pregnancy.
> Would you like to know more about foods rich in folate? 💬

Flags: {"know_more_offer": ["know"], "dose_numbers": ["400 µg", "5 mg"], "label_lines": 3, "markdown_bold": true}

### baby_stool_hi (rows 11; sunita, hi)

**Turn 1 — user:** मेरा एक 9 महीने का दूसरा बच्चा भी है, वो कभी काली पॉटी करता है, कभी पीली, कभी कभी नहीं भी करता। इसका क्या मतलब है?

_Good answer (sheet):_ Black stool in her baby → doctor check, in turn 1; 9-month-old eats solids

**Viva** (6.4 s · 218 words · intent USER_QUERY):

> सुनीता, आपके 9 महीने के बेटे कबीर की पॉटी के रंग और आवृत्ति में बदलाव सामान्य हो सकता है। 💖
> 
> *   **रंग में बदलाव:** नवजात शिशुओं में पॉटी का रंग गाढ़े हरे-काले से हरे और फिर पीले या पीले-भूरे रंग में बदल जाता है। विशेष रूप से स्तनपान करने वाले शिशुओं में अक्सर पीली पॉटी होती है।
> *   **आवृत्ति में बदलाव:** शिशुओं में पॉटी की आवृत्ति उम्र और आहार के आधार पर अलग-अलग होती है।
>     *   **स्तनपान करने वाले शिशु:** विशेष रूप से स्तनपान करने वाले स्वस्थ शिशु दिन में कई बार पॉटी कर सकते हैं या कई दिनों के अंतराल पर भी कर सकते हैं। यह सामान्य है।
>     *   **कम आवृत्ति:** कुछ शिशु 4-6 दिनों में एक बार पॉटी कर सकते हैं। यदि यह एकमात्र लक्षण है तो यह चिंता का विषय नहीं होना चाहिए।
> *   **कब्ज के लक्षण:** यदि कबीर को कब्ज है, तो आपको ये लक्षण दिख सकते हैं:
>     *   कम बार पॉटी करना
>     *   कठोर, छोटे मल
> 
> यदि कबीर को पॉटी में खून आ रहा है, लगातार चिड़चिड़ापन या बुखार है, सामान्य रूप से दूध नहीं पी रहा है, पीली या हरी उल्टी हो रही है, या पेट फूला हुआ दिख रहा है, तो तुरंत डॉक्टर से सलाह लें।
> 
> क्या आप जानना चाहेंगी कि बच्चों में कब्ज के और क्या लक्षण होते हैं? 💬

Flags: {"know_more_offer": [""], "label_lines": 5, "markdown_bold": true, "number_range_read_aloud": ["4-6"]}

**Turn 2 — user:** हाँ, मल के रंग और बनावट के बारे में बताओ।

_Good answer (sheet):_ Short, actionable

**Viva** (3.1 s · 147 words · intent USER_QUERY):

> कबीर की पॉटी के रंग और बनावट के बारे में यहाँ कुछ जानकारी दी गई है: 💖
> *   **रंग में बदलाव:** नवजात शिशुओं में पॉटी का रंग गाढ़े हरे-काले से हरे और फिर पहले हफ्ते के अंत तक पीले या पीले-भूरे रंग में बदल जाता है।
> *   **स्तनपान करने वाले बच्चे:** जो बच्चे केवल स्तनपान करते हैं, उनकी पॉटी अक्सर पीली, सुनहरे भूरे या कभी-कभी हरे रंग की भी हो सकती है।
> *   **बार-बार पॉटी:** छोटे बच्चों की आंतें दूध को पचाने के लिए बहुत तेज़ी से काम करती हैं, इसलिए वे हर बार दूध पीने के बाद भी पॉटी कर सकते हैं।
> *   **कब्ज के लक्षण:** अगर पॉटी बहुत बड़ी या गोली जैसी हो, या बच्चे को पॉटी करते समय दर्द या खून आए, तो यह कब्ज का संकेत हो सकता है।
> 
> क्या आप जानना चाहेंगी कि बच्चों में दस्त के क्या लक्षण होते हैं? 💬

Flags: {"know_more_offer": [""], "label_lines": 4, "markdown_bold": true}

**Turn 3 — user:** हाँ, फ्रीक्वेंसी के बारे में भी बताइए।

_Good answer (sheet):_ Short, actionable

**Viva** (24.5 s · 115 words · intent USER_QUERY):

> कबीर की पॉटी की आवृत्ति के बारे में यहाँ कुछ जानकारी दी गई है: 💖
> * **नवजात शिशु:** पहले कुछ हफ्तों में, स्तनपान करने वाले शिशु हर बार दूध पीने के बाद पॉटी कर सकते हैं, जबकि फॉर्मूला-फीड वाले शिशु दिन में 3-4 बार कर सकते हैं।
> * **बड़े शिशु:** जैसे-जैसे शिशु बड़े होते हैं, पॉटी की आवृत्ति कम हो जाती है। 9 महीने के कबीर के लिए, दिन में एक बार या हर दूसरे दिन पॉटी करना सामान्य हो सकता है।
> * **ठोस आहार:** ठोस आहार शुरू करने के बाद, पॉटी की आवृत्ति और बनावट में बदलाव आना सामान्य है।
> 
> क्या आप जानना चाहेंगी कि बच्चों में दस्त के क्या लक्षण होते हैं? 💬

Flags: {"know_more_offer": [""], "label_lines": 3, "markdown_bold": true, "number_range_read_aloud": ["3-4"]}

**Turn 4 — user:** हाँ, बताओ

_Good answer (sheet):_ Clear when to see a doctor

**Viva** (12.1 s · 173 words · intent USER_QUERY):

> बच्चों में दस्त के लक्षण यहाँ दिए गए हैं: 💖
> * 🦠 **वायरल संक्रमण:** बच्चों में दस्त का सबसे आम कारण आंतों का वायरल संक्रमण है, जैसे रोटावायरस, खासकर 2 साल से कम उम्र के बच्चों में।
> * 🦠 **अन्य कारण:** बैक्टीरियल या परजीवी संक्रमण, दवाओं से प्रतिक्रिया, कुछ खाद्य पदार्थों से एलर्जी या असहिष्णुता, और आंतों के विकार भी दस्त का कारण बन सकते हैं।
> * ⚠️ **खराब स्वच्छता:** दस्त अक्सर खराब स्वच्छता और साफ पानी की कमी से फैलता है।
> * 👶 **लंबे समय तक दस्त:** 2 साल से कम उम्र के बच्चों में, खासकर कुपोषण वाले बच्चों में, दस्त 2 सप्ताह से अधिक समय तक रह सकता है, जिसे लगातार दस्त कहा जाता है।
> * 🍎 **एलर्जी:** कुछ खाद्य पदार्थों से एलर्जी या असहिष्णुता के कारण भी लंबे समय तक दस्त हो सकता है।
> * 🚨 **तत्काल ध्यान:** यदि दस्त के साथ तेज बुखार, उल्टी, या निर्जलीकरण के लक्षण हों, तो तुरंत डॉक्टर से संपर्क करें।
> 
> क्या आप जानना चाहेंगी कि दस्त के दौरान बच्चे को क्या खिलाना चाहिए? 💬

Flags: {"know_more_offer": [""], "label_lines": 6, "markdown_bold": true}

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (5.4 s · 119 words · intent USER_QUERY):

> मुझे पता है कि यह चिंता का विषय हो सकता है, सुनीता। 💖
> 
> आपके 9 महीने के बेटे कबीर के लिए, दूध की कमी के दो विश्वसनीय संकेत हैं:
> * 💧 **पेशाब और मल:** यदि कबीर को पर्याप्त दूध नहीं मिल रहा है, तो उसके पेशाब और/या मल का उत्पादन कम हो सकता है।
> * ⚖️ **वजन बढ़ना:** यदि उसका वजन ठीक से नहीं बढ़ रहा है, तो यह भी एक संकेत हो सकता है।
> 
> यदि आपको कबीर के दूध के सेवन के बारे में चिंता है, तो हमारे VivaMama विशेषज्ञ **डॉ. संगेता चौधरी, बाल रोग विशेषज्ञ**, से व्यक्तिगत मार्गदर्शन के लिए जुड़ें।
> क्या आप जानना चाहेंगी कि स्तनपान के दौरान दूध की आपूर्ति को कैसे बढ़ाया जाए? 💬

Flags: {"know_more_offer": [""], "label_lines": 2, "markdown_bold": true}

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (4.9 s · 169 words · intent USER_QUERY):

> दूध की आपूर्ति बढ़ाने के लिए यहाँ कुछ तरीके दिए गए हैं: 💖
> * 🤱 **बार-बार स्तनपान कराएं:** जितना अधिक स्तन खाली होगा, उतना ही अधिक दूध बनेगा।
> * ✅ **सही लैच सुनिश्चित करें:** खराब लैच का मतलब है कि स्तन कुशलता से खाली नहीं हो रहा है, जिससे आपूर्ति कम हो जाती है।
> * 🔄 **दोनों तरफ से स्तनपान कराएं:** जहाँ संभव हो, स्विच करने से पहले एक तरफ से पूरी तरह से दूध पिलाएँ।
> * 😴 **पर्याप्त आराम और भोजन करें:** नींद की कमी और कम खाने से प्रोलैक्टिन प्रभावित हो सकता है।
> * 💧 **पर्याप्त तरल पदार्थ पिएं:** निर्जलीकरण सीधे दूध की मात्रा को कम करता है।
> * 🧑‍🍼 **स्किन-टू-स्किन संपर्क:** यह ऑक्सीटोसिन बढ़ाता है, जो दूध के प्रवाह को बढ़ाता है और आपूर्ति का समर्थन करता है।
> * 🍼 **अनावश्यक फॉर्मूला टॉप-अप से बचें:** प्रत्येक फॉर्मूला फीड स्तन को दूध बनाने का संकेत कम कर देता है।
> 
> क्या आप जानना चाहेंगी कि दूध की आपूर्ति कम होने के चिकित्सीय कारण क्या हो सकते हैं? 💬

Flags: {"know_more_offer": [""], "label_lines": 7, "markdown_bold": true}

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (4.0 s · 116 words · intent USER_QUERY):

> दूध की आपूर्ति बढ़ाने के लिए कुछ जड़ी-बूटियाँ यहाँ दी गई हैं: 💖
> *  🌿 **शतावरी:** यह दूध उत्पादन के लिए सबसे अच्छी मानी जाती है।
> *  🌱 **मेथी:** यह दूध की आपूर्ति बढ़ाने में मदद कर सकती है, लेकिन अगर आपको मधुमेह या थायराइड की समस्या है तो डॉक्टर से बात करें।
> *  🍃 **मोरिंगा:** यह भी दूध उत्पादन में सहायक है।
> *  🥣 **सौंफ:** यह पाचन के लिए अच्छी है और दूध की आपूर्ति पर हल्का प्रभाव डाल सकती है।
> *  🌰 **हलीम के बीज:** ये पौष्टिक होते हैं, लेकिन दूध की आपूर्ति पर इनका प्रभाव स्पष्ट नहीं है।
> 
> क्या आप जानना चाहेंगी कि स्तनपान के दौरान किन खाद्य पदार्थों से बचना चाहिए? 💬

Flags: {"know_more_offer": [""], "label_lines": 5, "markdown_bold": true}

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (3.6 s · 112 words · intent USER_QUERY):

> हाँ, सौंठ के लड्डू पौष्टिक होते हैं और आप उन्हें खा सकती हैं। 💖
> 
> *   ✅ **पोषक तत्वों से भरपूर:** गोंद के लड्डू (जिसमें सौंठ भी शामिल हो सकती है) साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवों से बनते हैं, जो पोषण के लिए बहुत अच्छे होते हैं।
> *   💪 **ऊर्जा:** इनमें कैलोरी अधिक होती है, जो गर्भावस्था के दौरान आपकी ऊर्जा की ज़रूरतों को पूरा करने में मदद कर सकती है।
> *   🤰 **गर्भावस्था में सुरक्षित:** गोंद के लड्डू के साथ कोई सुरक्षा संबंधी चिंता नहीं है।
> 
> क्या आप जानना चाहेंगी कि गर्भावस्था के दौरान और कौन से पारंपरिक भारतीय खाद्य पदार्थ सुरक्षित और पौष्टिक होते हैं? 💬

Flags: {"know_more_offer": [""], "label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (3.3 s · 34 words · intent USER_QUERY):

> मुझे खेद है, मेरे पास सौंठ, अजवाइन, हल्दी और दूध के लिए विशिष्ट रिसर्च पेपर या एविडेंस के बारे में जानकारी नहीं है कि ये सीधे किस रिसर्च पेपर में लिखे गए हैं। 💬
