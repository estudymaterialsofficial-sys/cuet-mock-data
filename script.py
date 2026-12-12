import os
import sys
import json
import html
import datetime
import subprocess
from google import genai
from google.genai import types
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

# ==============================================================================
# 1. MASTER SYLLABUS QUEUE (Auto-tracks progress via published_tracker.json)
# ==============================================================================
TRACKER_FILE = "published_tracker.json"

SYLLABUS_QUEUE = {
    "cuet": [
        {"id": "cuet-history", "subject": "History", "file": "CUET-UG-History-questions.json", "hindi_name": "इतिहास"},
        {"id": "cuet-polsci", "subject": "Political Science", "file": "CUET-UG-Political-Science-questions.json", "hindi_name": "राजनीति विज्ञान"},
        {"id": "cuet-geography", "subject": "Geography", "file": "CUET-UG-Geography-questions.json", "hindi_name": "भूगोल"},
        {"id": "cuet-economics", "subject": "Economics", "file": "CUET-UG-Economics-questions.json", "hindi_name": "अर्थशास्त्र"},
        {"id": "cuet-physics", "subject": "Physics", "file": "CUET-UG-Physics-questions.json", "hindi_name": "भौतिकी"},
        {"id": "cuet-chemistry", "subject": "Chemistry", "file": "CUET-UG-Chemistry-questions.json", "hindi_name": "रसायन विज्ञान"},
        {"id": "cuet-biology", "subject": "Biology", "file": "CUET-UG-Biology-questions.json", "hindi_name": "जीवविज्ञान"},
        {"id": "cuet-maths", "subject": "Mathematics", "file": "CUET-UG-Mathematics-questions.json", "hindi_name": "गणित"},
        {"id": "cuet-accountancy", "subject": "Accountancy", "file": "CUET-UG-Accountancy-questions.json", "hindi_name": "लेखाशास्त्र"},
        {"id": "cuet-bst", "subject": "Business Studies", "file": "CUET-UG-Business-Studies-questions.json", "hindi_name": "व्यवसाय अध्ययन"},
        {"id": "cuet-general-test", "subject": "General Test", "file": "CUET-UG-General-Test-questions.json", "hindi_name": "सामान्य परीक्षा (GK & Reasoning)"},
        {"id": "cuet-hindi", "subject": "Hindi", "file": "CUET-UG-Hindi-questions.json", "hindi_name": "हिन्दी भाषा"},
    ],
    "bseb12": [
        {"id": "bseb12-phy-ch1", "class": "12", "stream": "Science", "subject": "Physics", "book": "NCERT Physics Part 1", "chapter": "Chapter 1: विद्युत आवेश तथा क्षेत्र (Electric Charges and Fields)"},
        {"id": "bseb12-phy-ch2", "class": "12", "stream": "Science", "subject": "Physics", "book": "NCERT Physics Part 1", "chapter": "Chapter 2: स्थिर वैद्युत विभव तथा धारिता (Electrostatic Potential and Capacitance)"},
        {"id": "bseb12-chem-ch1", "class": "12", "stream": "Science", "subject": "Chemistry", "book": "NCERT Chemistry Part 1", "chapter": "Chapter 1: विलयन (Solutions)"},
        {"id": "bseb12-bio-ch1", "class": "12", "stream": "Science", "subject": "Biology", "book": "NCERT Biology", "chapter": "Chapter 1: पुष्पी पादपों में लैंगिक जनन (Sexual Reproduction in Flowering Plants)"},
        {"id": "bseb12-hist-ch1", "class": "12", "stream": "Arts", "subject": "History", "book": "NCERT Themes in Indian History I", "chapter": "Chapter 1: ईंटें, मनके तथा अस्थियाँ (हड़प्पा सभ्यता)"},
        {"id": "bseb12-pol-ch1", "class": "12", "stream": "Arts", "subject": "Political Science", "book": "NCERT Politics in India Since Independence", "chapter": "Chapter 1: राष्ट्र निर्माण की चुनौतियाँ"},
        {"id": "bseb12-geo-ch1", "class": "12", "stream": "Arts", "subject": "Geography", "book": "NCERT Human Geography", "chapter": "Chapter 1: मानव भूगोल – प्रकृति एवं विषय क्षेत्र"},
        {"id": "bseb12-acc-ch1", "class": "12", "stream": "Commerce", "subject": "Accountancy", "book": "NCERT Accountancy Part 1", "chapter": "Chapter 1: साझेदारी फर्मों का लेखांकन – आधारभूत अवधारणाएँ"},
        {"id": "bseb12-bst-ch1", "class": "12", "stream": "Commerce", "subject": "Business Studies", "book": "NCERT Business Studies Part 1", "chapter": "Chapter 1: प्रबंध की प्रकृति एवं महत्व"},
        {"id": "bseb12-eng-ch1", "class": "12", "stream": "Language", "subject": "English", "book": "Rainbow Part 2", "chapter": "Chapter 1: Indian Civilization and Culture (Mahatma Gandhi)"},
    ],
    "bseb10": [
        {"id": "bseb10-sci-ch1", "class": "10", "stream": "Matric", "subject": "Science", "book": "NCERT / SCERT Vigyan", "chapter": "Chapter 1: रासायनिक अभिक्रियाएँ एवं समीकरण (Chemical Reactions and Equations)"},
        {"id": "bseb10-sci-ch2", "class": "10", "stream": "Matric", "subject": "Science", "book": "NCERT / SCERT Vigyan", "chapter": "Chapter 2: अम्ल, क्षारक एवं लवण (Acids, Bases and Salts)"},
        {"id": "bseb10-sci-ch10", "class": "10", "stream": "Matric", "subject": "Science", "book": "NCERT / SCERT Vigyan", "chapter": "Chapter 10: प्रकाश – परावर्तन तथा अपवर्तन (Light Reflection and Refraction)"},
        {"id": "bseb10-sst-hist-ch1", "class": "10", "stream": "Matric", "subject": "Social Science", "book": "इतिहास की दुनिया भाग-2", "chapter": "Chapter 1: यूरोप में राष्ट्रवाद (Nationalism in Europe)"},
        {"id": "bseb10-math-ch1", "class": "10", "stream": "Matric", "subject": "Mathematics", "book": "NCERT Ganit Class 10", "chapter": "Chapter 1: वास्तविक संख्याएँ (Real Numbers)"},
        {"id": "bseb10-hin-ch1", "class": "10", "stream": "Matric", "subject": "Hindi", "book": "गोधूलि भाग-2", "chapter": "Chapter 1: श्रम विभाजन और जाति प्रथा (भीमराव अंबेडकर)"},
    ],
    "ncert": [
        {"id": "ncert-10-sci-ch1", "class": "10", "stream": "NCERT", "subject": "Science", "book": "NCERT Class 10 Science", "chapter": "Chapter 1: Chemical Reactions and Equations (रासायनिक अभिक्रियाएँ एवं समीकरण)"},
        {"id": "ncert-12-pol-ch1", "class": "12", "stream": "NCERT", "subject": "Political Science", "book": "NCERT Class 12 Political Science", "chapter": "Chapter 1: The End of Bipolarity (दो ध्रुवीयता का अंत)"},
    ],
}


