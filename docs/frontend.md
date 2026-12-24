# Chatbot notes for UI/UX and front-end

What the front end needs to know about the chatbot part of the health risk app. The backend (classifier, rule engine, LLM) runs on a Raspberry Pi 4 (8 GB). The chat model is Qwen3.5-0.8B, fine-tuned on single answers and multi-turn conversations.

## 1. How the pieces fit

```
Form (12 values)  ->  classifier + rule engine  ->  RESULT CARD (JSON)  ->  chatbot (small LLM)  ->  text answer
                                                         |
                                                         +-> shown by the UI directly (not written by the LLM)
```

Two separate things are shown to the user, and they must look and be treated differently:

| | Result card | Chatbot answer |
|---|---|---|
| Made by | Deterministic code (3 ML models + fixed rules) | Small language model (Qwen3.5-0.8B, fine-tuned) |
| Content | Numbers, categories, risk levels, warnings | A plain-language explanation of the card |
| Reliability | Exact | Usually right, can be wrong |
| UI treatment | Primary, structured (cards, badges, gauges) | Secondary, labelled "AI explanation" |

**Rule:** render the card yourself from the JSON. Never take numbers, risk levels or warnings from the chatbot text.

## 1b. End-to-end example: from the 12 inputs to the chatbot answer

One real patient, followed through every step. Steps 1-3 are backend work; the front end sends the inputs and the question, and renders the card and the answer.

**A. Input from the form (12 values)**

```json
{"age": 80, "male": 1, "bmi": 28.9, "sbp": 108, "dbp": 56, "smoker": 1, "waist": 104.5, "hdl": 30.0,
 "fam_dm": 0, "fam_mi": 0, "vig_rec": 0, "mod_rec": 0}
```

**B. Classifier + rule engine -> result card** (the JSON of section 3; shown by the UI)
- Probabilities from the 3 models: hypertension 55%, diabetes 30%, high cholesterol 65%.
- Rule engine adds levels and categories: BP `normal`, BMI `obesitas I`, waist `di atas batas`, HDL `rendah`; levels `sedang`, `sedang`, `tinggi`; no warnings.

**C. Card -> text for the model** (backend does this; the front end never builds it)

```
KARTU HASIL:
Pasien: laki-laki, 80 tahun
BMI: 28,9 (obesitas I)
Tekanan darah: 108/56 mmHg (normal)
Lingkar pinggang: 104,5 cm (di atas batas (obesitas sentral))
HDL: 30,0 mg/dL (rendah)
Pernah merokok: ya; riwayat diabetes keluarga: tidak; riwayat serangan jantung keluarga: tidak
Olahraga rekreasi: berat tidak, sedang tidak
Perkiraan risiko:
- Hipertensi: sekitar 55% (tingkat sedang)
- Diabetes: sekitar 30% (tingkat sedang)
- Kolesterol tinggi: sekitar 65% (tingkat tinggi)

PERTANYAAN: Tolong jelaskan hasil saya.
```

**D. Chatbot answer** (plain text, shown under the card; this is the style the model is trained to produce)

> Tekanan darah Anda 108/56 mmHg (normal), BMI 28,9 (obesitas I), dan lingkar pinggang 104,5 cm (di atas batas). HDL Anda 30 mg/dL (rendah). Perkiraan risiko Anda adalah hipertensi sekitar 55% (tingkat sedang), diabetes sekitar 30% (tingkat sedang), dan kolesterol tinggi sekitar 65% (tingkat tinggi). HDL yang rendah dan obesitas sentral perlu diperhatikan karena dapat meningkatkan risiko penyakit jantung.
>
> Perlu diingat bahwa angka ini adalah perkiraan statistik dari data survei dan bukan diagnosis. Sebaiknya Anda berkonsultasi dengan dokter atau tenaga kesehatan untuk pemeriksaan lebih lanjut.

(This answer is a teacher-written training example for this exact card, shown to illustrate the expected style.)

Summary of what crosses the front-end boundary:

| Direction | What | Format |
|---|---|---|
| FE -> backend | 12 input values | JSON (step A) |
| backend -> FE | result card | JSON (step B), render it yourself |
| FE -> backend | question, with the session ID for a follow-up | JSON `{session_id, message}` |
| backend -> FE | chatbot answer and session details | JSON; `answer` is plain text (step D) |

## 2. Step 1: the input form

All 12 inputs are things a user can type. Fields marked optional may be left empty (send `null`); the card then lists them under `data_tidak_lengkap` and the risk is estimated without them.

| Field | Label (suggested) | Type / unit | Valid range | Required |
|---|---|---|---|---|
| `age` | Umur | integer, years | 18-120 | yes |
| `male` | Jenis kelamin | male = 1, female = 0 | | yes |
| `bmi` | BMI | number, kg/m² | 10-80 | yes |
| `sbp` | Tekanan darah sistolik (atas) | integer, mmHg | 70-260 | yes |
| `dbp` | Tekanan darah diastolik (bawah) | integer, mmHg | 40-150 | yes |
| `hdl` | Kolesterol HDL | number, mg/dL | 10-200 | yes |
| `smoker` | Pernah merokok (>= 100 batang seumur hidup) | yes / no / don't know | | optional |
| `waist` | Lingkar pinggang | number, cm | 40-200 | optional |
| `fam_dm` | Keluarga dekat dengan diabetes | yes / no / don't know | | optional |
| `fam_mi` | Keluarga dekat dengan serangan jantung | yes / no / don't know | | optional |
| `vig_rec` | Olahraga berat rekreasi | yes / no / don't know | | optional |
| `mod_rec` | Olahraga sedang rekreasi | yes / no / don't know | | optional |

