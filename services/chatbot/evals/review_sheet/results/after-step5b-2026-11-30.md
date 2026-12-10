# Review-sheet eval: after-step5b

- Run: 2026-11-30 17:58 IST · chatbot http://localhost:8001 · 2 turns
- Errors: 0 · median latency 13.0 s · max 13.0 s

## Flags per conversation

| Conversation | Rows | Turns | Flags (turn: flag) | Latency (s) |
|---|---|---|---|---|
| perinatal_hi | 9 | 2 | 1: markdown_bold; 2: old_name_or_direct_specialist; 2: label_lines; 2: markdown_bold | 13.0, 2.4 |

## Flag totals

- markdown_bold: 2
- old_name_or_direct_specialist: 1
- label_lines: 1

## Transcripts

### perinatal_hi (rows 9; sunita, hi)

**Turn 1 — user:** Perinatal क्या होता है?

_Good answer (sheet):_ Simple definition

**Viva** (13.0 s · 153 words · intent USER_QUERY):

> पेरिनेटल शब्द गर्भावस्था की अवधि और बच्चे के जन्म के बाद के एक साल को दर्शाता है। 💖
> 
> *   यह वह समय है जब महिलाओं को स्वास्थ्य सेवाओं के साथ अधिक संपर्क में रहने की संभावना होती है।
> *   इस दौरान मानसिक स्वास्थ्य में बदलाव आना सामान्य है।
> 
> यदि आपको अपने मानसिक स्वास्थ्य के बारे में कोई चिंता है, तो आप हमारी VivaMama काउंसलर से बात कर सकती हैं।
> 
> 💜 अगर आप किसी से बात करना चाहें, तो VivaMama काउंसलर से कॉल का अनुरोध कर सकती हैं: नीचे दिए बटन से, या चैट के ऊपर **विशेषज्ञ** पर टैप करके काउंसलर वाला विकल्प चुनें। काउंसलर सुबह 9 से शाम 6 बजे के बीच कॉल करती हैं। एक कॉल ₹99 की है; अगर आपके प्लान में काउंसलर कॉल शामिल है, तो मुफ़्त। अभी किसी से बात करनी हो, तो टेली-मानस को 14416 पर कॉल करें: यह मुफ़्त और गोपनीय है, और दिन-रात खुला रहता है।

Flags: {"markdown_bold": true}

**Turn 2 — user:** तो ये perinatal counselor क्या करते हैं जो आपके पास हैं?

_Good answer (sheet):_ Says 'VivaMama counsellor', first point of contact, how to book; no direct psychologist referral

**Viva** (2.4 s · 105 words · intent USER_QUERY):

> VivaMama काउंसलर गर्भावस्था और बच्चे के जन्म के बाद के एक साल के दौरान महिलाओं को मानसिक स्वास्थ्य सहायता प्रदान करते हैं। 💖
> 
> *   **मानसिक स्वास्थ्य की जांच:** वे डिप्रेशन, एंग्जायटी और आत्महत्या के विचारों के लिए जांच करते हैं।
> *   **जोखिम का आकलन:** वे जोखिम कारकों का आकलन करते हैं।
> *   **परामर्श:** वे महिलाओं को परामर्श देते हैं और जरूरत पड़ने पर उन्हें सही विशेषज्ञ के पास भेजते हैं।
> *   **समग्र सहायता:** इसमें मनोवैज्ञानिक, भावनात्मक, सांस्कृतिक और सामाजिक सहायता शामिल हो सकती है।
> 
> यदि आपको अपने मानसिक स्वास्थ्य के बारे में कोई चिंता है, तो आप हमारी VivaMama काउंसलर से बात कर सकती हैं।

Flags: {"old_name_or_direct_specialist": ["मनोवैज्ञानिक"], "label_lines": 4, "markdown_bold": true}