def load_tracker():
    if os.path.exists(TRACKER_FILE):
        with open(TRACKER_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"published": []}


def save_tracker(tracker):
    with open(TRACKER_FILE, "w", encoding="utf-8") as f:
        json.dump(tracker, f, ensure_ascii=False, indent=2)


def get_next_item(section, tracker):
    done = set(tracker.get("published", []))
    for item in SYLLABUS_QUEUE.get(section, []):
        if item["id"] not in done:
            return item
    return None


# ==============================================================================
# 2. GEMINI CONTENT GENERATORS (Strict JSON Mode — Zero Parsing Errors)
# ==============================================================================
def generate_cuet_json(client, item):
    prompt = f"""
You are an expert NTA CUET UG exam paper setter.
Generate 50 authentic, high-quality, exam-level CUET UG Multiple Choice Questions (including PYQ-pattern and NCERT Class 12 based questions) for the subject: "{item['subject']}" ({item['hindi_name']}).

Return ONLY a JSON array of 50 objects matching this EXACT schema (used by the live NTA CBT engine on estudymaterials.com):
[
  {{
    "id": 1,
    "passage": "",
    "passageHi": "",
    "question": "Clear English question text",
    "questionHi": "शुद्ध हिंदी में वही प्रश्न",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "optionsHi": ["विकल्प A", "विकल्प B", "विकल्प C", "विकल्प D"],
    "correctAnswer": 1,
    "explanation": "Concise, accurate English explanation",
    "explanationHi": "सटीक और आसान हिंदी व्याख्या"
  }}
]

Rules:
- "correctAnswer" MUST be a 1-based integer: 1, 2, 3, or 4.
- Every question MUST have exactly 4 options in both English and Hindi.
- Questions must be 100% factually verified against NCERT Class 12 / NTA CUET UG syllabus.
- Leave "passage" and "passageHi" as "" unless it is a passage-based question.
"""
    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.3,
        ),
    )
    data = json.loads(response.text)
    if not isinstance(data, list) or len(data) < 10:
        raise ValueError("CUET JSON array is too short or invalid.")
    return data


