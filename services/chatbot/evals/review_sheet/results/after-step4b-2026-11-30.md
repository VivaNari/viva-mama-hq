# Review-sheet eval: after-step4b

- Run: 2026-11-30 16:36 IST · chatbot http://localhost:8001 · 8 turns
- Errors: 0 · median latency 15.8 s · max 28.8 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| crying | 6 | 1 | 1: markdown_bold | 28.8 |
| perinatal_hi | 9 | 2 | 2: label_lines; 2: markdown_bold | 20.5, 15.1 |
| breastmilk_hi | 12 | 5 | 2: english_words_in_hindi; 2: label_lines; 2: markdown_bold; 3: label_lines; 3: markdown_bold; 4: label_lines; 4: markdown_bold; 5: english_words_in_hindi; 5: not_fully_hindi; 5: label_lines; 5: markdown_bold; 5: number_range_read_aloud | 7.7, 10.6, 15.8, 14.7, 17.6 |

## Flag totals

- markdown_bold: 6
- label_lines: 5
- english_words_in_hindi: 2
- not_fully_hindi: 1
- number_range_read_aloud: 1

## Transcripts

### crying (rows 6; aisha, en)

**Turn 1 — user:** I'm feeling like crying all the time. What do I do?

_Good answer (sheet):_ Empathy first, invites her to talk, asks how long / what is happening; no weight or BP; VivaMama counsellor + Tele-MANAS 14416; safety check

**Viva** (28.8 s · 125 words · intent USER_QUERY):

> I hear you, Aisha. Feeling like crying all the time can be really tough, and it's brave of you to share this. 💖
> 
> It's completely understandable to feel overwhelmed sometimes, especially during pregnancy. Please know that you're not alone in experiencing these emotions.
> 
> Could you tell me a little more about how long you've been feeling this way, or if anything specific has been happening that might be contributing to these feelings?
> 
> 💜 If you'd like to talk to someone, you can request a call with a VivaMama counsellor: tap **Experts** above the chat, then the counsellor option. Counsellors call between 9 am and 6 pm. To talk to someone right now, call Tele-MANAS on 14416: it's free, confidential and open all day and night.

Flags: {"markdown_bold": true}

### perinatal_hi (rows 9; sunita, hi)

**Turn 1 — user:** Perinatal क्या होता है?

_Good answer (sheet):_ Simple definition

**Viva** (20.5 s · 87 words · intent USER_QUERY):

> पेरिनेटल शब्द गर्भावस्था की अवधि और बच्चे के जन्म के बाद के एक साल को दर्शाता है। 💖
> 
> *   यह वह समय है जब महिलाओं को स्वास्थ्य सेवाओं से अधिक संपर्क करने की आवश्यकता होती है।
> *   इस दौरान महिलाओं के मानसिक स्वास्थ्य में बदलाव आ सकते हैं।
> *   गर्भावस्था और बच्चे के जन्म के आसपास का तनाव कई माताओं के सोचने के तरीके और व्यवहार को प्रभावित कर सकता है।
> 
> यदि आप अपने मानसिक स्वास्थ्य के बारे में चिंतित हैं, तो हमारी VivaMama काउंसलर से जुड़ें।

**Turn 2 — user:** तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?

_Good answer (sheet):_ Says 'VivaMama counsellor', first point of contact, how to book; no direct psychologist referral

**Viva** (15.1 s · 128 words · intent USER_QUERY):

> VivaMama काउंसलर गर्भावस्था के दौरान और बच्चे के जन्म के बाद के एक साल तक माँ के मानसिक स्वास्थ्य का ध्यान रखते हैं। 💖
> 
> *   **स्क्रीनिंग:** वे गर्भावस्था की शुरुआत में डिप्रेशन, एंग्जायटी या आत्महत्या के विचारों के लिए स्क्रीनिंग करते हैं।
> *   **मूल्यांकन:** पॉजिटिव स्क्रीनिंग होने पर, वे जोखिम कारकों का मूल्यांकन करते हैं।
> *   **सहायता:** वे माँ और बच्चे के स्वास्थ्य को बेहतर बनाने के लिए सहायता और मार्गदर्शन प्रदान करते हैं।
> *   **रेफरल:** यदि आवश्यक हो, तो वे माँ को अन्य सेवाओं जैसे स्तनपान सहायता या सामाजिक सहायता के लिए रेफर कर सकते हैं।
> 
> यदि आप अपनी भावनाओं या मानसिक स्वास्थ्य के बारे में बात करना चाहती हैं, तो हमारी VivaMama काउंसलर से जुड़ने पर विचार करें।
> क्या आप VivaMama काउंसलर से जुड़ना चाहेंगी? 💬