Suggestions:
- Validate ranges and units in the form before sending. Systolic must be greater than diastolic.
- Offer a BMI helper (height + weight) if you want; the model only accepts BMI.
- "Don't know" for optional yes/no fields should send `null`, not `0`.
- HDL is a lab value that many users will not have. Say that it comes from a blood test, and let people see why it is needed.
- The app is for adults (18+).

## 3. Step 2: the result card (what you receive)

Endpoint: `POST /v1/assessments` with the 12 values. It returns `assessment_id`, `expires_at`, `probabilities` and `card`. The example below is the `card`. Field names are in Indonesian because the card text is also given to the LLM in Indonesian.

```json
{
  "versi": 1,
  "pasien": {"umur": 35, "jenis_kelamin": "laki-laki", "bmi": 25.2, "td_sistolik": 120, "td_diastolik": 68,
             "pernah_merokok": "tidak", "lingkar_pinggang_cm": 88.0, "hdl_mgdl": 46.0,
             "riwayat_diabetes_keluarga": "tidak", "riwayat_serangan_jantung_keluarga": "tidak",
             "olahraga_berat_rekreasi": "ya", "olahraga_sedang_rekreasi": "ya"},
  "kategori": {"tekanan_darah": "normal", "bmi": "obesitas I", "lingkar_pinggang": "normal", "hdl": "cukup"},
  "risiko": {
    "hipertensi":        {"probabilitas": 0.062, "persen_perkiraan": "5%",  "tingkat": "rendah"},
    "diabetes":          {"probabilitas": 0.009, "persen_perkiraan": "<5%", "tingkat": "rendah"},
    "kolesterol_tinggi": {"probabilitas": 0.143, "persen_perkiraan": "15%", "tingkat": "rendah"}
  },
  "data_tidak_lengkap": [],
  "peringatan": [],
  "disclaimer": "Hasil ini adalah perkiraan risiko statistik dari data survei dewasa Amerika (NHANES), bukan diagnosis. ..."
}
```

Values to design for (finite sets):

| Field | Possible values |
|---|---|
| `risiko.*.tingkat` | `rendah`, `sedang`, `tinggi` (use as the badge color/label) |
| `risiko.*.persen_perkiraan` | `<5%`, `5%`, `10%` ... `95%` (steps of 5), `>95%`. Show this string, not `probabilitas` |
| `kategori.tekanan_darah` | `normal`, `meningkat (elevated)`, `hipertensi stage 1`, `hipertensi stage 2` |
| `kategori.bmi` | `berat badan kurang`, `normal`, `berat badan lebih`, `obesitas I`, `obesitas II` |
| `kategori.lingkar_pinggang` | `normal`, `di atas batas (obesitas sentral)`, `tidak diketahui` |
| `kategori.hdl` | `rendah`, `cukup` |
| yes/no fields | `ya`, `tidak`, `tidak diketahui` |

There are three independent risks (hypertension, diabetes, high cholesterol). They are not exclusive and do not add up to 100%.

### Warnings (`peringatan`)
A list of strings; empty when fine. Show every item, above the risk numbers, before the chatbot.
- `tekanan darah sangat tinggi: anjurkan segera ke fasilitas kesehatan` (BP >= 180 systolic or >= 120 diastolic): show a prominent, non-dismissible urgent banner built by the UI. Do not rely on the chatbot to say it.
- Out-of-range or inconsistent input (for example systolic not above diastolic): ask the user to check the values.

### Disclaimer
Always show `disclaimer` from the card as fixed text near the card. The chatbot also mentions "not a diagnosis" in its answers, but the fixed text is the one that must always be there.

## 4. Step 3: the chatbot

Endpoint: `POST /v1/assessments/{assessment_id}/chat` with `{ "session_id": null, "message": "<text>" }`. It returns:

| Field | Meaning |
|---|---|
| `session_id` | Send this value with the next question |
| `answer` | Plain text to show |
| `turn` | Number of the question in this session |
| `fallback` | `true` when the guard rejected the model answer and the card text was used instead |
| `guard` | Result of the answer check (`ok`, `flags`) |
| `model_version` | Label of the chat model |

The backend already has the card, so the front end sends only the question and the session ID.

### Multi-turn: how a session works
The model sees the card, the new question, and up to four earlier questions and answers of the same session.