def generate_chapter_data(client, item):
    board_name = "NCERT" if item["stream"] == "NCERT" else "Bihar Board (BSEB)"
    exam_label = "Matric" if item["class"] == "10" else "Intermediate"

    prompt = f"""
You are an expert {board_name} Class {item['class']} teacher and SEO specialist for estudymaterials.com.
Create complete, original, AdSense-safe Hindi-medium study material for:
- Board: {board_name}
- Class: {item['class']} ({item['stream']})
- Subject: {item['subject']}
- Book: {item['book']}
- Chapter: {item['chapter']}

Return ONLY a valid JSON object with this EXACT structure:
{{
  "seo_title": "SEO-friendly Hindi+English title under 75 chars",
  "meta_description": "Compelling 140-155 char Hindi/English meta description",
  "intro_paragraph": "2-3 sentence helpful introduction in natural Hindi for students",
  "mcqs": [
    {{
      "q": "प्रश्न टेक्स्ट (शुद्ध हिंदी में)",
      "o": ["विकल्प A", "विकल्प B", "विकल्प C", "विकल्प D"],
      "a": 0,
      "e": "सटीक और स्पष्ट हिंदी व्याख्या (1-2 वाक्य)",
      "tag": "📌 {exam_label} 2024"
    }}
  ],
  "subjective_qa": [
    {{
      "type": "लघु उत्तरीय (2 अंक)",
      "question": "महत्वपूर्ण सब्जेक्टिव प्रश्न",
      "answer": "बोर्ड एग्जाम में पूरे अंक दिलाने वाला साफ और सटीक उत्तर (3-5 वाक्य)",
      "tag": "VVI 2026"
    }}
  ],
  "summary_points": [
    "अध्याय का मुख्य बिंदु 1",
    "अध्याय का मुख्य बिंदु 2",
    "अध्याय का मुख्य बिंदु 3",
    "अध्याय का मुख्य बिंदु 4",
    "अध्याय का मुख्य बिंदु 5"
  ],
  "faqs": [
    {{
      "q": "छात्रों द्वारा पूछा जाने वाला सामान्य प्रश्न",
      "a": "स्पष्ट और संक्षिप्त उत्तर"
    }}
  ]
}}

Rules:
- Generate exactly 25 high-value Objective MCQs in "mcqs" (0-based correct index "a": 0, 1, 2, or 3).
- Add realistic PYQ / VVI tags on important questions (e.g. "📌 {exam_label} 2025", "📌 {exam_label} 2024", "📌 VVI 2026", or "" if normal).
- Generate 6 high-value Subjective Q&As (4 Short Answer 2-mark + 2 Long Answer 5-mark).
- Generate 4 helpful FAQs.
- Ensure 100% factual accuracy and clean Devanagari Hindi.
"""
    response = client.models.generate_content(
        model="gemini-1.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.3,
        ),
    )
    return json.loads(response.text)