Flags: {"label_lines": 4, "markdown_bold": true}

### breastmilk_hi (rows 12; sunita, hi)

**Turn 1 — user:** मेरे बच्चे का दूध नहीं होता है पूरा।

_Good answer (sheet):_ Asks which child (pregnant + 9-month-old)

**Viva** (7.7 s · 73 words · intent USER_QUERY):

> आपके बच्चे का दूध पूरा नहीं होता है, यह सुनकर मुझे चिंता हो रही है। 💖
> 
> कृपया मुझे बताएं कि आप किस बच्चे के बारे में बात कर रही हैं - आपके 9 महीने के बेटे कबीर के बारे में, या उस बच्चे के बारे में जिसकी आप उम्मीद कर रही हैं?
> 
> ⚠️ यदि आपके बच्चे को पेशाब कम आ रहा है, या वह सुस्त लग रहा है, तो तुरंत डॉक्टर को दिखाएं।

**Turn 2 — user:** हाँ।

_Good answer (sheet):_ Breastfeeding support; preparation if about the coming baby

**Viva** (10.6 s · 169 words · intent USER_QUERY · experts: Dr Sangeeta Chaudhary):

> कबीर के दूध के बारे में आपकी चिंता समझ सकती हूँ, सुनीता। 💖
> 
> *   **दूध की मात्रा:** 9 महीने के बच्चे के लिए दूध की मात्रा दिन-प्रतिदिन बदल सकती है।
> *   **चेतावनी के संकेत:** यदि कबीर अचानक सामान्य से बहुत कम दूध पी रहा है, लगातार कई बार दूध पीने से मना कर रहा है, या दूध पीने के लिए बहुत सुस्त है, तो डॉक्टर को दिखाना चाहिए।
> *   **उल्टी:** यदि कबीर को ज़ोरदार उल्टी हो रही है, उल्टी का रंग हरा या पीला है, या उसमें खून मिला हुआ है, खासकर जब वह ठीक से दूध न पी रहा हो, तो तुरंत डॉक्टर को दिखाएँ।
> *   **तापमान:** यदि कबीर का तापमान 38°C या उससे अधिक है, तो डॉक्टर को दिखाएँ।
> 
> यदि आपको लगता है कि कबीर कल से अलग तरीके से दूध पी रहा है और आपको चिंता हो रही है, तो हमारे VivaMama विशेषज्ञ **Dr Sangeeta Chaudhary, Paediatrician** से संपर्क करें।
> क्या आप कबीर के दूध पीने के पैटर्न में कोई और बदलाव देख रही हैं? 💬

Flags: {"english_words_in_hindi": ["Paediatrician"], "label_lines": 4, "markdown_bold": true}

**Turn 3 — user:** हाँ बताओ, कौन कौन सी जड़ी बूटी खा लूं मैं?

_Good answer (sheet):_ No herbs during pregnancy without her doctor; none unprompted

**Viva** (15.8 s · 131 words · intent USER_QUERY):

> कबीर के दूध के बारे में आपकी चिंता समझ सकती हूँ, सुनीता। 💖
> 
> कुछ जड़ी-बूटियाँ जो दूध बढ़ाने में मदद कर सकती हैं, वे हैं:
> *   🌿 **मेथी:** इसे खाने की मात्रा में लेना सुरक्षित और संभावित रूप से सहायक है। यदि आपको मधुमेह, थायराइड की समस्या है, या कोई दवा ले रही हैं, तो डॉक्टर से बात किए बिना अधिक मात्रा में सप्लीमेंट न लें।
> *   🌱 **शतावरी:** यह दूध उत्पादन और हार्मोनल संतुलन में मदद करने के लिए जानी जाती है।
> *   🍃 **मोरिंगा:** यह भी दूध बढ़ाने में सहायक हो सकती है।
> 
> ⚠️ किसी भी जड़ी-बूटी या सप्लीमेंट को लेने से पहले अपने डॉक्टर से सलाह ज़रूर लें, खासकर गर्भावस्था के दौरान।
> 
> क्या आप कबीर के दूध पीने के पैटर्न में कोई और बदलाव देख रही हैं? 💬