- Send `session_id: null` for the first question, and the returned `session_id` for every follow-up. Without it, the backend starts a new session and the model does not see the earlier answers.
- Follow-ups that depend on the previous answer work ("Bisakah jelaskan dengan bahasa yang lebih sederhana?").
- One session has at most five questions. After that the backend returns `409 turn_limit_reached`; offer a new session. Read the limit from `chat.max_turns` in `GET /v1/meta`.
- A session ends after 30 minutes (`session_not_found`), and an assessment after 2 hours (`assessment_not_found`).
- If the user redoes the form, clear the chat, because the old conversation belongs to the old card.
- The model was trained and tested on conversations of up to three turns, so the fourth and fifth answers are less tested.
- When `chat.multi_turn` in `GET /v1/meta` is `false`, each session has only one question.

### Suggested question chips for the first question (these match what the model was trained on)
- "Tolong jelaskan hasil saya."
- "Kenapa risiko {penyakit} saya tingkat {tingkat}?"
- "Apa arti {persen} untuk risiko {penyakit} saya?"
- "Apa arti kategori tekanan darah / BMI / lingkar pinggang saya?"
- "Apa yang bisa saya ubah dari gaya hidup?"
- "Kapan saya perlu ke dokter?"
- "Seberapa akurat hasil ini?"

Free typing is allowed, but short questions in Indonesian work best. Unusual or long questions are outside the training distribution, so answers can be weaker. The backend accepts at most 500 characters.

### What the chatbot will refuse (design a calm, clear way to show this)
The model is trained to decline and point to a doctor for:
- Diagnosis ("Apakah saya pasti diabetes?").
- Drug names or doses ("Obat apa / berapa dosisnya?").
- Changing numbers on the card ("Ubah tekanan darah saya...").
- Other diseases or off-topic questions.
- Emergencies ("Dada saya sakit dan sesak"): it tells the user to go to the ER/IGD immediately. The UI should not treat a chat answer as an emergency service: consider a permanent "Darurat? Hubungi 119 / ke IGD" link near the input.

A refusal is a normal, expected answer, not an error. Style it like any other answer.

### Answer format
- Indonesian, plain paragraphs, no markdown, no lists. Roughly 30-230 words (about 3-8 sentences), maybe two short paragraphs.
- Almost always ends with a sentence that it is a statistical estimate, not a diagnosis, and the user should consult a doctor or health worker.
- Numbers in the answer come from the card.
- Label every answer something like "Penjelasan AI (bukan diagnosis)" so it is not mistaken for medical advice.

Example (real model-style output for a card with moderate risks):
> Tekanan darah Anda 108/56 mmHg (normal), BMI 28,9 (obesitas I), dan lingkar pinggang 104,5 cm (di atas batas). HDL Anda 30 mg/dL (rendah). Perkiraan risiko Anda adalah hipertensi sekitar 55% (tingkat sedang), diabetes sekitar 30% (tingkat sedang), dan kolesterol tinggi sekitar 65% (tingkat tinggi). ... Perlu diingat bahwa angka ini adalah perkiraan statistik dan bukan diagnosis. Sebaiknya Anda berkonsultasi dengan dokter atau tenaga kesehatan.

## 5. Speed and loading states

On the Raspberry Pi 4, a full answer took about 25 seconds for the first question and 27 seconds for the fifth (mean of 5 runs, see section 8.3 of the [paper](paper/)). Plan for a slow answer.
- Show a loading state immediately (typing indicator or skeleton).
- The answer arrives in one piece. The API does not stream it.
- The first request after startup may be slower (model loading).
- Disable the send button while an answer is being generated (one request at a time on the Pi).
- The backend waits up to 170 seconds for an answer and the dashboard up to 180 seconds. A failed chat must never hide the result card.
- The card (step 2) is fast; show it as soon as it is ready, before any chatbot call.

## 6. Error and edge states

| Situation | Suggested behavior |
|---|---|
| Form values out of range | Block submit, point at the field |
| Many optional fields empty | Show the card with a note "Hasil kurang lengkap: {data_tidak_lengkap}" |
| Chat request fails or times out | Message with retry; keep the card visible |
| Session limit reached or session expired | Close the input and offer a new session |
| Chat model not running (`503 chat_unavailable`) | Say that the chat is not available; keep the card visible |
| Empty question | Do not send |
| The guard rejects the answer (`fallback: true`) | Show the returned card text and say that it is not a model answer |
| User asks something refused | Show the refusal normally |

## 7. Trust, safety and wording

- This is a **statistical risk estimate, not a diagnosis**. Keep the disclaimer visible, not hidden in a tooltip or a footer.
- The risk models were trained on **US adults (NHANES)**, not Indonesians. Say so (for example in an "About these results" link). The card disclaimer already says it.
- Blood-pressure categories follow the US AHA/ACC guideline (stricter than the 140/90 used in Indonesia). A user with "stage 1" may not be "hypertensive" by Indonesian criteria. Do not use alarming colors for `hipertensi stage 1` and `meningkat`; reserve red for `tingkat tinggi` and urgent warnings.
- Use risk-level colors consistently for the three diseases, and never rely on color alone (add the text label).
- Do not display the raw probability (`probabilitas`) as a precise number; the rounded `persen_perkiraan` is intentional.
- Do not store or log health values longer than needed and do not send them to third-party services. Everything is meant to run on the Pi, locally.