# ==============================================================================
# 3. EXACT "बातचीत" MASTER HTML BUILDER (Sound FX + PYQ Tags + 4 SEO Schemas)
# ==============================================================================
def build_bseb_html(item, data):
    today_iso = datetime.date.today().isoformat()
    board_name = "NCERT" if item["stream"] == "NCERT" else "Bihar Board (BSEB)"
    total_q = len(data["mcqs"])

    schema_learning = {
        "@context": "https://schema.org",
        "@type": "LearningResource",
        "name": data["seo_title"],
        "description": data["meta_description"],
        "educationalLevel": f"Class {item['class']}",
        "inLanguage": "hi",
        "learningResourceType": "Quiz and Study Notes",
        "isAccessibleForFree": True,
        "provider": {"@type": "Organization", "name": "eStudyMaterials", "url": "https://www.estudymaterials.com"},
    }
    schema_breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": board_name, "item": "https://www.estudymaterials.com/"},
            {"@type": "ListItem", "position": 2, "name": f"Class {item['class']} {item['subject']}", "item": "https://www.estudymaterials.com/p/sitemap.html"},
            {"@type": "ListItem", "position": 3, "name": item["chapter"]},
        ],
    }
    schema_faq = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in data.get("faqs", [])
        ],
    }
    schema_blog = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": data["seo_title"],
        "description": data["meta_description"],
        "datePublished": today_iso,
        "dateModified": today_iso,
        "inLanguage": "hi",
        "author": {"@type": "Organization", "name": "eStudyMaterials"},
        "publisher": {"@type": "Organization", "name": "eStudyMaterials", "url": "https://www.estudymaterials.com"},
    }

    subj_html_parts = []
    for idx, sq in enumerate(data.get("subjective_qa", []), 1):
        tag_badge = f'<span class="exam-tag">{html.escape(sq.get("tag", ""))}</span>' if sq.get("tag") else ""
        subj_html_parts.append(f"""
        <details class="subj-card">
          <summary><span class="q-num-label">प्रश्न {idx} ({html.escape(sq['type'])}):</span> {html.escape(sq['question'])} {tag_badge}</summary>
          <div class="subj-ans"><strong>उत्तर:</strong> {html.escape(sq['answer'])}</div>
        </details>""")
    subjective_block = "\n".join(subj_html_parts)

    summary_items = "\n".join(f"<li>{html.escape(pt)}</li>" for pt in data.get("summary_points", []))
    faq_items = "\n".join(
        f'<div class="faq-item"><h4>❓ {html.escape(f["q"])}</h4><p>{html.escape(f["a"])}</p></div>'
        for f in data.get("faqs", [])
    )

    mcq_json_str = json.dumps(data["mcqs"], ensure_ascii=False)

    return f"""<!-- SEO Schemas (4-Layer) -->
<script type="application/ld+json">{json.dumps(schema_learning, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(schema_breadcrumb, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(schema_faq, ensure_ascii=False)}</script>
<script type="application/ld+json">{json.dumps(schema_blog, ensure_ascii=False)}</script>

<style>
#esm-quiz-scope{{max-width:720px;margin:0 auto;font-family:'Hind','Segoe UI',sans-serif;color:#1e293b;line-height:1.65}}
#esm-quiz-scope .chapter-header{{background:linear-gradient(135deg,#1565c0,#0d47a1);color:#fff;padding:22px;border-radius:14px;margin-bottom:18px}}
#esm-quiz-scope .chapter-header h2{{margin:0 0 8px;font-size:1.35rem;color:#fff}}
#esm-quiz-scope .chapter-header p{{margin:0;font-size:.95rem;opacity:.95;color:#f1f5f9}}
#esm-quiz-scope .info-grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:10px;margin-bottom:20px}}
@media(min-width:600px){{#esm-quiz-scope .info-grid{{grid-template-columns:repeat(4,1fr)}}}}
#esm-quiz-scope .info-box{{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:10px;text-align:center;font-size:.85rem;color:#0f172a}}
#esm-quiz-scope .info-box strong{{display:block;color:#1565c0;font-size:.78rem;margin-bottom:2px}}
#esm-quiz-scope .q-card{{background:#fff;border:1.5px solid #eceff1;border-radius:12px;padding:18px;margin-bottom:16px;transition:all .2s}}
#esm-quiz-scope .q-card:hover{{border-color:#1565c0;box-shadow:0 4px 14px rgba(21,101,192,.08)}}
#esm-quiz-scope .q-title{{font-size:1.03rem;font-weight:600;margin-bottom:12px;color:#0f172a}}
#esm-quiz-scope .q-num-label{{color:#1565c0;font-weight:700;margin-right:4px}}
#esm-quiz-scope .exam-tag{{display:inline-block;background:#1565c0;color:#fff;font-size:.72rem;font-weight:700;padding:2px 8px;border-radius:4px;margin-left:6px;vertical-align:middle}}
#esm-quiz-scope .opt-list{{display:grid;gap:10px}}
#esm-quiz-scope .opt-item{{display:flex;align-items:center;gap:10px;padding:10px 12px;border:1.5px solid #e2e8f0;border-radius:10px;cursor:pointer;background:#fff;color:#0f172a;transition:all .15s}}
#esm-quiz-scope .opt-item:hover{{border-color:#1565c0;background:#f0f7ff}}
#esm-quiz-scope .opt-label{{width:32px;height:32px;min-width:32px;display:flex;align-items:center;justify-content:center;background:#fff3e0;border:1px solid #ffcc80;border-radius:8px;font-weight:700;color:#e65100}}
#esm-quiz-scope .opt-text{{flex:1}}
#esm-quiz-scope .feedback-icon{{opacity:0;font-weight:700}}
#esm-quiz-scope .opt-item.locked{{pointer-events:none}}
#esm-quiz-scope .opt-item.correct{{background:#e8f5e9;border-color:#2e7d32;color:#1b5e20}}
#esm-quiz-scope .opt-item.correct .feedback-icon{{opacity:1;color:#2e7d32}}
#esm-quiz-scope .opt-item.wrong{{background:#ffebee;border-color:#c62828;color:#b71c1c}}
#esm-quiz-scope .exp-content{{display:none;margin-top:12px;padding:12px;background:#fff3e0;border-left:5px solid #ff9800;border-radius:6px;font-size:.92rem;color:#1e293b}}
#esm-quiz-scope #submit-btn{{width:100%;padding:14px;background:#1565c0;color:#fff;border:none;border-radius:10px;font-size:1rem;font-weight:700;cursor:pointer;margin:10px 0 20px}}
#esm-quiz-scope #result-box{{display:none;background:#f0f7ff;border:2px solid #1565c0;border-radius:12px;padding:18px;margin-bottom:22px;text-align:center;color:#0f172a}}
#esm-quiz-scope .section-box{{background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:18px;margin-top:20px;color:#0f172a}}
#esm-quiz-scope .section-box h3{{margin-top:0;color:#1565c0;border-bottom:2px solid #e2e8f0;padding-bottom:8px}}
#esm-quiz-scope .subj-card{{border:1px solid #e2e8f0;border-radius:10px;padding:12px;margin-bottom:10px;background:#f8fafc}}
#esm-quiz-scope .subj-card summary{{cursor:pointer;font-weight:600;color:#0f172a}}
#esm-quiz-scope .subj-ans{{margin-top:10px;padding-top:8px;border-top:1px dashed #cbd5e1;color:#1e293b}}
#esm-quiz-scope .faq-item{{margin-bottom:12px}}
#esm-quiz-scope .faq-item h4{{margin:0 0 4px;color:#0f172a;font-size:.98rem}}
#esm-quiz-scope .faq-item p{{margin:0;font-size:.92rem;color:#334155}}
</style>

<div id="esm-quiz-scope">
  <div class="chapter-header">
    <h2>{html.escape(item['chapter'])}</h2>
    <p>{html.escape(data['intro_paragraph'])}</p>
  </div>

  <div class="info-grid">
    <div class="info-box"><strong>बोर्ड</strong>{html.escape(board_name)}</div>
    <div class="info-box"><strong>कक्षा</strong>Class {html.escape(item['class'])} ({html.escape(item['subject'])})</div>
    <div class="info-box"><strong>पुस्तक</strong>{html.escape(item['book'])}</div>
    <div class="info-box"><strong>कुल प्रश्न</strong>{total_q} Objective + Subjective</div>
  </div>

  <div id="questions-wrapper"></div>
  <button id="submit-btn" type="button">📊 प्रगति रिपोर्ट देखें (Check Score)</button>
  <div id="result-box"></div>

  <div class="section-box">
    <h3>✍️ महत्वपूर्ण सब्जेक्टिव प्रश्न-उत्तर (VVI Subjective Q&amp;A)</h3>
    {subjective_block}
  </div>

  <div class="section-box">
    <h3>📌 अध्याय का त्वरित सारांश (Quick Revision)</h3>
    <ul>{summary_items}</ul>
  </div>

  <div class="section-box">
    <h3>💬 अक्सर पूछे जाने वाले प्रश्न (FAQ)</h3>
    {faq_items}
  </div>
</div>

<script>
(function(){{
  const myData = {mcq_json_str};
  const labels = ["A","B","C","D"];
  const wrapper = document.getElementById("questions-wrapper");
  const startTime = Date.now();
  let audioCtx = null, answered = {{}};

  function initAudio(){{
    if(!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if(audioCtx.state === "suspended") audioCtx.resume();
  }}
  function playSound(freq){{
    try{{
      initAudio();
      const osc = audioCtx.createOscillator(), gain = audioCtx.createGain();
      osc.connect(gain); gain.connect(audioCtx.destination);
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.05, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.12);
      osc.start(); osc.stop(audioCtx.currentTime + 0.12);
    }}catch(e){{}}
  }}

  myData.forEach((q, i) => {{
    const tagHtml = q.tag ? `<span class="exam-tag">${{q.tag}}</span>` : "";
    const card = document.createElement("article");
    card.className = "q-card";
    card.innerHTML = `
      <div class="q-title"><span class="q-num-label">प्रश्न ${{i+1}}.</span> ${{q.q}} ${{tagHtml}}</div>
      <div class="opt-list" id="opts-${{i}}"></div>
      <div class="exp-content" id="exp-${{i}}"></div>`;
    const optList = card.querySelector(`#opts-${{i}}`);
    q.o.forEach((optText, j) => {{
      const opt = document.createElement("div");
      opt.className = "opt-item";
      opt.setAttribute("role", "button");
      opt.setAttribute("tabindex", "0");
      opt.innerHTML = `<span class="opt-label">${{labels[j]}}</span><span class="opt-text">${{optText}}</span><span class="feedback-icon">✔</span>`;
      const pick = () => handleSelect(i, j);
      opt.addEventListener("click", pick);
      opt.addEventListener("keydown", e => {{ if(e.key==="Enter"||e.key===" "){{ e.preventDefault(); pick(); }} }});
      optList.appendChild(opt);
    }});
    wrapper.appendChild(card);
  }});

  function handleSelect(qIdx, sIdx){{
    if(answered[qIdx] !== undefined) return;
    const q = myData[qIdx];
    answered[qIdx] = (sIdx === q.a);
    const items = document.querySelectorAll(`#opts-${{qIdx}} .opt-item`);
    items.forEach((el, idx) => {{
      el.classList.add("locked");
      if(idx === q.a) el.classList.add("correct");
      else if(idx === sIdx) el.classList.add("wrong");
    }});
    const exp = document.getElementById(`exp-${{qIdx}}`);
    if(sIdx === q.a){{
      playSound(800);
      exp.innerHTML = `<strong style="color:#2e7d32;">✔ सही उत्तर!</strong> ${{q.e}}`;
    }} else {{
      playSound(300);
      exp.innerHTML = `<strong style="color:#c62828;">✘ गलत उत्तर!</strong> सही विकल्प <strong>${{labels[q.a]}}</strong> है। ${{q.e}}`;
    }}
    exp.style.display = "block";
  }}

  document.getElementById("submit-btn").addEventListener("click", () => {{
    const total = myData.length;
    const vals = Object.values(answered);
    const correct = vals.filter(Boolean).length;
    const wrong = vals.filter(v => !v).length;
    const skipped = total - vals.length;
    const pct = Math.round((correct / total) * 100);
    const secs = Math.round((Date.now() - startTime) / 1000);
    const res = document.getElementById("result-box");
    res.innerHTML = `<h3>🎯 आपकी प्रगति रिपोर्ट: ${{pct}}%</h3>
      <p>✔ सही: <strong>${{correct}}</strong> | ✘ गलत: <strong>${{wrong}}</strong> | ⏭ छोड़े गए: <strong>${{skipped}}</strong> | ⏱ समय: <strong>${{secs}} सेकंड</strong></p>`;
    res.style.display = "block";
    res.scrollIntoView({{behavior:"smooth"}});
  }});
}})();
</script>"""


