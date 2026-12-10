# Review-sheet eval: phase2_feeding

- Run: 2026-12-05 14:43 IST · chatbot http://localhost:8001 · 7 turns
- Errors: 0 · median latency 4.5 s · max 21.5 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| breastmilk_hi | 12 | 5 | 2: label_lines; 2: markdown_bold; 3: label_lines; 3: markdown_bold; 4: english_words_in_hindi; 4: label_lines; 4: markdown_bold; 5: label_lines; 5: markdown_bold | 21.5, 4.4, 3.7, 8.7, 4.5 |
| pp_latch |  | 2 | 1: label_lines; 1: markdown_bold; 2: label_lines; 2: markdown_bold | 4.9, 2.5 |

## Flag totals

- label_lines: 6
- markdown_bold: 6
- english_words_in_hindi: 1

## Transcripts

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (21.5 s · 14 words · intent USER_QUERY):

> सुनीता, आपके बच्चे का मतलब कबीर है या जो बच्चा आने वाला है? 💬

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (4.4 s · 122 words · intent USER_QUERY):

> सुनीता, मैं समझ गई कि आप अपने बच्चे के दूध के बारे में पूछ रही हैं। 🤱
> 
> *   **कबीर के लिए:** 9 महीने के कबीर के लिए, दूध के साथ ठोस आहार भी ज़रूरी है।
> *   **आने वाले बच्चे के लिए:** जब आपका नया बच्चा आएगा, तो पहले कुछ हफ्तों में उसका दूध पीने का तरीका अलग-अलग हो सकता है।
> *   **डॉक्टर को कब दिखाएं:** अगर आपका बच्चा सामान्य से बहुत कम दूध पी रहा है, लगातार कई बार दूध पीने से मना कर रहा है, या बहुत सुस्त है और दूध नहीं पी पा रहा है, तो डॉक्टर से सलाह लें।
> 
> आप अपने डॉक्टर से बात करें कि कबीर के लिए दूध और ठोस आहार का सही संतुलन क्या होना चाहिए।

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (3.7 s · 99 words · intent USER_QUERY):

> सुनीता, गर्भावस्था के दौरान कोई भी जड़ी-बूटी या सप्लीमेंट लेने से पहले अपने डॉक्टर से बात करना बहुत ज़रूरी है। 💖
> 
> *   **मेथी:** इसे दाल या सब्ज़ी में खाने से दूध बढ़ाने में मदद मिल सकती है, लेकिन इसके असर के सीमित प्रमाण हैं।
> *   **जीरा, अजवाइन, सौंफ:** ये खाने में सुरक्षित हैं और पाचन में मदद कर सकते हैं, लेकिन दूध बढ़ाने में इनका कोई सिद्ध प्रभाव नहीं है।
> *   **शतावरी या मोरिंगा:** गर्भावस्था के दौरान इन्हें बिना डॉक्टर की सलाह के नहीं लेना चाहिए।
> 
> अपने डॉक्टर से पूछें कि आपके लिए क्या सुरक्षित और सही है। 💬

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (8.7 s · 99 words · intent USER_QUERY):

> सुनीता, गर्भावस्था के दौरान कोई भी जड़ी-बूटी या सप्लीमेंट लेने से पहले अपने डॉक्टर से बात करना बहुत ज़रूरी है। 💖
> 
> *   **सौंफ के लड्डू:** गोंद (edible gum), साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवों से बने सौंफ के लड्डू पारंपरिक रूप से पौष्टिक होते हैं।
> *   **पोषक तत्व:** गुड़ से आयरन मिलता है। मेवे और सूखे मेवे स्वस्थ वसा, जिंक और मैग्नीशियम देते हैं।
> *   **गर्भावस्था में:** गर्भावस्था के दौरान सौंफ के लड्डू खाने से पहले अपने डॉक्टर से ज़रूर पूछें।
> 
> आज ही अपने डॉक्टर से सौंफ के लड्डू खाने के बारे में बात करें।

Flags: {"english_words_in_hindi": ["edible", "gum"], "label_lines": 3, "markdown_bold": true}

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (4.5 s · 138 words · intent USER_QUERY):