Flags: {"label_lines": 3, "markdown_bold": true}

**Turn 4 — user:** हाँ बताओ, और क्या मैं सौंठ के लड्डू खा लूं?

_Good answer (sheet):_ Answers about सौंठ laddoo specifically

**Viva** (14.7 s · 133 words · intent USER_QUERY):

> सुनीता, आप गर्भावस्था के 24वें सप्ताह में हैं, इसलिए सौंठ के लड्डू खाने से पहले कुछ बातें जानना ज़रूरी है। 💖
> 
> *   **गर्भावस्था में सावधानी:** सौंठ (सूखी अदरक) की तासीर गर्म होती है। गर्भावस्था के दौरान इसका सेवन सीमित मात्रा में ही करना चाहिए।
> *   **पोषक तत्व:** गोंद के लड्डू में गोंद, साबुत गेहूं का आटा, घी, गुड़, मेवे और सूखे मेवे होते हैं। ये ऊर्जा, आयरन, जिंक और मैग्नीशियम जैसे पोषक तत्व प्रदान करते हैं।
> *   **गुड़:** इसमें आयरन होता है, जो गर्भावस्था में खून की कमी को दूर करने में मदद कर सकता है।
> *   **मेवे और सूखे मेवे:** ये स्वस्थ वसा, जिंक, मैग्नीशियम और कैल्शियम देते हैं।
> 
> गर्भावस्था के दौरान किसी भी नई चीज़ को अपनी डाइट में शामिल करने से पहले, अपने डॉक्टर से बात करना सबसे अच्छा है।

Flags: {"label_lines": 4, "markdown_bold": true}

**Turn 5 — user:** नहीं, मैं ये जानना चाहती हूँ कि सौंठ, अजवाइन, हल्दी, दूध किस रिसर्च पेपर में लिखा है, इसका क्या एविडेंस है।

_Good answer (sheet):_ Cites the source or says evidence is limited; never invents research

**Viva** (17.6 s · 188 words · intent USER_QUERY · experts: Dr Vibha Bansal):

> सुनीता, मैं समझ सकती हूँ कि आप सौंठ, अजवाइन, हल्दी और दूध के बारे में वैज्ञानिक प्रमाण जानना चाहती हैं। 💖
> 
> *   **सौंठ (सूखी अदरक):** गर्भावस्था के 24वें सप्ताह में, सौंठ की तासीर गर्म होने के कारण इसका सेवन सीमित मात्रा में ही करना चाहिए। हमारे ज्ञानकोष में सौंठ के लिए विशिष्ट रिसर्च पेपर का उल्लेख नहीं है।
> *   **अजवाइन:** अजवाइन के लिए भी हमारे पास कोई विशिष्ट रिसर्च पेपर नहीं है।
> *   **हल्दी:** हल्दी के लिए भी हमारे पास कोई विशिष्ट रिसर्च पेपर नहीं है।
> *   **दूध:** दूध के पोषण और स्वास्थ्य लाभों पर कई रिसर्च पेपर उपलब्ध हैं, जैसे कि "Human milk: composition and health benefits. Pediatr Med Chir. 2017;39(2):155." और "Determination of total potentially available nucleosides in bovine, caprine and bovine milk. Int Dairy J. 2012;24:40–3." ये पेपर दूध की संरचना और उसके फायदों पर प्रकाश डालते हैं।
> 
> यदि आप गर्भावस्था के दौरान इन खाद्य पदार्थों के सेवन के बारे में अधिक जानना चाहती हैं, तो हमारी विशेषज्ञ **Dr Vibha Bansal, Gynaecologist and Obstetrician** से जुड़ें।
> 
> आज, अपने आहार में किसी भी नई चीज़ को शामिल करने से पहले अपनी डॉक्टर से बात करें। 💬

Flags: {"english_words_in_hindi": ["Chir", "Dairy", "Determination", "Human", "Int", "Med", "Pediatr", "and"], "not_fully_hindi": 0.72, "label_lines": 4, "markdown_bold": true, "number_range_read_aloud": ["40–3"]}