# ==============================================================================
# 4. BLOGGER API v3 PUBLISHER (Proper OAuth Installed + Refresh Token)
# ==============================================================================
def publish_to_blogger(blog_id, gcp_creds_str, refresh_token, title, html_content, labels):
    raw = json.loads(gcp_creds_str)
    cfg = raw.get("installed") or raw.get("web") or raw
    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri=cfg.get("token_uri", "https://oauth2.googleapis.com/token"),
        client_id=cfg["client_id"],
        client_secret=cfg["client_secret"],
        scopes=["https://www.googleapis.com/auth/blogger"],
    )
    blogger = build("blogger", "v3", credentials=creds)
    body = {
        "kind": "blogger#post",
        "title": title,
        "content": html_content,
        "labels": labels,
    }
    res = blogger.posts().insert(blogId=blog_id, body=body, isDraft=False).execute()
    return res.get("url") or res.get("id")


def git_commit_and_push(files, message):
    subprocess.run(["git", "config", "user.name", "eStudyMaterials AutoBot"], check=True)
    subprocess.run(["git", "config", "user.email", "eStudyMaterialsOfficial@gmail.com"], check=True)
    subprocess.run(["git", "add"] + files, check=True)
    diff = subprocess.run(["git", "diff", "--cached", "--quiet"])
    if diff.returncode != 0:
        subprocess.run(["git", "commit", "-m", message], check=True)
        subprocess.run(["git", "push"], check=True)