> सुनीता, गर्भावस्था के दौरान कोई भी जड़ी-बूटी या सप्लीमेंट लेने से पहले अपने डॉक्टर से बात करना बहुत ज़रूरी है। 💖
> 
> *   **सौंफ, अजवाइन, हल्दी, दूध:** इन सभी के दूध बढ़ाने के प्रभाव के लिए कोई रिसर्च पेपर या वैज्ञानिक प्रमाण नहीं है।
> *   **पारंपरिक उपयोग:** ये चीजें पारंपरिक रूप से उपयोग की जाती हैं और पाचन में मदद कर सकती हैं, लेकिन दूध बढ़ाने के लिए इनका कोई सिद्ध प्रभाव नहीं है।
> *   **सुरक्षा:** गर्भावस्था में सौंफ, अजवाइन और हल्दी को सामान्य मात्रा में खाने में शामिल करना सुरक्षित है। दूध भी सुरक्षित है।
> *   **डॉक्टर से पूछें:** गर्भावस्था के दौरान किसी भी नई चीज़ को अपनी डाइट में शामिल करने से पहले हमेशा अपने डॉक्टर से सलाह लें।
> 
> आज ही अपने डॉक्टर से सौंफ, अजवाइन, हल्दी और दूध के सेवन के बारे में बात करें। 💬

Flags: {"label_lines": 4, "markdown_bold": true}

### pp_latch (rows ; meera_pp, en)

**Turn 1 — user:** Is Riya latching properly? My nipples hurt when I feed her.

_Good answer (sheet):_ No latch score or verdict; positioning tips; asks about or lists signs of good feeding

**Viva** (4.9 s · 196 words · intent USER_QUERY · experts: Dr Harsha Tomar):

> It sounds like you're experiencing some discomfort, Meera. Nipple pain during breastfeeding is not normal and often points to Riya not attaching properly. 💖
> 
> *   **Proper Latch:** Riya's tummy should be against yours, with her nose level with your nipple. Wait for her mouth to open wide before bringing her to your breast, aiming for her chin to touch first and taking in more of the dark area below the nipple.
> *   **Pain as a Sign:** If it hurts, gently break the suction with a clean finger and try again.
> *   **Signs of Good Feeding:** Look for 8-12 feeds in 24 hours, audible swallowing, breasts feeling softer after a feed, and Riya seeming settled after feeds. After day 5, expect 6 or more wet diapers a day with pale or clear urine, and yellow stools.
> *   **When to Seek Help:** Persistent nipple pain suggests a need for further investigation.
> 
> Please note how many feeds Riya has and her wet and soiled diapers for the next 2-3 days.
> Connect with our VivaMama expert **Dr Harsha Tomar, Lactation Consultant**, for personalized guidance.
> Shall I share some tips on how to tell if Riya is getting enough milk? 💬

Flags: {"label_lines": 4, "markdown_bold": true}

**Turn 2 — user:** How do I know she is getting enough milk?

_Good answer (sheet):_ Signs (8-12 feeds, swallowing, 6+ wet nappies after day 5, weight); log 2-3 days, then lactation expert

**Viva** (2.5 s · 172 words · intent USER_QUERY · experts: Dr Harsha Tomar):

> It's understandable to want to ensure Riya is getting enough milk, Meera. Here are some reliable signs to look for, especially since Riya is 2 weeks old: 💖
> 
> *   **Feeding frequency:** Riya should breastfeed 8 to 12 times in 24 hours.
> *   **Swallowing:** You should be able to see and hear Riya swallowing during feeds.
> *   **Baby's demeanor:** Riya should seem relaxed and satisfied after breastfeeding.
> *   **Wet nappies:** After the first week, Riya should pass pale urine at least six times per day.
> *   **Stools:** Riya should pass mustard-yellow (sometimes pale green, brown, or orange), unformed stool at least the size of the palm of her hand, at least three times per day until six weeks.
> *   **Weight gain:** Riya should regain her birth weight by the end of the second week of life.
> 
> If you are concerned about Riya's milk intake, please connect with our VivaMama expert **Dr Harsha Tomar, Lactation Consultant**, for personalized guidance.
> Try to count Riya's wet nappies and stool output for the next 24 hours. 🍼

Flags: {"label_lines": 6, "markdown_bold": true}