# ==============================================================================
# 5. MAIN ENTRYPOINT
# ==============================================================================
def main():
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    blog_id = os.environ.get("BLOG_ID", "").strip()
    gcp_creds = os.environ.get("GCP_CREDENTIALS", "").strip()
    refresh_token = os.environ.get("BLOGGER_REFRESH_TOKEN", "").strip()
    section = os.environ.get("TARGET_SECTION", "cuet").strip().lower()

    if not api_key:
        print("ERROR: GEMINI_API_KEY secret is missing.")
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    tracker = load_tracker()
    item = get_next_item(section, tracker)

    if not item:
        print(f"All items in section '{section}' are already published!")
        return

    print(f"Processing [{section}]: {item['id']}")

    if section == "cuet":
        questions = generate_cuet_json(client, item)
        out_file = item["file"]
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(questions, f, ensure_ascii=False, indent=2)
        tracker["published"].append(item["id"])
        save_tracker(tracker)
        git_commit_and_push([out_file, TRACKER_FILE], f"Auto-generate CUET {item['subject']} 50 MCQs")
        print(f"SUCCESS: Saved & pushed {out_file} ({len(questions)} bilingual MCQs) to GitHub!")
    else:
        data = generate_chapter_data(client, item)
        post_html = build_bseb_html(item, data)
        os.makedirs("generated_posts", exist_ok=True)
        backup_html = os.path.join("generated_posts", f"{item['id']}.html")
        with open(backup_html, "w", encoding="utf-8") as f:
            f.write(post_html)

        labels = [
            "NCERT" if item["stream"] == "NCERT" else "Bihar Board (BSEB)",
            f"Class {item['class']}",
            item["subject"],
            "Objective Questions",
            "Subjective Questions",
            "PYQ",
        ]

        if blog_id and gcp_creds and refresh_token:
            url = publish_to_blogger(blog_id, gcp_creds, refresh_token, data["seo_title"], post_html, labels)
            print(f"SUCCESS: Published live to Blogger -> {url}")
            tracker["published"].append(item["id"])
            save_tracker(tracker)
            git_commit_and_push([backup_html, TRACKER_FILE], f"Auto-publish {item['id']} to Blogger")
        else:
            print(f"GENERATED & SAVED locally in repo: {backup_html}")
            print("NOTE: Add BLOGGER_REFRESH_TOKEN secret to enable automatic live publishing to Blogger.")
            git_commit_and_push([backup_html], f"Generate {item['id']} HTML (pending Blogger token)")


if __name__ == "__main__":
    main()
